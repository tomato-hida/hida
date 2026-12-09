"""
rest_probe.py
体力が少ないときに休むと、力尽きる回数がどう変わるかを数える（v2.6 の本体で実行する版）。

比べる設定:
  1. 休まない                    （v2.5 と同じ）
  2. 切迫を強さで数える・休まない  （L2 は切迫で主導するが、動きには返さない）
  3. 休む                        （v2.6 の標準）

場面:
  もとの世界（create_test_world）の A・B・C を、エネルギー 1.0 と 0.3 で始める。
  迂回できる世界（create_detour_world、往復・地図あり）を、エネルギー 1.0 と 0.3 で始める。
  休むと時間がかかるので、最大ステップは 300 にしてある。

見るもの（30シード）:
  ゴール到達、力尽きた回数、時間切れ、ステップ数、休んだ回数、
  終わったときのエネルギー、危険マスに踏み込んだ回数。

実行: python3 rest_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_6.py と同じフォルダで実行）
"""
import io, contextlib, random
from math import comb

import hida_unified_v2_6 as h
import test_entrainment_ablation as ab

N_SEEDS = 30
MAX_STEPS = 300
SETTINGS = (
    # 名前, BODY_BY_LEVEL, REST
    ("1 休まない（v2.5）",         False, False),
    ("2 切迫を強さで数える・休まない", True,  False),
    ("3 休む（標準）",             True,  True),
)
SCENES = (
    # 名前, 世界, 地図を与える, 物の位置を与える, 初期エネルギー
    ("A 地図あり・物あり",      'test',   True,  True,  1.0),
    ("B 地図なし・物なし",      'test',   False, False, 1.0),
    ("C 地図なし・物あり",      'test',   False, True,  1.0),
    ("迂回・往復",              'detour', True,  True,  1.0),
    ("A 低エネルギー",          'test',   True,  True,  0.3),
    ("B 低エネルギー",          'test',   False, False, 0.3),
    ("C 低エネルギー",          'test',   False, True,  0.3),
    ("迂回・往復 低エネルギー", 'detour', True,  True,  0.3),
)


def run(seed, k, kind, give_map, give_objects, energy):
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        if kind == 'detour':
            world = h.create_detour_world(round_trip=True)
        else:
            world = h.create_test_world()
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    if kind == 'detour':
        agent.l1.position = [1, 4]
        agent.l1.direction = 'E'
        objects = {(7, 4): {'name': 'ball', 'color': 'red'}, (1, 6): {'name': 'goal', 'color': None}}
    else:
        agent.l1.position = [3, 6]
        agent.l1.direction = 'N'
        objects = {(6, 3): {'name': 'ball', 'color': 'red'}, (2, 4): {'name': 'ball', 'color': 'blue'},
                   (2, 7): {'name': 'ball', 'color': 'green'},
                   (4, 6): {'name': 'ball', 'color': 'yellow', 'rotten': True},
                   (7, 7): {'name': 'goal', 'color': None}}
    agent.l1.energy = energy
    agent.l5.ENTRAIN_K = k
    if give_objects:
        agent.l4.found_objects.update(objects)
    if give_map:
        for x in range(1, 9):
            for y in range(1, 9):
                agent.l4.internal_map[(x, y)] = \
                    'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    trace, end = [], 'timeout'
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(MAX_STEPS):
            r = agent.step(world, verbose=False)
            x, y = agent.l1.position
            trace.append({'action': r['action'], 'pos': (x, y),
                          'in_danger': world.get_cell(x, y) == 'danger',
                          'urgency': agent.l2.qualia['urgency'], 'fear': agent.l2.qualia['fear'],
                          'leader': agent.l5.sync_type, 'strength': agent.l5.leader_strength,
                          'caution': agent.caution, 'weariness': agent.weariness,
                          'energy': agent.l1.energy})
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return {'trace': trace, 'end': end, 'steps': len(trace), 'energy': agent.l1.energy,
            'landings': agent.danger_landings, 'rests': agent.rest_count,
            'min_energy': min(t['energy'] for t in trace)}


def sign_test(xs, ys):
    wins = sum(a > b for a, b in zip(xs, ys))
    losses = sum(a < b for a, b in zip(xs, ys))
    n = wins + losses
    if n == 0:
        return wins, losses, float('nan')
    kk = max(wins, losses)
    tail = sum(comb(n, i) for i in range(kk, n + 1)) / 2 ** n
    return wins, losses, min(1.0, 2 * tail)


def pad(text, width):
    return text + ' ' * max(0, width - sum(2 if ord(c) > 255 else 1 for c in text))


def print_trace(result, title, limit=70):
    print("=" * 100)
    print(title)
    print("=" * 100)
    print(f"{'歩':>3} {'行動':<12}{'位置':<8}{'危険マス':<8}{'切迫':>5} {'恐怖':>5}  {'主導':<4}{'強さ':>5}  {'用心':>5} {'休みたさ':>6}  {'E':>5}")
    for i, t in enumerate(result['trace'][:limit]):
        zone = "中" if t['in_danger'] else "-"
        print(f"{i + 1:>3} {t['action']:<14}{str(t['pos']):<10}{pad(zone, 10)}{t['urgency']:>5.2f} {t['fear']:>5.2f}  "
              f"{(t['leader'] or '-'):<6}{t['strength']:>5.2f}  {t['caution']:>5.2f} {t['weariness']:>8.2f}  {t['energy']:>5.2f}")
    if len(result['trace']) > limit:
        print(f"  …（以下 {len(result['trace']) - limit} ステップ省略）")
    print(f"  ステップ {result['steps']}、休んだ回数 {result['rests']}、危険マスに踏み込んだ回数 {result['landings']}、"
          f"終わり方 {result['end']}、終わったときのエネルギー {result['energy']:.2f}")


def main():
    saved = (h.SyncState.BODY_BY_LEVEL, h.HIDA.REST)
    results = {}
    for sname, body, rest in SETTINGS:
        h.SyncState.BODY_BY_LEVEL, h.HIDA.REST = body, rest
        for name, kind, gm, go, e in SCENES:
            for label, k in (("なし", 0.0), ("あり", 0.5)):
                results[(sname, name, label)] = [run(s, k, kind, gm, go, e) for s in range(N_SEEDS)]
    h.SyncState.BODY_BY_LEVEL, h.HIDA.REST = saved
    ab.clean_persistence()

    base, std = SETTINGS[0][0], SETTINGS[2][0]
    for name, kind, gm, go, e in SCENES:
        print("=" * 118)
        print(f"{name}   (初期エネルギー {e}, 最大 {MAX_STEPS} ステップ, {N_SEEDS} シード)")
        print("  " + pad("設定", 32) + pad("引き込み", 9) + f"{'ゴール':>4} {'力尽きた':>6} {'時間切れ':>6} {'歩数':>6} {'休んだ':>6} "
              f"{'残りE':>6} {'最低E':>6} {'危険マス':>6}")
        for sname, _, _ in SETTINGS:
            for label in ("なし", "あり"):
                runs = results[(sname, name, label)]
                n = len(runs)
                print("  " + pad(sname, 32) + pad(label, 9) +
                      f"{sum(r['end'] == 'goal' for r in runs):>5} {sum(r['end'] == 'energy0' for r in runs):>7} "
                      f"{sum(r['end'] == 'timeout' for r in runs):>7} {sum(r['steps'] for r in runs):>7} "
                      f"{sum(r['rests'] for r in runs):>6} {sum(r['energy'] for r in runs) / n:>6.3f} "
                      f"{sum(r['min_energy'] for r in runs) / n:>6.3f} {sum(r['landings'] for r in runs):>7}")

    print("=" * 118)
    print("設定3（休む）と設定1（休まない）のゴール到達。同じシードどうしの符号検定（両側）")
    for name, *_ in SCENES:
        for label in ("なし", "あり"):
            a, b = results[(std, name, label)], results[(base, name, label)]
            more, less, p = sign_test([r['end'] == 'goal' for r in a], [r['end'] == 'goal' for r in b])
            print(f"  {pad(name, 26)}引き込み{label}   休む方だけ着いた {more:>2} / 休まない方だけ着いた {less:>2}   p = {p:.3f}")

    print_trace(results[(base, "A 低エネルギー", "なし")][0], f"1回分の記録：A 低エネルギー、シード 0、引き込みなし   〔{base}〕")
    print_trace(results[(std, "A 低エネルギー", "なし")][0], f"1回分の記録：A 低エネルギー、シード 0、引き込みなし   〔{std}〕")


if __name__ == "__main__":
    main()
