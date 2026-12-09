"""
danger_probe.py
危険に関わる不快の数え方を変えると、主導層がどう変わるかを数える（v2.3 の本体で実行する版）。

比べる設定:
  1. 変化で数える・慣れる          （v2.2 と同じ。2つのスイッチを切った状態）
  2. 強さで数える・慣れる
  3. 強さで数える・慣れない        （v2.3 の標準）
  4. 3 に加えて、切迫（urgency）も危険に関わる不快として扱う

見るもの:
  主導した回数、主導層の交代、同期ONの頻度、ゴール到達、
  危険ゾーンの中にいたステップのうち L2 が主導していた割合、
  行動と位置の並びが設定1（v2.2）と同じだったシードの数。

シナリオは scenario_probe.py と同じ（A・B・C と、低エネルギーで始める3つ）。

実行: python3 danger_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_3.py と同じフォルダで実行）
"""
import io, contextlib, random
from collections import Counter

import hida_unified_v2_3 as h
import scenario_probe as sp
import test_entrainment_ablation as ab

N_SEEDS = sp.N_SEEDS
LAYERS = ("L2", "L3", "L4")
SETTINGS = (
    # 名前, DANGER_BY_LEVEL, DANGER_NO_HABITUATION, THREAT_KEYS
    ("1 変化で数える・慣れる（v2.2）", False, False, ('fear',)),
    ("2 強さで数える・慣れる",         True,  False, ('fear',)),
    ("3 強さで数える・慣れない（標準）", True,  True,  ('fear',)),
    ("4 3＋切迫も危険に入れる",        True,  True,  ('fear', 'urgency')),
)


def run(seed, k, give_map, give_objects, energy, max_steps):
    """scenario_probe.run と同じ手順。恐怖の値と、危険ゾーンにいるかも記録する"""
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_test_world()
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    agent.l1.position = [3, 6]
    agent.l1.direction = 'N'
    agent.l1.energy = energy
    agent.l5.ENTRAIN_K = k
    if give_objects:
        agent.l4.found_objects[(6, 3)] = {'name': 'ball', 'color': 'red'}
        agent.l4.found_objects[(2, 4)] = {'name': 'ball', 'color': 'blue'}
        agent.l4.found_objects[(2, 7)] = {'name': 'ball', 'color': 'green'}
        agent.l4.found_objects[(4, 6)] = {'name': 'ball', 'color': 'yellow', 'rotten': True}
        agent.l4.found_objects[(7, 7)] = {'name': 'goal', 'color': None}
    if give_map:
        for x in range(1, 9):
            for y in range(1, 9):
                agent.l4.internal_map[(x, y)] = \
                    'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    series, actions, end = [], [], 'timeout'
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(max_steps):
            r = agent.step(world, verbose=False)
            x, y = agent.l1.position
            series.append({'leader': agent.l5.sync_type,
                           'on': agent.l5.sync_on,
                           'fear': agent.l2.qualia['fear'],
                           'in_danger': world.get_cell(x, y) == 'danger'})
            actions.append((r['action'], tuple(r['position'])))
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return series, actions, end


def first_lead_in_zone(series):
    """危険ゾーンに入るたびに、ゾーンの中で L2 が主導したかどうか"""
    entered = led = 0
    for t, st in enumerate(series):
        if st['in_danger'] and (t == 0 or not series[t - 1]['in_danger']):
            entered += 1
            u = t
            while u < len(series) and series[u]['in_danger']:
                if series[u]['leader'] == 'L2':
                    led += 1
                    break
                u += 1
    return entered, led


def summarize(runs):
    steps = [st for s, _, _ in runs for st in s]
    lead = Counter(st['leader'] for st in steps if st['leader'])
    sw = []
    for s, _, _ in runs:
        named = [st['leader'] for st in s if st['leader']]
        sw.append(sum(a != b for a, b in zip(named, named[1:])))
    zone = [st for st in steps if st['in_danger']]
    entered = led = 0
    for s, _, _ in runs:
        e, l = first_lead_in_zone(s)
        entered += e; led += l
    return {
        'steps': len(steps),
        'lead': lead,
        'switch': sum(sw) / len(sw),
        'on': 100 * sum(st['on'] for st in steps) / len(steps),
        'goal': sum(end == 'goal' for _, _, end in runs),
        'zone': len(zone),
        'zone_l2': sum(st['leader'] == 'L2' for st in zone),
        'entered': entered,
        'entered_led': led,
    }


def main():
    saved = (h.SyncState.DANGER_BY_LEVEL, h.SyncState.DANGER_NO_HABITUATION, h.SyncState.THREAT_KEYS)
    results = {}
    for sname, level, no_hab, keys in SETTINGS:
        h.SyncState.DANGER_BY_LEVEL = level
        h.SyncState.DANGER_NO_HABITUATION = no_hab
        h.SyncState.THREAT_KEYS = keys
        for name, gm, go, e, ms in sp.SCENARIOS:
            for label, k in (("なし", 0.0), ("あり", 0.5)):
                results[(sname, name, label)] = [run(s, k, gm, go, e, ms) for s in range(N_SEEDS)]
    h.SyncState.DANGER_BY_LEVEL, h.SyncState.DANGER_NO_HABITUATION, h.SyncState.THREAT_KEYS = saved
    ab.clean_persistence()

    base = SETTINGS[0][0]
    for name, gm, go, e, ms in sp.SCENARIOS:
        print("=" * 118)
        print(f"{name}   (初期エネルギー {e}, 最大 {ms} ステップ, {N_SEEDS} シード)")
        print(f"  {'設定':<22}{'引き込み':<6}{'歩数':>6}  {'主導 L2/L3/L4':>15}  {'交代':>5}  {'同期ON':>6}  {'ゴール':>4}"
              f"  {'危険ゾーン内':>8}  {'うちL2主導':>12}  {'入った回数→L2が主導':>14}  {'行動が設定1と同じ':>10}")
        for sname, _, _, _ in SETTINGS:
            for label in ("なし", "あり"):
                runs = results[(sname, name, label)]
                s = summarize(runs)
                same = sum(a[1] == b[1] for a, b in zip(runs, results[(base, name, label)]))
                pct = f"{100 * s['zone_l2'] / s['zone']:.0f}%" if s['zone'] else "-"
                print(f"  {sname:<22}{label:<6}{s['steps']:>6}  "
                      f"{s['lead'].get('L2', 0):>5}/{s['lead'].get('L3', 0):>4}/{s['lead'].get('L4', 0):>4}  "
                      f"{s['switch']:>5.2f}  {s['on']:>5.0f}%  {s['goal']:>4}  "
                      f"{s['zone']:>10}  {s['zone_l2']:>6} ({pct:>4})  "
                      f"{s['entered']:>8}→{s['entered_led']:<4}  {same:>8}/{N_SEEDS}")


if __name__ == "__main__":
    main()
