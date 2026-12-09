"""
caution_probe.py
主導の判定を行動に返すと、動きがどう変わるかを数える（v2.4 の本体で実行する版）。

比べる設定:
  1. 返さない                    （v2.3 と同じ。MODE_FROM_LEADER = False）
  2. 道に返す                    （v2.4 の標準。用心があると危険マスを避ける道を選ぶ）
  3. 道に返す・強さのまま見る版    （同期状態を SyncStateGraded にする。弱い主導でも用心が出る）
  4. 道と、物の選び方に返す        （試作。CAUTION_CHOICE = True）

見るもの（30シードの合計または平均）:
  ゴール到達、終わったときのエネルギー、ステップ数、
  危険マスに踏み込んだ回数、痛みを受けた回数、疲労を受けた回数、
  用心で進む向きを変えた回数、行動と位置の並びが設定1と同じだったシードの数。
  設定1との差は、同じシードどうしの符号検定（両側）で見る。

シナリオは scenario_probe.py と同じ（A・B・C と、低エネルギーで始める3つ）。

実行: python3 caution_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_4.py と同じフォルダで実行）
"""
import io, contextlib, random
from math import comb

import hida_unified_v2_4 as h
import scenario_probe as sp
import test_entrainment_ablation as ab

N_SEEDS = sp.N_SEEDS
SETTINGS = (
    # 名前, MODE_FROM_LEADER, CAUTION_ROUTE, CAUTION_CHOICE, 同期状態のクラス
    ("1 返さない（v2.3）",        False, False, False, h.SyncState),
    ("2 道に返す（標準）",         True,  True,  False, h.SyncState),
    ("3 道に返す・強さのまま",     True,  True,  False, h.SyncStateGraded),
    ("4 道と選び方に返す",         True,  True,  True,  h.SyncState),
)


def run(seed, k, give_map, give_objects, energy, max_steps, l5_class):
    """scenario_probe.run と同じ手順。危険マスに踏み込んだ回数なども記録する"""
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_test_world()
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    agent.l1.position = [3, 6]
    agent.l1.direction = 'N'
    agent.l1.energy = energy
    agent.l5 = l5_class()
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
    actions, end, zone_steps, max_caution, grabbed = [], 'timeout', 0, 0.0, None
    trace = []
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(max_steps):
            r = agent.step(world, verbose=False)
            x, y = agent.l1.position
            zone_steps += world.get_cell(x, y) == 'danger'
            max_caution = max(max_caution, agent.caution)
            if agent.l1.holding and grabbed is None:
                grabbed = agent.l1.holding.get('color')
            actions.append((r['action'], tuple(r['position'])))
            trace.append({'action': r['action'], 'pos': (x, y), 'dir': agent.l1.direction,
                          'in_danger': world.get_cell(x, y) == 'danger',
                          'fear': agent.l2.qualia['fear'], 'leader': agent.l5.sync_type,
                          'strength': agent.l5.leader_strength, 'caution': agent.caution,
                          'energy': agent.l1.energy})
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return {'trace': trace, 'actions': actions, 'end': end, 'steps': len(actions), 'energy': agent.l1.energy,
            'landings': agent.danger_landings, 'pain': agent.pain_count,
            'fatigue': agent.fatigue_count, 'changed': agent.cautious_moves,
            'zone_steps': zone_steps, 'max_caution': max_caution, 'grabbed': grabbed}


def sign_test(xs, ys):
    """同じシードどうしの符号検定（両側、同じ値は除く）。返り値: (xs が大きい数, 小さい数, p)"""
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


def print_trace(run_result, title):
    print("=" * 96)
    print(title)
    print("=" * 96)
    print(f"{'歩':>3} {'行動':<12}{'位置':<8}{'向き':<4}{'危険マス':<8}{'恐怖':>5}  {'主導':<4}{'強さ':>5}  {'用心':>5}  {'E':>5}")
    for i, t in enumerate(run_result['trace']):
        zone = "中" if t['in_danger'] else "-"
        print(f"{i + 1:>3} {t['action']:<14}{str(t['pos']):<10}{t['dir']:<6}{pad(zone, 10)}{t['fear']:>5.2f}  "
              f"{(t['leader'] or '-'):<6}{t['strength']:>5.2f}  {t['caution']:>5.2f}  {t['energy']:>5.2f}")
    print(f"  危険マスに踏み込んだ回数 {run_result['landings']}、痛み {run_result['pain']}、疲労 {run_result['fatigue']}、"
          f"ステップ {run_result['steps']}、終わり方 {run_result['end']}")


def main():
    saved = (h.HIDA.MODE_FROM_LEADER, h.HIDA.CAUTION_ROUTE, h.HIDA.CAUTION_CHOICE)
    results = {}
    for sname, mode, route, choice, cls in SETTINGS:
        h.HIDA.MODE_FROM_LEADER, h.HIDA.CAUTION_ROUTE, h.HIDA.CAUTION_CHOICE = mode, route, choice
        for name, gm, go, e, ms in sp.SCENARIOS:
            for label, k in (("なし", 0.0), ("あり", 0.5)):
                results[(sname, name, label)] = [run(s, k, gm, go, e, ms, cls) for s in range(N_SEEDS)]
    h.HIDA.MODE_FROM_LEADER, h.HIDA.CAUTION_ROUTE, h.HIDA.CAUTION_CHOICE = saved
    ab.clean_persistence()

    base = SETTINGS[0][0]
    for name, gm, go, e, ms in sp.SCENARIOS:
        print("=" * 132)
        print(f"{name}   (初期エネルギー {e}, 最大 {ms} ステップ, {N_SEEDS} シード)")
        print("  " + pad("設定", 26) + pad("引き込み", 9) + f"{'ゴール':>4} {'残りE':>6} {'歩数':>6} "
              f"{'危険マス':>6} {'痛み':>4} {'疲労':>4} {'向き変更':>6} {'用心最大':>6} {'行動同じ':>7}   "
              f"危険マスの設定1との差（減った/増えた、p）   取った色")
        for sname, *_ in SETTINGS:
            for label in ("なし", "あり"):
                runs = results[(sname, name, label)]
                ref = results[(base, name, label)]
                n = len(runs)
                same = sum(a['actions'] == b['actions'] for a, b in zip(runs, ref))
                more, less, p = sign_test([r['landings'] for r in runs], [r['landings'] for r in ref])
                diff = "-" if sname == base else f"{less:>2} / {more:<2}  p = {p:.3f}"
                colors = {}
                for r in runs:
                    colors[r['grabbed'] or 'なし'] = colors.get(r['grabbed'] or 'なし', 0) + 1
                cs = " ".join(f"{c}:{v}" for c, v in sorted(colors.items()))
                print("  " + pad(sname, 26) + pad(label, 9) +
                      f"{sum(r['end'] == 'goal' for r in runs):>5} {sum(r['energy'] for r in runs) / n:>6.3f} "
                      f"{sum(r['steps'] for r in runs):>6} {sum(r['landings'] for r in runs):>7} "
                      f"{sum(r['pain'] for r in runs):>5} {sum(r['fatigue'] for r in runs):>5} "
                      f"{sum(r['changed'] for r in runs):>7} {max(r['max_caution'] for r in runs):>8.2f} "
                      f"{same:>5}/{n}   {diff:<36}   {cs}")

    # ほかの量も、設定2（標準）と設定1を同じシードどうしで比べる
    std = SETTINGS[1][0]
    print("=" * 132)
    print("設定2（道に返す）と設定1（返さない）の差。同じシードどうしの符号検定（両側）、引き込みなし")
    for name, *_ in sp.SCENARIOS[:3] + sp.SCENARIOS[5:]:
        a, b = results[(std, name, "なし")], results[(base, name, "なし")]
        parts = []
        for key, label in (('landings', '危険マス'), ('pain', '痛み'), ('fatigue', '疲労'),
                           ('steps', 'ステップ'), ('energy', '残りエネルギー')):
            more, less, p = sign_test([r[key] for r in a], [r[key] for r in b])
            parts.append(f"{label}: 増 {more:>2} / 減 {less:>2} (p = {p:.3f})")
        print("  " + pad(name, 22) + "   ".join(parts))

    a_name = sp.SCENARIOS[0][0]
    for sname in (base, std):
        print_trace(results[(sname, a_name, "なし")][0], f"1回分の記録：{a_name}、シード 0、引き込みなし   〔{sname}〕")


if __name__ == "__main__":
    main()
