"""
town_probe.py
もっと広い世界に、本体を何体も置いて、何日も続けて動かす（v2.17）。LLM は使わない。

  世界: 既定は 31×31（外側は壁、中は 29×29）。本体 10 体。ゴール 3、ボール 30（赤・青・緑を 10 ずつ）、充電できる場所 5。
        置き方は、系統ごとに、くじで決める（帰る場所どうしは 6 マス以上離す）。ボールは、毎朝、同じ場所に置き直される。
        --move-every N で、N 日ごとに、充電できる場所が全部、別の場所へ移る（本体には知らせない）。
  知り合い: 本体ごとに、帰る場所が近い順に --know 体。その相手についてだけ、「倒れていたら、ここへ運ぶ」を教える。
            （--know 0 なら、誰も誰も知らない。--know 99 なら、全員が全員を知っている）
            A が B を知っていても、B が A を知っているとは限らない。
  教えること: 回り込む・運ぶ・補給する・充電できる場所の使い方・知り合いを探しに行く（v2.17 までに教えたこと）、
              知り合いを運ぶ先、いちばん近いゴールの場所。ボールと充電できる場所の場所、地図は教えない。
  1日: DAY_LEN ステップ目に終わりの合図。そのあと HOME_TICKS ステップ待つ。

  v2.16 までの測定（wide_probe.py）との違い:
    倒れた本体は、運ばれるまで、その場に倒れたまま（夜を越しても、次の朝、帰る場所には戻らない。エネルギーも戻らない）。
    帰り着けなかった本体は、次の朝、その場から、そのときのエネルギーとバッテリーで続ける。
    （wide_probe.py は、毎朝、全員を帰る場所に、エネルギー満タンで置き直していた）

数えるもの:
  倒れた回数、運ばれるまでの日数、最後まで倒れたままだった数、見かけなかったと気づいた回数、探しに行った結果、
  届けた数、知り合いを見かけた日の割合

実行:
  python3 town_probe.py                                  … 5 系統 × 60 日、10 体、知り合い 3 体、充電できる場所は 5 日ごとに移る
  python3 town_probe.py --no-notice                      … 見かけなくても気づかない（v2.16 と同じ本体）
  python3 town_probe.py --know 99                        … 全員が全員を知っている
  python3 town_probe.py --bodies 20 --size 41
依存: Python標準ライブラリのみ（hida_unified_v2_17.py と同じフォルダで実行）
"""
import io, os, shutil, random, argparse, contextlib, statistics, tempfile

import hida_unified_v2_17 as h
import test_entrainment_ablation as ab
import contest_probe as c

PREF = {'red': 1.0, 'blue': 0.3, 'green': 0.3}
COLORS = ('red', 'blue', 'green')
DIRS = ('N', 'E', 'S', 'W')


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else float('nan')


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def pick_cells(rng, size, n, taken, apart=0):
    """空いたマスを n 個。apart > 0 なら、選んだものどうしを apart マス以上離す"""
    out, tries = [], 0
    while len(out) < n:
        tries += 1
        cell = (rng.randint(1, size - 2), rng.randint(1, size - 2))
        if cell in taken or cell in out:
            continue
        if apart and tries < 5000 and any(dist(cell, o) < apart for o in out):
            continue
        out.append(cell)
    return out


def layout(line, size, n_bodies, n_goals, n_balls, n_chargers):
    """系統ごとの、世界の置き方（帰る場所、ゴール、ボール）。充電できる場所は chargers_for で別に決める"""
    rng = random.Random(line * 104729 + 17)
    homes = pick_cells(rng, size, n_bodies, set(), apart=6)
    goals = pick_cells(rng, size, n_goals, set(homes), apart=8)
    balls = pick_cells(rng, size, n_balls, set(homes) | set(goals))
    return {'homes': homes, 'goals': goals, 'balls': {b: COLORS[i % 3] for i, b in enumerate(balls)},
            'dirs': [DIRS[rng.randint(0, 3)] for _ in homes], 'n_chargers': n_chargers}


def chargers_for(line, day, lay, size, move_every):
    epoch = (day // move_every) if move_every else 0
    rng = random.Random(line * 7919 + epoch * 31 + 5)
    taken = set(lay['homes']) | set(lay['goals']) | set(lay['balls'])
    return pick_cells(rng, size, lay['n_chargers'], taken, apart=4)


def name_of(i):
    return chr(ord('A') + i) if i < 26 else f"Z{i}"


def acquaintances(lay, know):
    """本体ごとに、帰る場所が近い順に know 体"""
    homes = lay['homes']
    out = {}
    for i, hm in enumerate(homes):
        others = sorted((j for j in range(len(homes)) if j != i), key=lambda j: (dist(hm, homes[j]), j))
        out[i] = others[:know]
    return out


def one_day(seed, line, day, lay, chargers, dirs, size, know, day_len, home_ticks, carried_over):
    ab.clean_persistence()
    random.seed(seed)
    friends = acquaintances(lay, know)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.World(size=size)
        for i in range(size):
            world.add_wall(i, 0); world.add_wall(i, size - 1); world.add_wall(0, i); world.add_wall(size - 1, i)
        for g in lay['goals']:
            world.add_object("goal", g[0], g[1])
        for (x, y), color in lay['balls'].items():
            world.add_object("ball", x, y, color=color)
        for x, y in chargers:
            world.add_object("charger", x, y)
        world.manual_npcs = True
        bodies = []
        for i, home in enumerate(lay['homes']):
            name = name_of(i)
            body = h.HIDA(color_preference=dict(PREF), name=name, memory_dir=dirs[i])
            body.home = tuple(home)
            body.l5.ENTRAIN_K = 0.0
            body.l1.position, body.l1.direction = list(home), lay['dirs'][i]
            if body.days == 0:
                for j in friends[i]:
                    body.teach_carry_place(name_of(j), lay['homes'][j])
                nearest = min(lay['goals'], key=lambda g: dist(g, home))
                body.l4.found_objects.setdefault(tuple(nearest), {'name': 'goal', 'color': None, 'rotten': False})
            over = carried_over.get(name)
            if over:
                # 前の日、眠れなかった。その場から、そのときの体で続ける（倒れていたら、倒れたまま）
                body.l1.position, body.l1.direction = list(over['pos']), over['dir']
                body.l1.energy, body.l1.battery = over['energy'], over['battery']
                body.down = over['down']
            world.add_body(body)
            bodies.append(body)
    stat = {b.name: {'delivered': 0, 'start_down': b.down, 'fell_at': None, 'stations': 0, 'charges': 0,
                     'noticed': list(b.noticed_missing), 'looking_for': b.looking_for,
                     'friends': len(b.l4.carry_to), 'meet': dict(b.l4.meet)} for b in bodies}

    def on_step(body, row):
        s = stat[body.name]
        s['delivered'] += row['event'] == 'goal_reached'
        s['charges'] += row['action'] == 'charge' and row.get('charged', False)
        s['stations'] += row['action'] == 'charge_here'
        if row['down'] and s['fell_at'] is None:
            s['fell_at'] = row['t']

    t, called = 0, False
    while True:
        t += 1
        c.tick(world, bodies, t, on_step)
        if not called and t >= day_len:
            called = True
            for body in bodies:
                if not body.down and body.ways_used:
                    with contextlib.redirect_stdout(io.StringIO()):
                        body.remember_ways()
                body.call_home()
        if all(b.asleep or b.down for b in bodies) and not any(b.carrying is not None for b in bodies):
            break
        if called and t >= day_len + home_ticks:
            break
    over = {}
    for b in bodies:
        s = stat[b.name]
        s.update({'slept': b.asleep, 'down_end': b.down and not b.asleep, 'search_steps': b.search_steps,
                  'search_result': b.search_result, 'carried_someone': b.carried_count,
                  'rescued': (s['start_down'] or s['fell_at'] is not None) and b.asleep})
        if not b.asleep:
            over[b.name] = {'pos': tuple(b.l1.position), 'dir': b.l1.direction, 'energy': b.l1.energy,
                            'battery': b.l1.battery, 'down': b.down}
    ab.clean_persistence()
    return stat, over


def run(args, notice, know, quiet=False):
    h.HIDA.NOTICE_MISSING = notice
    root = tempfile.mkdtemp(prefix="town_")
    falls, waits, still_down, days_down = 0, [], 0, 0
    noticed = searched = seen = gave_up = found_down = 0
    delivered, unslept, total, meets, search_steps = [], 0, 0, [], []
    for line in range(args.lines):
        lay = layout(line, args.size, args.bodies, args.goals, args.balls, args.chargers)
        dirs = [os.path.join(root, f"line{line}", name_of(i)) for i in range(args.bodies)]
        over, down_since = {}, {}
        for d in range(args.days):
            chargers = chargers_for(line, d, lay, args.size, args.move_every)
            stat, over = one_day(line * 1000 + d, line, d, lay, chargers, dirs, args.size, know,
                                 args.day_len, args.home_ticks, over)
            for name, s in stat.items():
                total += 1
                delivered.append(s['delivered'])
                unslept += not s['slept']
                days_down += s['start_down']
                if s['fell_at'] is not None and not s['start_down']:
                    falls += 1
                    down_since[name] = d
                if s['rescued'] and name in down_since:
                    waits.append(d - down_since.pop(name))
                if s['noticed']:
                    noticed += 1
                    searched += s['search_steps'] > 0
                    seen += s['search_result'] == 'seen'
                    gave_up += s['search_result'] == 'gave_up'
                    search_steps.append(s['search_steps'])
                    target = s['looking_for']
                    found_down += bool(target and stat[target]['rescued'] and s['carried_someone'] > 0)
                if d == args.days - 1:
                    meets.extend(s['meet'].values())
        still_down += len(down_since)
    shutil.rmtree(root, ignore_errors=True)
    label = f"知り合い {'全員' if know >= args.bodies - 1 else str(know) + ' 体'}、{'気づいて探す' if notice else '気づかない  '}"
    w0 = sum(w == 0 for w in waits); w1 = sum(w == 1 for w in waits); w2 = sum(w >= 2 for w in waits)
    print(f"  {label}: 延べ {total} 体・日 ｜ 倒れた {falls} 回 → その日に運ばれた {w0}、次の日 {w1}、2日以上あと {w2}"
          f"（いちばん長い {max(waits) if waits else 0} 日）、最後まで倒れたまま {still_down}"
          f" ｜ 倒れたまま朝を迎えた {days_down} 体・日 ｜ 眠れなかった {unslept}（{unslept / total:.1%}）"
          f" ｜ 届けた {mean(delivered):.2f}")
    print(f"      見かけなかったと気づいた {noticed} 回 → 探しに動いた {searched}、見かけて終わった {seen}、いなくてやめた {gave_up}、"
          f"倒れているのを見つけて運んだ {found_down} ｜ 探すのに使ったステップ 平均 {mean(search_steps):.0f}"
          f" ｜ 知り合いを見かけた日の割合 平均 {mean(meets):.2f}（{sum(m >= h.HIDA.MEET_USUAL for m in meets)}/{len(meets)} 組が「いつも見かける」）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", type=int, default=5)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--size", type=int, default=31)
    ap.add_argument("--bodies", type=int, default=10)
    ap.add_argument("--goals", type=int, default=3)
    ap.add_argument("--balls", type=int, default=30)
    ap.add_argument("--chargers", type=int, default=5)
    ap.add_argument("--know", type=int, default=3, help="本体ごとの知り合いの数（帰る場所が近い順）")
    ap.add_argument("--move-every", type=int, default=5, help="この日数ごとに、充電できる場所が全部移る（0 なら移らない）")
    ap.add_argument("--day-len", type=int, default=300)
    ap.add_argument("--home-ticks", type=int, default=200)
    ap.add_argument("--no-notice", action="store_true", help="見かけなくても気づかない（v2.16 と同じ本体）だけを回す")
    ap.add_argument("--compare", action="store_true", help="気づかない／気づいて探す、知り合い 0・--know・全員、を並べる")
    args = ap.parse_args()
    print("=" * 110)
    print(f"広い世界 {args.size}×{args.size}、本体 {args.bodies} 体、ゴール {args.goals}、ボール {args.balls}、充電できる場所 {args.chargers}"
          f"（{args.move_every} 日ごとに全部移る）" if args.move_every else "（移らない）")
    print(f"{args.lines} 系統 × {args.days} 日、1日 {args.day_len} ステップ（合図のあと {args.home_ticks} ステップ待つ）")
    if args.compare:
        for know in (0, args.know, 99):
            for notice in (False, True):
                if know == 0 and notice:
                    continue
                run(args, notice, know)
    else:
        run(args, not args.no_notice, args.know)
    h.HIDA.NOTICE_MISSING = True


if __name__ == "__main__":
    main()
