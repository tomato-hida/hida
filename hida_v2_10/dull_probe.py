"""
dull_probe.py
だるさ（v2.10 で L2 に足した、L1 の疲労を受ける口）を、行動に効かせない設定と効かせる設定で比べる。LLM は使わない。

  効かせない（DULL_MOVES = False、最初の値）… だるさは感じとして持つだけ。行動は v2.9 と同じ
  効かせる  （DULL_MOVES = True）            … だるさを、体の切迫と同じく強さで数える。L2 がだるさで主導すると、休みたさになる

数えるもの:
  1体の世界（scenario_probe と同じ6つの場面、30シード、引き込みなし）
    終わり方（ゴール／時間切れ／エネルギー0）、ステップ数、休んだ回数、最初に休んだときのエネルギー、だるさの最大
  2体の世界（contest_probe と同じ取り合い、30シード）。物の場所を教える／教えない（教えないと、歩き回る時間が長い）
    2つとも届いた回数、2体とも眠れた回数、合図までのステップ数、休んだ回数、最初に休んだときのエネルギー、だるさの最大

実行: python3 dull_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_10.py と同じフォルダで実行）
"""
import io, contextlib, random, statistics
from collections import Counter

import hida_unified_v2_10 as h
import test_entrainment_ablation as ab
import scenario_probe as sp
import contest_probe as c

N = 30


def mean(xs):
    return statistics.mean(xs) if xs else float('nan')


def one_body(seed, give_map, give_objects, energy, max_steps):
    """scenario_probe.run と同じ置き方で、だるさと休みを追う"""
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_test_world()
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    agent.l1.position, agent.l1.direction, agent.l1.energy = [3, 6], 'N', energy
    agent.l5.ENTRAIN_K = 0.0
    if give_objects:
        agent.l4.found_objects[(6, 3)] = {'name': 'ball', 'color': 'red'}
        agent.l4.found_objects[(2, 4)] = {'name': 'ball', 'color': 'blue'}
        agent.l4.found_objects[(2, 7)] = {'name': 'ball', 'color': 'green'}
        agent.l4.found_objects[(4, 6)] = {'name': 'ball', 'color': 'yellow', 'rotten': True}
        agent.l4.found_objects[(7, 7)] = {'name': 'goal', 'color': None}
    if give_map:
        for x in range(1, 9):
            for y in range(1, 9):
                agent.l4.internal_map[(x, y)] = 'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    end, rests, first_rest, max_dull, steps = 'timeout', 0, None, 0.0, 0
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(max_steps):
            before = agent.l1.energy
            r = agent.step(world, verbose=False)
            steps += 1
            max_dull = max(max_dull, agent.l2.qualia['dullness'])
            if r['action'] == 'rest':
                rests += 1
                if first_rest is None:
                    first_rest = before
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return {'end': end, 'steps': steps, 'rests': rests, 'first_rest': first_rest, 'max_dull': max_dull}


def two_bodies(seed, give):
    world, bodies = c.make(seed, None, 1.0, 0.0, give)
    rows, t, called_at = [], 0, None
    stat = {b.name: {'rests': 0, 'first_rest': None, 'max_dull': 0.0} for b in bodies}

    def on_step(body, row):
        s = stat[body.name]
        s['max_dull'] = max(s['max_dull'], body.l2.qualia['dullness'])
        if row['action'] == 'rest':
            s['rests'] += 1
            if s['first_rest'] is None:
                s['first_rest'] = row['energy']

    while True:
        t += 1
        rows.extend(c.tick(world, bodies, t, on_step))
        delivered = sum(r['event'] == 'goal_reached' for r in rows)
        if called_at is None and (delivered >= 2 or t >= c.MAX_TICKS):
            called_at = t
            for body in bodies:
                if not body.down and body.ways_used:
                    with contextlib.redirect_stdout(io.StringIO()):
                        body.remember_ways()
                body.call_home()
        if all(b.asleep for b in bodies):
            break
        if called_at is not None and t >= called_at + c.HOME_TICKS:
            break
    ab.clean_persistence()
    return {'delivered': delivered, 'slept': sum(b.asleep for b in bodies), 'down': sum(b.down for b in bodies),
            'called_at': called_at, 'stat': stat}


def line_one(label, rs):
    ends = Counter(r['end'] for r in rs)
    firsts = [r['first_rest'] for r in rs if r['first_rest'] is not None]
    return (f"    {label}: ゴール {ends['goal']:2d}、時間切れ {ends['timeout']:2d}、エネルギー0 {ends['energy0']:2d}"
            f" ｜ ステップ {mean([r['steps'] for r in rs]):5.1f} ｜ 休んだ回数 {mean([r['rests'] for r in rs]):5.2f}"
            f" ｜ 最初に休んだときのエネルギー {mean(firsts):.2f}（{len(firsts)} 回）"
            f" ｜ だるさの最大 平均 {mean([r['max_dull'] for r in rs]):.2f}、いちばん大きい回 {max(r['max_dull'] for r in rs):.2f}")


def line_two(label, rs):
    each = [s for r in rs for s in r['stat'].values()]
    firsts = [s['first_rest'] for s in each if s['first_rest'] is not None]
    return (f"    {label}: 2つとも届いた {sum(r['delivered'] >= 2 for r in rs):2d}/{len(rs)}、2体とも眠れた {sum(r['slept'] == 2 for r in rs):2d}/{len(rs)}、"
            f"倒れた本体 {sum(r['down'] for r in rs)}"
            f" ｜ 合図まで {mean([r['called_at'] for r in rs]):5.1f} ステップ ｜ 1体あたり休んだ回数 {mean([s['rests'] for s in each]):5.2f}"
            f" ｜ 最初に休んだときのエネルギー {mean(firsts):.2f}（{len(firsts)} 体）"
            f" ｜ だるさの最大 平均 {mean([s['max_dull'] for s in each]):.2f}、いちばん大きい本体 {max(s['max_dull'] for s in each):.2f}")


def main():
    settings = (("効かせない", False), ("効かせる  ", True))
    print("=" * 100)
    print(f"1体の世界（scenario_probe と同じ場面、{N} シード、引き込みなし）")
    for name, gm, go, e, ms in sp.SCENARIOS:
        print(f"  {name}（初期エネルギー {e}、最大 {ms} ステップ）")
        for label, on in settings:
            h.HIDA.set_dull_moves(on)
            print(line_one(label, [one_body(s, gm, go, e, ms) for s in range(N)]))
    print("=" * 100)
    print(f"2体の世界（取り合い、{N} シード）")
    for title, give in (("物の場所と地図を教える", True), ("物の場所と地図を教えない", False)):
        print(f"  {title}")
        for label, on in settings:
            h.HIDA.set_dull_moves(on)
            print(line_two(label, [two_bodies(s, give) for s in range(N)]))
    h.HIDA.set_dull_moves(False)


if __name__ == "__main__":
    main()
