"""
body_probe.py
エネルギー（腹が減る）と疲労（疲れる）を分けた v2.11 の動きを、分けない設定（v2.10 と同じ）と比べる。LLM は使わない。

  分けない（set_split_body(False)）… 休むと、エネルギーが戻り、疲労も減る。切迫が休みたさになる
  分ける  （最初の値）            … 休むと、疲労だけ減る。切迫は補給したさになり、持っているバッテリーから補給する。
                                     だるさが休みたさになる

数えるもの:
  1体の世界（scenario_probe と同じ6つの場面、30シード、引き込みなし）
  2体の世界（contest_probe と同じ取り合い、30シード）。物の場所と地図を教える／教えない
    終わり方、ステップ数、休んだ回数、補給した回数、最初に休んだときのだるさとエネルギー、
    最初に補給したときのエネルギー、だるさの最大、残ったバッテリー、倒れた本体、運ばれた本体

実行: python3 body_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_14.py と同じフォルダで実行）
"""
import io, contextlib, random, statistics
from collections import Counter

import hida_unified_v2_14 as h
import test_entrainment_ablation as ab
import scenario_probe as sp
import contest_probe as c

N = 30


def mean(xs):
    return statistics.mean(xs) if xs else float('nan')


def new_stat():
    return {'rests': 0, 'charges': 0, 'rest_dull': None, 'rest_energy': None, 'charge_energy': None, 'max_dull': 0.0}


def watch(stat, body, action, energy_before, dull_before):
    stat['max_dull'] = max(stat['max_dull'], body.l2.qualia['dullness'])
    if action == 'rest':
        stat['rests'] += 1
        if stat['rest_dull'] is None:
            stat['rest_dull'], stat['rest_energy'] = dull_before, energy_before
    if action == 'charge':
        stat['charges'] += 1
        if stat['charge_energy'] is None:
            stat['charge_energy'] = energy_before


def one_body(seed, give_map, give_objects, energy, max_steps):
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
    stat, end, steps = new_stat(), 'timeout', 0
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(max_steps):
            e0, d0 = agent.l1.energy, agent.l1.fatigue
            r = agent.step(world, verbose=False)
            steps += 1
            watch(stat, agent, r['action'], e0, d0)
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    stat.update({'end': end, 'steps': steps, 'battery': agent.l1.battery})
    return stat


def two_bodies(seed, give):
    world, bodies = c.make(seed, None, 1.0, 0.0, give)
    rows, t, called_at = [], 0, None
    stat = {b.name: new_stat() for b in bodies}
    prev = {b.name: (b.l1.energy, b.l1.fatigue) for b in bodies}

    def on_step(body, row):
        watch(stat[body.name], body, row['action'], *prev[body.name])
        prev[body.name] = (body.l1.energy, body.l1.fatigue)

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
        if called_at is None and all(b.down or b.asleep for b in bodies):
            called_at = t
    for b in bodies:
        stat[b.name]['battery'] = b.l1.battery if not b.asleep else None
    ab.clean_persistence()
    return {'delivered': delivered, 'slept': sum(b.asleep for b in bodies), 'down': sum(b.down for b in bodies),
            'carried': sum(b.carried_count for b in bodies), 'called_at': called_at, 'stat': stat}


def common(each):
    rd = [s['rest_dull'] for s in each if s['rest_dull'] is not None]
    re_ = [s['rest_energy'] for s in each if s['rest_energy'] is not None]
    ce = [s['charge_energy'] for s in each if s['charge_energy'] is not None]
    return (f"休んだ {mean([s['rests'] for s in each]):5.2f} 回、補給した {mean([s['charges'] for s in each]):4.2f} 回"
            f" ｜ 最初に休んだとき: だるさ {mean(rd):.2f}、エネルギー {mean(re_):.2f}（{len(rd)}）"
            f" ｜ 最初に補給したときのエネルギー {mean(ce):.2f}（{len(ce)}）"
            f" ｜ だるさの最大 平均 {mean([s['max_dull'] for s in each]):.2f}、いちばん大きい {max(s['max_dull'] for s in each):.2f}")


def line_one(label, rs):
    ends = Counter(r['end'] for r in rs)
    return (f"    {label}: ゴール {ends['goal']:2d}、時間切れ {ends['timeout']:2d}、エネルギー0 {ends['energy0']:2d}"
            f" ｜ ステップ {mean([r['steps'] for r in rs]):5.1f} ｜ " + common(rs)
            + f" ｜ 残ったバッテリー {mean([r['battery'] for r in rs]):.2f}")


def line_two(label, rs):
    each = [s for r in rs for s in r['stat'].values()]
    return (f"    {label}: 2つとも届いた {sum(r['delivered'] >= 2 for r in rs):2d}/{len(rs)}、2体とも眠れた {sum(r['slept'] == 2 for r in rs):2d}/{len(rs)}、"
            f"倒れたままの本体 {sum(r['down'] for r in rs)}、運ばれた本体 {sum(r['carried'] for r in rs)}"
            f" ｜ 合図まで {mean([r['called_at'] for r in rs]):5.1f} ステップ ｜ 1体あたり " + common(each))


def main():
    settings = (("分けない", False), ("分ける  ", True))
    print("=" * 100)
    print(f"1体の世界（scenario_probe と同じ場面、{N} シード、引き込みなし）")
    for name, gm, go, e, ms in sp.SCENARIOS:
        print(f"  {name}（初期エネルギー {e}、最大 {ms} ステップ）")
        for label, on in settings:
            h.HIDA.set_split_body(on)
            print(line_one(label, [one_body(s, gm, go, e, ms) for s in range(N)]))
    print("=" * 100)
    print(f"2体の世界（取り合い、{N} シード）")
    for title, give in (("物の場所と地図を教える", True), ("物の場所と地図を教えない", False)):
        print(f"  {title}")
        for label, on in settings:
            h.HIDA.set_split_body(on)
            print(line_two(label, [two_bodies(s, give) for s in range(N)]))
    h.HIDA.set_split_body(True)


if __name__ == "__main__":
    main()
