"""
sleep_probe.py
眠ると経験が残るか、眠らないと残らないかを数える（v2.8 で作った測定を、v2.13 の本体で実行する版）。本体は1体。LLM は使わない。

場面は v2.7 の learn_probe.py と同じ、迂回できる世界の往復（危険ゾーンが出発点とボールのあいだにある）。
出発点 (1, 4) を帰る場所にする。8 と 9 のほかは、何も教えずに始める（やり方の記憶は空）。

1日 = 起きる（置き場の記憶を読む）→ 出来事を何回か → 終わりの合図 → 帰る → 眠る（記憶を置き場に書く）。
日が変わるたびに、本体は作り直す。前の日から引き継がれるのは、置き場に書かれた記憶だけ。
やり方の値は、出来事が終わるたびにその場で直す（その日のうちは使える）。眠ると、それが次の日に残る。

比べる設定:
  1. 毎日眠る（1日に1回）
  2. 眠らずに終える                 … 合図を出さずに終える（窓を閉じたのと同じ）
  3. 1日に5回、まとめて眠る
  4. 運ばない                       … 力尽きた本体・帰れない本体を、帰る場所に運ばない（その日は眠れない）
5. 値を直すのを眠ってからにする   … 試した形（HIDA.LEARN_AT_SLEEP = True）。毎日眠る
  6. 目盛りを持ち越さない           … 層ごとの活動量の目盛りを、起きるたびに初めの値に戻す（HIDA.KEEP_SCALE = False）。毎日眠る
  7. 眠ってから直す・運ばない       … 5 で、力尽きた本体・帰れない本体を運ばない場合
  8. 教えてから始める               … 最初の記憶として v2.6 までの決まりを入れておく。毎日眠る
  9. 教えて、帰り道も振り返る       … 試した形（HIDA.REVIEW_WAY_HOME = True）。8 で、帰り道を1回の出来事として振り返る

力尽きた本体は自分では帰れない。合図のあと HOME_TICKS ステップ待っても帰れない本体もいる
（効かないやり方を続けて、動けなくなっている）。4 以外では、どちらも、帰る場所に運んで眠らせている
（これまでの測定で、力尽きた回・時間切れの回のあとに本体を出発点へ戻していたのと同じ扱い。
待っても帰れなかったときは、時間切れと同じく、そこで出来事を区切ってから運ぶ）。4 は、運ばない場合。

実行: python3 sleep_probe.py        （数分かかります）
依存: Python標準ライブラリのみ（hida_unified_v2_13.py と同じフォルダで実行）
"""
import io, os, contextlib, random, tempfile, shutil

import hida_unified_v2_13 as h
import test_entrainment_ablation as ab
from learn_probe import pad, key_name

N_INDIVIDUALS = 20
TRIALS = 20              # 1体あたりの出来事の回数（全部で）
MAX_STEPS = 300
HOME_TICKS = 100         # 合図のあと、眠るまで待つ上限
HOME = (1, 4)
SETTINGS = (
    # 名前, 1日の回数, 眠るか, 力尽きたら・帰れなかったら運ぶか, 値を直すのを眠ってからにするか, 目盛りを持ち越すか, 教えるか, 帰り道も振り返るか
    ("1 毎日眠る（1日に1回）",          1, True,  True,  False, True,  False, False),
    ("2 眠らずに終える",                1, False, True,  False, True,  False, False),
    ("3 1日に5回、まとめて眠る",        5, True,  True,  False, True,  False, False),
    ("4 運ばない",                      1, True,  False, False, True,  False, False),
    ("5 値を直すのを眠ってからにする",  1, True,  True,  True,  True,  False, False),
    ("6 目盛りを持ち越さない",          1, True,  True,  False, False, False, False),
    ("7 眠ってから直す・運ばない",      1, True,  False, True,  True,  False, False),
    ("8 教えてから始める",              1, True,  True,  False, True,  True,  False),
    ("9 教えて、帰り道も振り返る",      1, True,  True,  False, True,  True,  True),
)
SCENES = (
    # 名前, 初期エネルギー
    ("迂回・往復",              1.0),
    ("迂回・往復 低エネルギー", 0.3),
)
BLOCKS = ((1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20))
OBJECTS = {(7, 4): {'name': 'ball', 'color': 'red'}, (1, 6): {'name': 'goal', 'color': None}}


def new_day(memory_dir):
    """起きる。本体を作り直し、置き場の記憶を読む"""
    with contextlib.redirect_stdout(io.StringIO()) as out:
        body = h.HIDA(color_preference={'red': 1.0, 'blue': 0.3, 'green': 0.3},
                      name="A", memory_dir=memory_dir)
    body.home = HOME
    body.l5.ENTRAIN_K = 0.0
    body.wake_message = out.getvalue()
    return body


def trial(body, seed, energy):
    """出来事1回分。世界は作り直す。本体は出発点に戻し、エネルギーを決めた値にする"""
    random.seed(seed)
    world = h.create_detour_world(round_trip=True)
    world.add_body(body)
    body.l1.position, body.l1.direction = list(HOME), 'E'
    body.l1.energy, body.l1.fatigue, body.l1.holding = energy, 0.0, None
    body.down = False     # v2.9: 前の出来事で倒れていても、出発点に戻して、起こす（1日に何回か出来事がある設定のため）
    body.l4.found_objects.update({p: dict(o) for p, o in OBJECTS.items()})
    for x in range(1, 9):
        for y in range(1, 9):
            body.l4.internal_map[(x, y)] = 'danger' if world.get_cell(x, y) == 'danger' else 'empty'
    landings0, rests0 = body.danger_landings, body.rest_count
    end, steps = 'timeout', 0
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(MAX_STEPS):
            r = body.step(world, verbose=False)
            steps += 1
            if r['goal_reached']:
                end = 'goal'; break
            if body.l1.energy <= 0:
                end = 'energy0'; break
        if end != 'goal':
            body.remember_ways()      # 力尽きた・時間切れのときも、結果を覚えておく
    return world, {'end': end, 'steps': steps, 'landings': body.danger_landings - landings0,
                   'rests': body.rest_count - rests0, 'energy': body.l1.energy}


def go_to_sleep(body, world, carry):
    """終わりの合図。歩いて帰って眠る。
    
    返す値: 'self'（自分で帰って眠った）／'carried'（運ばれて眠った）／None（眠れなかった）
    力尽きた本体と、HOME_TICKS 待っても帰れない本体は、carry のときだけ運ぶ。
    """
    def carry_home():
        if not carry:
            return None
        body.l1.position = list(HOME)
        body.sleep()
        return 'carried'
    with contextlib.redirect_stdout(io.StringIO()):
        if body.l1.energy <= 0:
            return carry_home()
        body.call_home()
        for _ in range(HOME_TICKS):
            body.step(world, verbose=False)
            if body.asleep:
                return 'self'
            if body.l1.energy <= 0:
                body.remember_ways()
                return carry_home()
        body.remember_ways()          # 待っても帰れなかった。時間切れと同じく、ここで区切る
        return carry_home()


def main():
    saved = (h.HIDA.TEACH_WAYS, h.HIDA.LEARN_AT_SLEEP, h.HIDA.KEEP_SCALE, h.HIDA.REVIEW_WAY_HOME)
    results, memories, slept, messages = {}, {}, {}, {}
    for sname, per_day, do_sleep, carry, at_sleep, keep_scale, teach, review_home in SETTINGS:
        h.HIDA.TEACH_WAYS, h.HIDA.LEARN_AT_SLEEP, h.HIDA.KEEP_SCALE, h.HIDA.REVIEW_WAY_HOME = \
            teach, at_sleep, keep_scale, review_home
        for scene_i, (name, energy) in enumerate(SCENES):
            per_trial = [[] for _ in range(TRIALS)]
            mems, nights, unslept_seen = [], [], 0
            how = {'self': 0, 'carried': 0, None: 0}
            for ind in range(N_INDIVIDUALS):
                memory_dir = tempfile.mkdtemp(prefix="hida_sleep_")
                ab.clean_persistence()
                body, world, n = None, None, 0
                for t in range(TRIALS):
                    if t % per_day == 0:
                        body = new_day(memory_dir)
                        if not body.slept_last:
                            unslept_seen += 1
                    world, r = trial(body, scene_i * 100000 + ind * 1000 + t, energy)
                    per_trial[t].append(r)
                    if (t + 1) % per_day == 0 and do_sleep:
                        got = go_to_sleep(body, world, carry)
                        how[got] += 1
                        n += got is not None
                # 置き場に残った、やり方の記憶（ways.json が無ければ、何も残っていない）
                if os.path.exists(os.path.join(memory_dir, "ways.json")):
                    mems.append({k: {w: list(v) for w, v in ways.items()}
                                 for k, ways in new_day(memory_dir).l4.ways.items()})
                else:
                    mems.append({})
                nights.append(n)
                shutil.rmtree(memory_dir, ignore_errors=True)
            results[(sname, name)] = per_trial
            memories[(sname, name)] = mems
            slept[(sname, name)] = (nights, how)
            messages[(sname, name)] = unslept_seen
    h.HIDA.TEACH_WAYS, h.HIDA.LEARN_AT_SLEEP, h.HIDA.KEEP_SCALE, h.HIDA.REVIEW_WAY_HOME = saved
    h.HIDA.TEACH_WAYS = False
    ab.clean_persistence()

    for name, energy in SCENES:
        print("=" * 110)
        print(f"{name}   (初期エネルギー {energy}, 最大 {MAX_STEPS} ステップ, 個体 {N_INDIVIDUALS}, 各 {TRIALS} 回。8 と 9 のほかは、何も教えずに始める)")
        for sname, per_day, do_sleep, carry, at_sleep, keep_scale, teach, review_home in SETTINGS:
            per_trial = results[(sname, name)]
            nights, how = slept[(sname, name)]
            days = TRIALS // per_day
            total = days * N_INDIVIDUALS
            print(f"  [{sname}]   {days} 日 × {N_INDIVIDUALS} 体 = {total} 日のうち、"
                  f"自分で帰って眠った {how['self']}、運ばれて眠った {how['carried']}、眠れなかった {total - how['self'] - how['carried']}"
                  f"   （起きたときに「前の回は眠らずに終わった」と分かった回数 {messages[(sname, name)]}）")
            print(f"    {'回':<8}{'ゴール':>6}{'力尽きた':>8}{'時間切れ':>8}{'危険マス':>8}{'休んだ':>8}{'ステップ':>8}{'残りE':>7}")
            for a, b in BLOCKS:
                runs = [r for t in range(a - 1, b) for r in per_trial[t]]
                n = len(runs)
                label = f"{a}回目" if a == b else f"{a}〜{b}回目"
                print(f"    {pad(label, 10)}{100 * sum(r['end'] == 'goal' for r in runs) / n:>5.0f}%"
                      f"{100 * sum(r['end'] == 'energy0' for r in runs) / n:>7.0f}%"
                      f"{100 * sum(r['end'] == 'timeout' for r in runs) / n:>7.0f}%"
                      f"{sum(r['landings'] for r in runs) / n:>8.2f}{sum(r['rests'] for r in runs) / n:>8.1f}"
                      f"{sum(r['steps'] for r in runs) / n:>8.1f}{sum(r['energy'] for r in runs) / n:>7.2f}")
            mems = memories[(sname, name)]
            have = sum(1 for m in mems if m)
            print(f"    置き場に、やり方の記憶が残っていた個体   {have} / {len(mems)}")
            keys = sorted({k for m in mems for k in m})
            for key in keys:
                es = [m[key] for m in mems if key in m and m[key]]
                best = {}
                for entry in es:
                    top = max(entry, key=lambda w: entry[w][0])
                    best[top] = best.get(top, 0) + 1
                bs = "  ".join(f"{w} {c}" for w, c in sorted(best.items(), key=lambda x: -x[1]))
                print(f"      {pad(key_name(key), 52)}{len(es):>3} 体   いちばん値の高いやり方: {bs}")

    # 眠らずに終わった回が、次に起きたときに分かる様子
    print("=" * 110)
    print("眠らずに終わった回の表示")
    memory_dir = tempfile.mkdtemp(prefix="hida_sleep_")
    body = new_day(memory_dir)
    print(f"  1日目に起きたとき: slept_last = {body.slept_last}   表示: {body.wake_message.strip() or '（なし）'}")
    world, r = trial(body, 0, 1.0)
    print(f"  1日目: 出来事1回（{r['end']}）。合図を出さずに終える")
    body = new_day(memory_dir)
    print(f"  2日目に起きたとき: slept_last = {body.slept_last}   表示: {body.wake_message.strip() or '（なし）'}")
    world, r = trial(body, 1, 1.0)
    ok = go_to_sleep(body, world, True)
    print(f"  2日目: 出来事1回（{r['end']}）。合図を出す → {'自分で帰って眠った' if ok == 'self' else ok}")
    body = new_day(memory_dir)
    print(f"  3日目に起きたとき: slept_last = {body.slept_last}   表示: {body.wake_message.strip() or '（なし）'}"
          f"   覚えている場面の数 {len(body.l4.ways)}   眠った回数 {body.days}")
    shutil.rmtree(memory_dir, ignore_errors=True)
    h.HIDA.TEACH_WAYS = saved[0]
    ab.clean_persistence()


if __name__ == "__main__":
    main()
