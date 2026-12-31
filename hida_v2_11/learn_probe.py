"""
learn_probe.py
やり方を経験で覚えるかを数える（v2.11 の本体で実行する版）。

1つの個体に、同じ場面を EPISODES 回くり返させる。やり方の記憶（agent.l4.ways）だけを
次の回に引き継ぐ。ほかの記憶（長期記憶・変調値のファイル）は毎回消す。

比べる設定:
  1. 決まりを書いてある      （v2.6 と同じ。覚えない）
  2. 教えてから始める        （最初の記憶として v2.6 までの決まりを入れておく。経験で値が動く）
  3. 何も教えずに始める      （記憶は空。経験だけで覚える）

場面:
  迂回・往復               … 危険ゾーンが出発点とボールのあいだにある。エネルギー 1.0
  迂回・往復 低エネルギー  … 同じ世界を、エネルギー 0.3 で始める
  C 低エネルギー           … もとの世界。物の位置は知っている。エネルギー 0.3
  B 低エネルギー           … もとの世界。何も知らない。エネルギー 0.3

見るもの:
  回ごとの、ゴール到達・力尽きた・危険マスに踏み込んだ回数・休んだ回数（個体の平均）。
  最後に覚えていたやり方（場面ごとに、いちばん値の高いやり方が何だった個体が何体か）。

実行: python3 learn_probe.py        （10分ほどかかります）
依存: Python標準ライブラリのみ（hida_unified_v2_11.py と同じフォルダで実行）
"""
import io, contextlib, random, copy

import hida_unified_v2_11 as h
import test_entrainment_ablation as ab

N_INDIVIDUALS = 20
EPISODES = 20
MAX_STEPS = 300
ENTRAIN_K = 0.0
SETTINGS = (
    # 名前, LEARN_WAYS, TEACH_WAYS
    ("1 決まりを書いてある（v2.6）", False, False),
    ("2 教えてから始める",          True,  True),
    ("3 何も教えずに始める",        True,  False),
)
SCENES = (
    # 名前, 世界, 地図を与える, 物の位置を与える, 初期エネルギー
    ("迂回・往復",              'detour', True,  True,  1.0),
    ("迂回・往復 低エネルギー", 'detour', True,  True,  0.3),
    ("C 低エネルギー",          'test',   False, True,  0.3),
    ("B 低エネルギー",          'test',   False, False, 0.3),
)
BLOCKS = ((1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20))


def run(seed, kind, give_map, give_objects, energy, ways):
    """1回分。ways が None でなければ、やり方の記憶として引き継ぐ（中身は書き換えられる）"""
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_detour_world(round_trip=True) if kind == 'detour' else h.create_test_world()
        agent = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3})
    if ways is not None:
        agent.l4.ways = ways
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
    agent.l5.ENTRAIN_K = ENTRAIN_K
    if give_objects:
        agent.l4.found_objects.update(objects)
    if give_map:
        for x in range(1, 9):
            for y in range(1, 9):
                agent.l4.internal_map[(x, y)] = \
                    'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    end, steps, trace = 'timeout', 0, []
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(MAX_STEPS):
            r = agent.step(world, verbose=False)
            steps += 1
            trace.append((r['action'], tuple(r['position']), agent.way, agent.way_key,
                          agent.caution, agent.weariness, agent.l2.valence, agent.l1.energy))
            if r['goal_reached']:
                end = 'goal'; break
            if agent.l1.energy <= 0:
                end = 'energy0'; break
        agent.remember_ways()    # 力尽きた・時間切れのときも、振り返って覚える
    return {'end': end, 'steps': steps, 'landings': agent.danger_landings, 'pain': agent.pain_count,
            'rests': agent.rest_count, 'energy': agent.l1.energy, 'trace': trace,
            'log': list(agent.way_log)}


def pad(text, width):
    return text + ' ' * max(0, width - sum(2 if ord(c) > 255 else 1 for c in text))


def key_name(key):
    stronger, here, ahead = key
    return f"{stronger}が強い・{'危険マスの中' if here else '危険マスの外'}・{'この先に危険' if ahead else 'この先は安全'}"


def print_memory(memories):
    """個体ごとの最後の記憶をまとめる"""
    keys = sorted({k for m in memories for k in m}, key=lambda k: (k[0], k[1], k[2]))
    print(f"    {pad('場面', 52)}{'覚えていた個体':>8}   いちばん値の高いやり方（個体数）       値の平均  まっすぐ / 避ける / 休む")
    for key in keys:
        have = [m[key] for m in memories if key in m and m[key]]
        if not have:
            continue
        best = {}
        for entry in have:
            top = max(entry, key=lambda w: entry[w][0])
            best[top] = best.get(top, 0) + 1
        means = []
        for way in h.HIDA.WAYS:
            vals = [entry[way][0] for entry in have if way in entry]
            means.append(f"{sum(vals) / len(vals):+.2f}" if vals else "  -  ")
        bs = "  ".join(f"{w} {n}" for w, n in sorted(best.items(), key=lambda x: -x[1]))
        print(f"    {pad(key_name(key), 52)}{len(have):>6}/{len(memories)}   {pad(bs, 34)}   {' / '.join(means)}")


def print_trace(result, title, limit=60):
    print("=" * 110)
    print(title)
    print("=" * 110)
    print(f"{'歩':>3} {'行動':<12}{'位置':<8}{'やり方':<8}{'場面':<40}{'用心':>5} {'休みたさ':>6} {'快不快':>6} {'E':>5}")
    for i, (action, pos, way, key, caution, weary, valence, energy) in enumerate(result['trace'][:limit]):
        kn = key_name(key) if key else "-"
        print(f"{i + 1:>3} {action:<14}{str(pos):<10}{pad(way or '-', 10)}{pad(kn, 50)}{caution:>5.2f} {weary:>8.2f} {valence:>+6.2f} {energy:>5.2f}")
    if len(result['trace']) > limit:
        print(f"  …（以下 {len(result['trace']) - limit} ステップ省略）")
    print(f"  ステップ {result['steps']}、危険マスに踏み込んだ回数 {result['landings']}、痛み {result['pain']}、"
          f"休んだ回数 {result['rests']}、終わり方 {result['end']}")
    for outcome, used in result['log']:
        print(f"  振り返り: 結果 {outcome:+.2f}  ←  " + "、".join(f"［{key_name(k)}］で{w}" for k, w in used))


def main():
    saved = (h.HIDA.LEARN_WAYS, h.HIDA.TEACH_WAYS)
    results, memories, examples = {}, {}, {}
    for sname, learn, teach in SETTINGS:
        h.HIDA.LEARN_WAYS, h.HIDA.TEACH_WAYS = learn, teach
        for scene_i, (name, kind, gm, go, e) in enumerate(SCENES):
            per_episode = [[] for _ in range(EPISODES)]
            mems = []
            for ind in range(N_INDIVIDUALS):
                ways = None
                if learn:
                    ways = h.HIDA.taught_ways() if teach else {}
                for ep in range(EPISODES):
                    seed = scene_i * 100000 + ind * 1000 + ep
                    r = run(seed, kind, gm, go, e, ways)
                    per_episode[ep].append(r)
                    if ind == 0 and learn and not teach:
                        examples[(name, ep)] = r
                if learn:
                    mems.append(copy.deepcopy(ways))
            results[(sname, name)] = per_episode
            memories[(sname, name)] = mems
    h.HIDA.LEARN_WAYS, h.HIDA.TEACH_WAYS = saved
    ab.clean_persistence()

    for name, kind, gm, go, e in SCENES:
        print("=" * 110)
        print(f"{name}   (初期エネルギー {e}, 最大 {MAX_STEPS} ステップ, 個体 {N_INDIVIDUALS}, 各 {EPISODES} 回, 引き込み K={ENTRAIN_K})")
        for sname, learn, teach in SETTINGS:
            per_episode = results[(sname, name)]
            print(f"  [{sname}]")
            print(f"    {'回':<8}{'ゴール':>6}{'力尽きた':>8}{'時間切れ':>8}{'危険マス':>8}{'痛み':>6}{'休んだ':>8}{'ステップ':>8}{'残りE':>7}")
            for a, b in BLOCKS:
                runs = [r for ep in range(a - 1, b) for r in per_episode[ep]]
                n = len(runs)
                label = f"{a}回目" if a == b else f"{a}〜{b}回目"
                print(f"    {pad(label, 10)}{100 * sum(r['end'] == 'goal' for r in runs) / n:>5.0f}%"
                      f"{100 * sum(r['end'] == 'energy0' for r in runs) / n:>7.0f}%"
                      f"{100 * sum(r['end'] == 'timeout' for r in runs) / n:>7.0f}%"
                      f"{sum(r['landings'] for r in runs) / n:>8.2f}{sum(r['pain'] for r in runs) / n:>6.2f}"
                      f"{sum(r['rests'] for r in runs) / n:>8.1f}{sum(r['steps'] for r in runs) / n:>8.1f}"
                      f"{sum(r['energy'] for r in runs) / n:>7.2f}")
            if learn:
                print(f"    最後に覚えていたやり方")
                print_memory(memories[(sname, name)])

    # 何も教えない個体の1体目が、覚えていく様子
    scene = SCENES[0][0]
    for ep in (0, 1, 2):
        if (scene, ep) in examples:
            print_trace(examples[(scene, ep)], f"1体目の記録：{scene}、何も教えずに始める、{ep + 1}回目")
    scene = SCENES[2][0]
    for ep in (0, 1, 2, 3):
        if (scene, ep) in examples:
            print_trace(examples[(scene, ep)], f"1体目の記録：{scene}、何も教えずに始める、{ep + 1}回目", limit=45)


if __name__ == "__main__":
    main()
