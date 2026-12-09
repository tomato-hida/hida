"""
graded_probe.py
主導と同期を、あり／なしで切らずに強さのまま見る（v2.3 の本体で実行する版）。

既定の SyncState（盛り上がり 0.30 以上だけを主導とする）と、
SyncStateGraded（盛り上がりが少しでもあれば主導とする）を比べる。

見るもの:
  1. 同期の強さの段階（はっきり／弱い／かすか／なし）が、場面ごとにどう分かれるか。
     場面は3つ:
       危険の中     … 危険ゾーンの中にいる
       恐怖が残る   … 危険ゾーンの外にいて、恐怖が 0.05 以上ある
                       （ゾーンを出たあとと、ゾーンを見つけて入る前）
       それ以外
  2. 主導した回数（強い主導＝0.30 以上、弱い主導＝0.30 未満）
  3. 集中（直近5ステップで、主導の強さが1つの層に偏っている度合い）
  4. 行動とゴール到達が、既定の SyncState と同じか
  5. 1回分の記録（シナリオ C、シード 0）

実行: python3 graded_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_3.py と同じフォルダで実行）
"""
import io, contextlib, random

import hida_unified_v2_3 as h
import scenario_probe as sp
import test_entrainment_ablation as ab

N_SEEDS = sp.N_SEEDS
LAYERS = ("L2", "L3", "L4")
LEVEL_NAMES = [name for _, name in h.SYNC_LEVELS]
SITUATIONS = ("危険の中", "恐怖が残る", "それ以外")
FEAR_LEFT = 0.05          # これ以上なら「恐怖が残っている」とする
VERSIONS = (("切る版（既定）", h.SyncState), ("強さのまま見る版", h.SyncStateGraded))


def run(seed, k, give_map, give_objects, energy, max_steps, l5_class):
    """scenario_probe.run と同じ手順。同期スコア、恐怖、危険ゾーンにいるかも記録する"""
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
    series, actions, end = [], [], 'timeout'
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(max_steps):
            r = agent.step(world, verbose=False)
            x, y = agent.l1.position
            in_danger = world.get_cell(x, y) == 'danger'
            fear = agent.l2.qualia['fear']
            series.append({'leader': agent.l5.sync_type,
                           'strength': agent.l5.leader_strength,
                           'score': agent.l5.sync_score,
                           'on': agent.l5.sync_on,
                           'fear': fear,
                           'in_danger': in_danger,
                           'situation': ("危険の中" if in_danger else
                                         "恐怖が残る" if fear >= FEAR_LEFT else "それ以外"),
                           'action': r['action']})
            actions.append((r['action'], tuple(r['position'])))
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
    return series, actions, end


def level_of(st):
    return h.sync_level_name(st['score'], st['on'])


def print_levels(runs):
    steps = [st for s, _, _ in runs for st in s]
    print(f"    {'場面':<10}{'ステップ':>6}   " + "  ".join(f"{n:>8}" for n in LEVEL_NAMES))
    for sit in SITUATIONS + ("全体",):
        sel = steps if sit == "全体" else [st for st in steps if st['situation'] == sit]
        if not sel:
            print(f"    {sit:<10}{0:>6}   （なし）")
            continue
        cells = []
        for n in LEVEL_NAMES:
            c = sum(level_of(st) == n for st in sel)
            cells.append(f"{c:>4}({100 * c / len(sel):>3.0f}%)")
        pad = max(0, 10 - sum(2 if ord(ch) > 255 else 1 for ch in sit))
        print(f"    {sit}{' ' * pad}{len(sel):>6}   " + "  ".join(cells))


def print_leaders(runs):
    steps = [st for s, _, _ in runs for st in s]
    led = [st for st in steps if st['leader']]
    strong = sum(st['strength'] >= 0.30 for st in led)
    by = "  ".join(f"{L} {sum(st['leader'] == L for st in led):>4}" for L in LAYERS)
    shares = []
    for s, _, _ in runs:
        for i in range(len(s)):
            top, share, _mean = h.focus_of(s, i)
            if top:
                shares.append(share)
    focus = f"{sum(shares) / len(shares):.2f}" if shares else "-"
    one = 100 * sum(x >= 0.999 for x in shares) / len(shares) if shares else 0
    print(f"    主導あり {len(led):>4} / {len(steps)}（強い {strong}、弱い {len(led) - strong}）   {by}"
          f"   集中の平均 {focus}（1つの層だけ {one:.0f}%）   ゴール {sum(e == 'goal' for _, _, e in runs)}")


def print_one(series, title):
    print("=" * 100)
    print(title)
    print("=" * 100)
    print(f"{'歩':>3} {'行動':<14}{'場面':<12}{'恐怖':>5}  {'主導':<4}{'強さ':>5}  {'同期の強さ':<14}{'集中（直近5歩）'}")
    for i, st in enumerate(series):
        act = str(st['action'])
        pad = max(0, 14 - sum(2 if ord(c) > 255 else 1 for c in act))
        sit = st['situation']
        pad2 = max(0, 12 - sum(2 if ord(c) > 255 else 1 for c in sit))
        lv = f"{st['score']:.2f} {level_of(st)}"
        pad3 = max(0, 16 - sum(2 if ord(c) > 255 else 1 for c in lv))
        top, share, mean = h.focus_of(series, i)
        fc = f"{top} {share:.0%} (平均{mean:.2f})" if top else "-"
        print(f"{i + 1:>3} {act}{' ' * pad}{sit}{' ' * pad2}{st['fear']:>5.2f}  "
              f"{(st['leader'] or '-'):<4}{st['strength']:>5.2f}  {lv}{' ' * pad3}{fc}")


def main():
    results = {}
    for vname, cls in VERSIONS:
        for name, gm, go, e, ms in sp.SCENARIOS:
            for label, k in (("なし", 0.0), ("あり", 0.5)):
                results[(vname, name, label)] = [run(s, k, gm, go, e, ms, cls) for s in range(N_SEEDS)]
    ab.clean_persistence()

    base = VERSIONS[0][0]
    for name, gm, go, e, ms in sp.SCENARIOS:
        print("=" * 100)
        print(f"{name}   (初期エネルギー {e}, 最大 {ms} ステップ, {N_SEEDS} シード)")
        for label in ("なし", "あり"):
            for vname, _ in VERSIONS:
                runs = results[(vname, name, label)]
                same = sum(a[1] == b[1] for a, b in zip(runs, results[(base, name, label)]))
                print(f"  [{vname}・引き込み{label}]   行動と位置の並びが切る版と同じ: {same} / {N_SEEDS}")
                print_levels(runs)
                print_leaders(runs)

    c = sp.SCENARIOS[2]
    for vname, _ in VERSIONS:
        series = results[(vname, c[0], "あり")][0][0]
        print_one(series, f"1回分の記録：{c[0]}、シード 0、引き込みあり   〔{vname}〕")


if __name__ == "__main__":
    main()
