"""
detour_probe.py
迂回できる世界で、危険ゾーンを避けて回れるかを数える（v2.5 の本体で実行する版）。

世界（create_detour_world）:
  危険ゾーン（x 4〜5、y 2〜6）が、出発点 (1, 4) と赤いボール (7, 4) のあいだにある。
  まっすぐ進むと危険マスを2つ通る。上か下を回れば、入らずに行ける（6マス遠回り）。
    片道: ゴールは (8, 7)。ゾーンをまたぐのは行きだけ。
    往復: ゴールは (1, 6)。行きと帰りの2回、ゾーンをまたぐ。

比べる設定:
  1. 返さない・見込まない        （v2.3 と同じ動き）
  2. 返す・見込まない            （v2.4。用心は危険ゾーンに入ってからしか出ない）
  3. 返さない・見込む            （恐怖は入る前に出るが、動きには返さない）
  4. 返す・見込む                （危険の分を L2 の最大値で揃える。v2.4 までの揃え方）
  5. 返す・見込む・目盛り固定      （v2.5 の標準。危険の分は決まった目盛りで揃える）

見るもの（30シードの合計または平均）:
  ゴール到達、危険マスに踏み込んだ回数、1回も踏み込まなかったシードの数、
  痛み、疲労、ステップ数、終わったときのエネルギー。

実行: python3 detour_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_5.py と同じフォルダで実行）
"""
import io, contextlib, random
from math import comb

import hida_unified_v2_5 as h
import test_entrainment_ablation as ab

N_SEEDS = 30
MAX_STEPS = 80
START = [1, 4]
SETTINGS = (
    # 名前, MODE_FROM_LEADER, ANTICIPATE, DANGER_FIXED_SCALE
    ("1 返さない・見込まない", False, False, False),
    ("2 返す・見込まない（v2.4）", True,  False, False),
    ("3 返さない・見込む",     False, True,  False),
    ("4 返す・見込む",         True,  True,  False),
    ("5 返す・見込む・目盛り固定（標準）", True, True, True),
)
WORLDS = (
    # 名前, 往復か, 地図を与えるか
    ("片道・地図あり", False, True),
    ("片道・地図なし", False, False),
    ("往復・地図あり", True,  True),
    ("往復・地図なし", True,  False),
)


def run(seed, k, round_trip, give_map):
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_detour_world(round_trip)
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    agent.l1.position = list(START)
    agent.l1.direction = 'E'
    agent.l5.ENTRAIN_K = k
    agent.l4.found_objects[(7, 4)] = {'name': 'ball', 'color': 'red'}
    agent.l4.found_objects[(1, 6) if round_trip else (8, 7)] = {'name': 'goal', 'color': None}
    if give_map:
        for x in range(1, 9):
            for y in range(1, 9):
                agent.l4.internal_map[(x, y)] = \
                    'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    trace, end, pain_at_turn = [], 'timeout', None
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(MAX_STEPS):
            r = agent.step(world, verbose=False)
            x, y = agent.l1.position
            trace.append({'action': r['action'], 'pos': (x, y), 'dir': agent.l1.direction,
                          'in_danger': world.get_cell(x, y) == 'danger',
                          'fear': agent.l2.qualia['fear'], 'ahead': agent.anticipation,
                          'leader': agent.l5.sync_type, 'strength': agent.l5.leader_strength,
                          'caution': agent.caution, 'energy': agent.l1.energy})
            if r['action'] == 'go_to_goal' and pain_at_turn is None:
                pain_at_turn = agent.pain_count        # ボールを取るまで（行き）に受けた痛みの回数
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return {'pain_at_turn': pain_at_turn or 0, 'trace': trace, 'end': end, 'steps': len(trace), 'energy': agent.l1.energy,
            'landings': agent.danger_landings, 'pain': agent.pain_count,
            'fatigue': agent.fatigue_count, 'changed': agent.cautious_moves,
            'max_caution': max(t['caution'] for t in trace)}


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


def print_trace(result, title):
    print("=" * 104)
    print(title)
    print("=" * 104)
    print(f"{'歩':>3} {'行動':<12}{'位置':<8}{'向き':<4}{'危険マス':<8}{'見込み':>5} {'恐怖':>5}  {'主導':<4}{'強さ':>5}  {'用心':>5}  {'E':>5}")
    for i, t in enumerate(result['trace']):
        zone = "中" if t['in_danger'] else "-"
        print(f"{i + 1:>3} {t['action']:<14}{str(t['pos']):<10}{t['dir']:<6}{pad(zone, 10)}{t['ahead']:>6.2f} {t['fear']:>5.2f}  "
              f"{(t['leader'] or '-'):<6}{t['strength']:>5.2f}  {t['caution']:>5.2f}  {t['energy']:>5.2f}")
    print(f"  危険マスに踏み込んだ回数 {result['landings']}、痛み {result['pain']}、疲労 {result['fatigue']}、"
          f"ステップ {result['steps']}、終わり方 {result['end']}")


def main():
    saved = (h.HIDA.MODE_FROM_LEADER, h.HIDA.ANTICIPATE, h.SyncState.DANGER_FIXED_SCALE)
    results = {}
    for sname, mode, ant, fixed in SETTINGS:
        h.HIDA.MODE_FROM_LEADER, h.HIDA.ANTICIPATE, h.SyncState.DANGER_FIXED_SCALE = mode, ant, fixed
        for wname, rt, gm in WORLDS:
            for label, k in (("なし", 0.0), ("あり", 0.5)):
                results[(sname, wname, label)] = [run(s, k, rt, gm) for s in range(N_SEEDS)]
    h.HIDA.MODE_FROM_LEADER, h.HIDA.ANTICIPATE, h.SyncState.DANGER_FIXED_SCALE = saved
    ab.clean_persistence()

    base, std, old = SETTINGS[0][0], SETTINGS[4][0], SETTINGS[3][0]
    for wname, rt, gm in WORLDS:
        print("=" * 124)
        print(f"{wname}   (最大 {MAX_STEPS} ステップ, {N_SEEDS} シード)")
        print("  " + pad("設定", 36) + pad("引き込み", 9) + f"{'ゴール':>4} {'危険マス':>6} {'0回のシード':>8} {'痛み':>4} {'疲労':>4} "
              f"{'歩数':>6} {'残りE':>6} {'向き変更':>6} {'用心最大':>6}")
        for sname, *_ in SETTINGS:
            for label in ("なし", "あり"):
                runs = results[(sname, wname, label)]
                n = len(runs)
                print("  " + pad(sname, 36) + pad(label, 9) +
                      f"{sum(r['end'] == 'goal' for r in runs):>5} {sum(r['landings'] for r in runs):>7} "
                      f"{sum(r['landings'] == 0 for r in runs):>7}/{n} {sum(r['pain'] for r in runs):>5} "
                      f"{sum(r['fatigue'] for r in runs):>5} {sum(r['steps'] for r in runs):>6} "
                      f"{sum(r['energy'] for r in runs) / n:>6.3f} {sum(r['changed'] for r in runs):>7} "
                      f"{max(r['max_caution'] for r in runs):>8.2f}")

    print("=" * 124)
    print("往復で、行き・帰りそれぞれ危険マスに踏み込んだシードの数（ボールを取る前＝行き、取ったあと＝帰り）")
    print("  帰りについては、行きに痛みを受けた回と受けなかった回に分けて数える")
    for wname, rt, _ in WORLDS:
        if not rt:
            continue
        for sname in (old, std):
            for label in ("なし", "あり"):
                out = back = hurt = hurt_back = safe_back = 0
                for r in results[(sname, wname, label)]:
                    tr = r['trace']
                    turn = next((i for i, t in enumerate(tr) if t['action'] == 'go_to_goal'), len(tr))
                    stepped_back = any(t['in_danger'] for t in tr[turn:])
                    out += any(t['in_danger'] for t in tr[:turn])
                    back += stepped_back
                    if r['pain_at_turn'] > 0:
                        hurt += 1
                        hurt_back += stepped_back
                    else:
                        safe_back += stepped_back
                print(f"  {pad(wname, 16)}{pad(sname, 36)}引き込み{label}   行き {out:>2} / {N_SEEDS}   帰り {back:>2} / {N_SEEDS}"
                      f"   （行きに痛みあり {hurt:>2} 回のうち帰りも踏み込んだ {hurt_back:>2}、痛みなし {N_SEEDS - hurt:>2} 回のうち {safe_back:>2}）")

    print("=" * 124)
    print("設定5（標準）と設定1（返さない・見込まない）の差。同じシードどうしの符号検定（両側）、引き込みなし")
    for wname, _, _ in WORLDS:
        a, b = results[(std, wname, "なし")], results[(base, wname, "なし")]
        parts = []
        for key, label in (('landings', '危険マス'), ('pain', '痛み'), ('fatigue', '疲労'),
                           ('steps', 'ステップ'), ('energy', '残りエネルギー')):
            more, less, p = sign_test([r[key] for r in a], [r[key] for r in b])
            parts.append(f"{label}: 増 {more:>2} / 減 {less:>2} (p = {p:.3f})")
        print("  " + pad(wname, 16) + "   ".join(parts))

    for wname, names in ((WORLDS[0][0], (SETTINGS[1][0], std)), (WORLDS[1][0], (std,)),
                         (WORLDS[3][0], (old, std))):
        for sname in names:
            print_trace(results[(sname, wname, "なし")][0], f"1回分の記録：{wname}、シード 0、引き込みなし   〔{sname}〕")


if __name__ == "__main__":
    main()
