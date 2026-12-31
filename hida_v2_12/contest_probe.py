"""
contest_probe.py
本体を2体、同じ世界に置いて、同じ物を取り合う場面を数える（v2.9 で作った測定を、v2.12 の本体で実行する版）。LLM は使わない。
「塞がれたら回り込む」を教えた場合と、教えない場合（v2.8 と同じ動き）を比べる。

世界（h.create_contest_world）:
  9×9。赤いボールが真ん中、青いボールがその下、ゴールが上。危険ゾーンは無い。
  本体 A は左の端 (1, 4)、本体 B は右の端 (7, 4)。向かい合わせ。そこが帰る場所。
  2体とも赤が好き（赤 1.0、青 0.3）。地図と、物の位置は、2体とも知っている。
  相手は、見える範囲にいるときだけ、位置と持っている物が見える。言葉は聞こえない。

1ステップごとに、動く順番をくじで決める（どちらが先に動くかで、赤を取る方が変わる）。
ボールが2つともゴールに届くか、MAX_TICKS に達したら、終わりの合図を出す。
合図のあと、2体は帰る場所へ歩いて、着いたら眠る。

見るもの:
  どちらが赤を取ったか。取れなかった方が、いつ「あるはずの物が無い」に気づいたか。
  そのあと何をしたか。塞がれた回数と、怒りの最大値。届けた数。眠れたか。

実行: python3 contest_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_12.py と同じフォルダで実行）
"""
import io, contextlib, random

import hida_unified_v2_12 as h
import test_entrainment_ablation as ab

N_SEEDS = 30
MAX_TICKS = 120          # これを過ぎたら、終わりの合図を出す
HOME_TICKS = 100         # 合図のあと、眠るまで待つ上限
PREF = {'red': 1.0, 'blue': 0.3, 'green': 0.3}
STARTS = (('A', [1, 4], 'E'), ('B', [7, 4], 'W'))
OBJECTS = {(4, 4): {'name': 'ball', 'color': 'red'},
           (4, 6): {'name': 'ball', 'color': 'blue'},
           (4, 2): {'name': 'goal', 'color': None}}


def make(seed, memory_dirs=None, energy=1.0, entrain_k=0.0, give=True):
    """世界と、本体2体を作る。memory_dirs を渡すと、本体ごとの置き場を使う。
    energy は、2体とも同じ値か、(A の値, B の値)"""
    energies = energy if isinstance(energy, (tuple, list)) else (energy, energy)
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_contest_world()
        bodies = []
        for i, (name, pos, direction) in enumerate(STARTS):
            body = h.HIDA(color_preference=dict(PREF), name=name,
                          memory_dir=memory_dirs[i] if memory_dirs else None)
            body.l1.position = list(pos)
            body.l1.direction = direction
            body.l1.energy = energies[i]
            body.l5.ENTRAIN_K = entrain_k
            body.home = tuple(pos)
            if give:
                for p, obj in OBJECTS.items():
                    body.l4.found_objects.setdefault(p, dict(obj))
                for x in range(1, 8):
                    for y in range(1, 8):
                        body.l4.internal_map.setdefault((x, y), world.get_cell(x, y))
            world.add_body(body)
            bodies.append(body)
        if give:
            # 教える: 相手が倒れていたら、どこへ運ぶか（相手の帰る場所）
            for body in bodies:
                for other in bodies:
                    if other is not body:
                        body.teach_carry_place(other.name, other.home)
    return world, bodies


def tick(world, bodies, t, on_step=None):
    """1ステップ。動く順番はくじ。眠っている本体、倒れている本体、担がれている本体は動かない"""
    order = list(bodies)
    random.shuffle(order)
    rows = []
    for body in order:
        if body.asleep or body.down or body.carried_by is not None:
            continue
        before = {'pos': tuple(body.l1.position), 'blocked': body.blocked_count, 'around': body.around_moves,
                  'battery': body.l1.battery,
                  'holding': body.l1.holding.get('color') if body.l1.holding else None}
        with contextlib.redirect_stdout(io.StringIO()):
            r = body.step(world, verbose=False)
        row = {'t': t, 'name': body.name, 'action': r['action'], 'pos': tuple(r['position']),
               'holding': body.l1.holding.get('color') if body.l1.holding else None,
               'event': r['event'], 'blocked': body.blocked_count > before['blocked'],
               'errors': [e['type'] for e in body.last_errors],
               'gone': [e['gone'].get('color') for e in body.last_errors if e['type'] == 'object_gone'],
               'anger': body.l2.qualia['anger'], 'surprise': body.l2.qualia['surprise'],
               'valence': body.l2.valence, 'leader': body.l5.sync_type,
               'strength': body.l5.leader_strength, 'energy': body.l1.energy,
               'asleep': body.asleep, 'down': body.down, 'around': body.around_moves > before['around'],
               'carrying': body.carrying.name if body.carrying is not None else None,
               'charged': body.l1.battery < before['battery'],     # v2.11: このステップで補給したか
               'before': before, 'result': r}
        rows.append(row)
        if on_step:
            on_step(body, row)
    world.step_npcs()
    return rows


def run(seed, memory_dirs=None, energy=1.0, entrain_k=0.0, on_step=None):
    """1回分。ボールが2つとも届くか MAX_TICKS で合図を出し、2体が眠るまで回す"""
    world, bodies = make(seed, memory_dirs, energy, entrain_k)
    rows, t, called_at = [], 0, None
    while True:
        t += 1
        rows.extend(tick(world, bodies, t, on_step))
        delivered = sum(r['event'] == 'goal_reached' for r in rows)
        if called_at is None and (delivered >= 2 or t >= MAX_TICKS):
            called_at = t
            for body in bodies:
                if not body.down and body.ways_used:
                    with contextlib.redirect_stdout(io.StringIO()):
                        body.remember_ways()     # 途中だった出来事を区切る（時間切れのときと同じ扱い）
                body.call_home()
        if all(b.asleep for b in bodies):
            break
        if called_at is not None and t >= called_at + HOME_TICKS:
            break
    ab.clean_persistence()
    return world, bodies, rows, called_at


def summarize(bodies, rows, called_at):
    out = {'called_at': called_at, 'ticks': rows[-1]['t'] if rows else 0}
    grabs = [r for r in rows if r['event'] == 'grabbed_ball']
    red = next((r for r in grabs if r['holding'] == 'red'), None)
    out['red_by'] = red['name'] if red else None
    out['red_at'] = red['t'] if red else None
    loser = next((b.name for b in bodies if red and b.name != red['name']), None)
    out['loser'] = loser
    gone = next((r for r in rows if r['name'] == loser and 'red' in r['gone']), None)
    out['gone_at'] = gone['t'] if gone else None
    out['gone_step_action'] = gone['action'] if gone else None
    after = [r for r in rows if gone and r['name'] == loser and r['t'] > gone['t']]
    out['next_action'] = after[0]['action'] if after else None
    out['loser_blocked_before_gone'] = sum(r['blocked'] for r in rows
                                           if gone and r['name'] == loser and r['t'] <= gone['t'])
    # にらみ合い: 2体とも塞がれたステップが、いちばん長く続いた回数
    by_t = {}
    for r in rows:
        by_t.setdefault(r['t'], []).append(r['blocked'])
    run = best = 0
    for t in sorted(by_t):
        run = run + 1 if len(by_t[t]) == len(bodies) and all(by_t[t]) else 0
        best = max(best, run)
    out['standoff'] = best
    # 片方だけが塞がれ続けた、いちばん長い回数
    longest = 0
    for b in bodies:
        run = 0
        for r in rows:
            if r['name'] != b.name:
                continue
            run = run + 1 if r['blocked'] else 0
            longest = max(longest, run)
    out['longest_blocked'] = longest
    for b in bodies:
        mine = [r for r in rows if r['name'] == b.name]
        out[b.name] = {'delivered': sum(r['event'] == 'goal_reached' for r in mine),
                       'grabbed': [r['holding'] for r in mine if r['event'] == 'grabbed_ball'],
                       'blocked': b.blocked_count,
                       'max_anger': max((r['anger'] for r in mine), default=0.0),
                       'gone_seen': sum(len(r['gone']) for r in mine),
                       'asleep': b.asleep, 'down': b.down, 'energy': b.l1.energy,
                       'around': b.around_moves, 'carried': b.carried_count,
                       'led': {L: sum(r['leader'] == L for r in mine) for L in ('L2', 'L3', 'L4')}}
    return out


def pad(text, width):
    text = str(text)
    return text + ' ' * max(0, width - sum(2 if ord(c) > 255 else 1 for c in text))


ERROR_NAMES = {'object_gone': '物が無い', 'other_seen': '相手を初めて見た', 'other_changed': '相手の持ち物が変わった',
               'other_down': '相手が倒れている',
               'new_object': '新しい物', 'danger': '危険', 'goal_found': 'ゴール'}


def print_trace(rows, title):
    print("=" * 118)
    print(title)
    print("=" * 118)
    print(f"{'歩':>3} {'本体':<3}{'行動':<14}{'位置':<8}{'持ち物':<7}{'出来事':<26}{'L3 の誤差':<30}{'怒り':>5}{'驚き':>6}{'快不快':>7}  主導")
    for r in rows:
        ev = []
        if r['blocked']:
            ev.append('塞がれた')
        if r['event'] == 'grabbed_ball':
            ev.append(f"{r['holding']} を取った")
        if r['event'] == 'goal_reached':
            ev.append('ゴールに届けた')
        if r['action'] == 'pick_up':
            ev.append(f"{r['carrying']} を担いだ")
        if r['action'] == 'put_down':
            ev.append('相手を下ろした')
        if r['down']:
            ev.append('倒れた')
        if r['asleep']:
            ev.append('眠った')
        errs = "、".join(ERROR_NAMES.get(e, e) + (f"（{g}）" if e == 'object_gone' and g else '')
                         for e, g in zip(r['errors'], r['gone'] + [None] * len(r['errors'])))
        lead = f"{r['leader']} {r['strength']:.2f}" if r['leader'] else "-"
        print(f"{r['t']:>3} {r['name']:<4}{pad(r['action'], 14)}{pad(r['pos'], 9)}{pad(r['holding'] or '-', 8)}"
              f"{pad('、'.join(ev) or '-', 26)}{pad(errs or '-', 30)}{r['anger']:>5.2f}{r['surprise']:>6.2f}{r['valence']:>+7.2f}  {lead}")


def report(entrain_k, teach=True):
    saved = h.HIDA.TEACH_MANNERS
    h.HIDA.TEACH_MANNERS = teach
    results = []
    example = None
    for seed in range(N_SEEDS):
        world, bodies, rows, called_at = run(seed, entrain_k=entrain_k)
        results.append(summarize(bodies, rows, called_at))
        if seed == 0:
            example = rows

    h.HIDA.TEACH_MANNERS = saved
    n = len(results)
    print("=" * 96)
    print(f"取り合い   （{'回り込むを教える' if teach else '教えない（v2.8 と同じ動き）'}、{n} シード、引き込み K={entrain_k}、初期エネルギー 1.0、合図は {MAX_TICKS} ステップまでに）")
    print("=" * 96)
    print(f"  赤を取った本体            A {sum(r['red_by'] == 'A' for r in results)} 回 / "
          f"B {sum(r['red_by'] == 'B' for r in results)} 回 / どちらも取らず {sum(r['red_by'] is None for r in results)} 回")
    have = [r for r in results if r['gone_at'] is not None]
    print(f"  取れなかった方が「赤が無い」に気づいた   {len(have)} / {n} 回")
    if have:
        lag = [r['gone_at'] - r['red_at'] for r in have]
        print(f"    相手が取ってから気づくまで（ステップ）   平均 {sum(lag) / len(lag):.2f}  最小 {min(lag)}  最大 {max(lag)}")
        print(f"    気づくまでに塞がれた回数                 平均 {sum(r['loser_blocked_before_gone'] for r in have) / len(have):.2f}")
        nxt = {}
        for r in have:
            nxt[r['next_action']] = nxt.get(r['next_action'], 0) + 1
        print("    気づいた次のステップの行動               " +
              "  ".join(f"{k} {v}" for k, v in sorted(nxt.items(), key=lambda x: -x[1])))
    print(f"  ボールが2つともゴールに届いた            {sum(r['A']['delivered'] + r['B']['delivered'] >= 2 for r in results)} / {n} 回")
    print(f"  合図を出したステップ                     平均 {sum(r['called_at'] for r in results) / n:.1f}")
    print(f"  2体とも自分で帰って眠った                {sum(r['A']['asleep'] and r['B']['asleep'] for r in results)} / {n} 回"
          f"   （残りは、合図のあと {HOME_TICKS} ステップ待っても帰れなかった）")
    print(f"  回り込む向きを取った回数（1回あたり、2体の合計）   平均 {sum(r['A']['around'] + r['B']['around'] for r in results) / n:.2f}")
    print(f"  片方が塞がれ続けた、いちばん長い回数     平均 {sum(r['longest_blocked'] for r in results) / n:.1f}  最大 {max(r['longest_blocked'] for r in results)}")
    print(f"  2体とも塞がれ合った（にらみ合い）が 10 ステップ以上続いた回   {sum(r['standoff'] >= 10 for r in results)} / {n} 回")
    print()
    print(f"  {'':<14}{'届けた数':>8}{'塞がれた（平均／中央値）':>16}{'怒りの最大':>10}{'物が無い':>8}{'残りE':>7}   主導した回数 L2 / L3 / L4")
    for label, pick in (("赤を取った方", lambda r: r[r['red_by']] if r['red_by'] else None),
                        ("取れなかった方", lambda r: r[r['loser']] if r['loser'] else None)):
        rs = [pick(r) for r in results if pick(r)]
        if not rs:
            continue
        m = len(rs)
        med = sorted(x['blocked'] for x in rs)[m // 2]
        print(f"  {pad(label, 14)}{sum(x['delivered'] for x in rs) / m:>8.2f}{sum(x['blocked'] for x in rs) / m:>14.2f} ／ {med:<4}"
              f"{sum(x['max_anger'] for x in rs) / m:>10.2f}{sum(x['gone_seen'] for x in rs) / m:>8.2f}"
              f"{sum(x['energy'] for x in rs) / m:>7.2f}   "
              f"{sum(x['led']['L2'] for x in rs) / m:.1f} / {sum(x['led']['L3'] for x in rs) / m:.1f} / {sum(x['led']['L4'] for x in rs) / m:.1f}")
    return results, example


def main():
    report(0.0, teach=False)
    print()
    results, example = report(0.0, teach=True)
    print()
    report(0.5, teach=True)
    print()
    if example:
        print_trace(example, "シード 0 の記録（1ステップごと、動いた順）")


if __name__ == "__main__":
    main()
