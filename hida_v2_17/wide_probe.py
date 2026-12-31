"""
wide_probe.py
広い世界（15×15、中は 13×13）で、本体2体を、長い1日で何日も続けて動かす（v2.13）。LLM は使わない。

  世界: ゴール1つ、ボール6つ（赤2・青2・緑2）、充電できる場所2つ。毎朝、ボールは元の場所に置き直される。
  本体: A は (1, 7)、B は (13, 7) が帰る場所。記憶は、本体ごとの置き場に、眠るときに書く（次の日に続く）。
  教えること: 回り込む・運ぶ・補給する・充電できる場所の使い方（v2.13 までに教えたこと）、相手を運ぶ先、ゴールの場所。
              ボールの場所、充電できる場所の場所、地図は教えない（歩き回って見つける）。
  1日: DAY_LEN ステップ目に終わりの合図。そのあと HOME_TICKS ステップ待つ。2体とも眠るか、時間が来たら終わり。

数えるもの（1日ごと、本体ごと）:
  届けた数、持っているバッテリーから補給した回数、充電できる場所で満たした回数、休んだ回数、だるさの最大、
  倒れたか（何ステップ目か）、相手に運ばれたか、眠れたか、朝の時点で覚えていた充電できる場所の数

実行:
  python3 wide_probe.py                 … 10 系統 × 20 日、1日 300 ステップ
  python3 wide_probe.py --lines 5 --days 30 --day-len 200
  python3 wide_probe.py --trace 0       … 系統 0 の1日ごとの記録を、本体ごとに1行ずつ出す
  python3 wide_probe.py --bodies 3      … 本体を3体にする（3体目 C の帰る場所は (7, 13)。世界の物は同じ）
  python3 wide_probe.py --move-every 5  … 5日ごとに、充電できる場所の片方が、別の場所へ移る
依存: Python標準ライブラリのみ（hida_unified_v2_17.py と同じフォルダで実行）
"""
import io, os, sys, shutil, random, argparse, contextlib, statistics, tempfile

import hida_unified_v2_17 as h
import test_entrainment_ablation as ab
import contest_probe as c

PREF = {'red': 1.0, 'blue': 0.3, 'green': 0.3}
# 3体目・4体目の帰る場所（--bodies 3、--bodies 4 のとき）。世界の物の置き方は、2体のときと同じ。
# C の帰る場所 (7, 13) は、緑のボール (7, 12) の隣になる（A・B は、いちばん近いボールまで 7 歩）
EXTRA_STARTS = (('C', [7, 13], 'N'), ('D', [7, 1], 'S'))
STARTS = list(h.WIDE_STARTS)
BASE_CHARGERS = tuple(h.WIDE_CHARGERS)


MOVE_BOTH = False      # True: 移る日に、2つとも移る（--move-both）


def chargers_for(line, day, move_every):
    """その系統・その日の、充電できる場所（--move-every のとき）。

    move_every 日ごとに、2つのうち片方（交互）が、別の空いたマスへ移る。移る先は、系統と回数で決まるくじ。
    本体には、何も知らせない。
    """
    places = list(BASE_CHARGERS)
    if not move_every:
        return tuple(places)
    taken = set(h.WIDE_BALLS) | {h.WIDE_GOAL} | {tuple(pos) for _, pos, _ in list(h.WIDE_STARTS) + list(EXTRA_STARTS)}
    for n in range(1, day // move_every + 1):
        rng = random.Random(line * 7919 + n)
        while True:
            cell = (rng.randint(1, 13), rng.randint(1, 13))
            if cell not in taken and cell not in places:
                break
        places[(n - 1) % len(places)] = cell
        if MOVE_BOTH:
            while True:
                cell2 = (rng.randint(1, 13), rng.randint(1, 13))
                if cell2 not in taken and cell2 not in places:
                    break
            places[n % len(places)] = cell2
    return tuple(places)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else float('nan')


def one_day(seed, dirs, day_len, home_ticks, teach_goal=True):
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_wide_world()
        bodies = []
        for i, (name, pos, direction) in enumerate(STARTS):
            body = h.HIDA(color_preference=dict(PREF), name=name, memory_dir=dirs[i])
            body.l1.position, body.l1.direction = list(pos), direction
            body.l5.ENTRAIN_K = 0.0
            body.home = tuple(pos)
            if body.days == 0:
                for other_name, other_pos, _ in STARTS:
                    if other_name != name:
                        body.teach_carry_place(other_name, other_pos)
                if teach_goal:
                    body.l4.found_objects.setdefault(h.WIDE_GOAL, {'name': 'goal', 'color': None, 'rotten': False})
            world.add_body(body)
            bodies.append(body)
    real = set(h.WIDE_CHARGERS)
    stat = {b.name: {'delivered': 0, 'charges': 0, 'stations': 0, 'rests': 0, 'max_dull': 0.0, 'fell_at': None,
                     'stale': sum(o.get('name') == 'charger' and tuple(p) not in real for p, o in b.l4.found_objects.items()),
                     'right': sum(o.get('name') == 'charger' and tuple(p) in real for p, o in b.l4.found_objects.items()),
                     'missed_at': None, 'refound_at': None, 'headed': 0,
                     'known_chargers': sum(o.get('name') == 'charger' for o in b.l4.found_objects.values()),
                     'known_balls': sum(o.get('name') == 'ball' for o in b.l4.found_objects.values()),
                     'found_charger_at': None, 'blocked': 0, 'moved': 0, 'battery_start': b.l1.battery}
            for b in bodies}

    def on_step(body, row):
        s = stat[body.name]
        s['max_dull'] = max(s['max_dull'], body.l2.qualia['dullness'])
        s['delivered'] += row['event'] == 'goal_reached'
        s['rests'] += row['action'] == 'rest'
        s['charges'] += row['action'] == 'charge' and row.get('charged', False)
        s['stations'] += row['action'] == 'charge_here'
        s['blocked'] += row['blocked']
        s['headed'] += row['action'] == 'go_to_charger'
        if s['missed_at'] is None and any(e['type'] == 'object_gone' and e['gone'].get('name') == 'charger'
                                          for e in body.last_errors):
            s['missed_at'] = row['t']          # 覚えていた場所に、充電できる場所が無いと気づいた
        if s['missed_at'] is not None and s['refound_at'] is None and row['t'] > s['missed_at'] and \
                any(e['type'] == 'new_object' and e['object'].get('name') == 'charger' for e in body.last_errors):
            s['refound_at'] = row['t']         # そのあと、新しい場所を見つけた
        s['moved'] += row['pos'] != row['before']['pos']
        if row['down'] and s['fell_at'] is None:
            s['fell_at'] = row['t']
        if s['found_charger_at'] is None and s['known_chargers'] == 0 and \
                any(o.get('name') == 'charger' for o in body.l4.found_objects.values()):
            s['found_charger_at'] = row['t']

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
        if all(b.asleep for b in bodies) or all(b.asleep or b.down for b in bodies) and \
                not any(b.carrying is not None for b in bodies) and all(b.down for b in bodies if not b.asleep):
            break
        if called and t >= day_len + home_ticks:
            break
    for b in bodies:
        s = stat[b.name]
        s['slept'] = b.asleep
        s['down_end'] = b.down and not b.asleep
        s['energy_end'] = b.l1.energy
        s['battery_end'] = b.l1.battery
        s['steps'] = t
    for b in bodies:
        stat[b.name]['was_carried'] = any(o.carried_count > 0 for o in bodies if o is not b) and \
            stat[b.name]['fell_at'] is not None and b.asleep
    left = sum(o.get('name') == 'ball' for o in world.objects.values())
    ab.clean_persistence()
    return stat, left, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", type=int, default=10, help="系統の数（最初の日から別々に育てる組）")
    ap.add_argument("--days", type=int, default=20)
    ap.add_argument("--day-len", type=int, default=300)
    ap.add_argument("--home-ticks", type=int, default=150)
    ap.add_argument("--trace", type=int, default=None, help="この番号の系統の、1日ごとの記録を出す")
    ap.add_argument("--no-chargers", action="store_true", help="充電できる場所を置かない（比べるため）")
    ap.add_argument("--bodies", type=int, default=2, choices=(2, 3, 4), help="本体の数")
    ap.add_argument("--move-every", type=int, default=0,
                    help="この日数ごとに、充電できる場所の片方（交互）が、別の場所へ移る（0 なら移らない）")
    ap.add_argument("--mood-dull", action="store_true", help="気分に、だるさを入れる（v2.14 で試した切り替え）")
    ap.add_argument("--move-both", action="store_true", help="--move-every の移る日に、充電できる場所が2つとも移る")
    ap.add_argument("--all-feels", action="store_true", help="やり方の評価を、恐怖 + 切迫 + だるさ で見る（v2.15 と同じ）")
    ap.add_argument("--by-mood", action="store_true", help="やり方を、出来事が終わったときの気分で評価する（v2.14 までと同じ）")
    args = ap.parse_args()
    global MOVE_BOTH
    MOVE_BOTH = bool(args.move_both)
    h.HIDA.FEEL_BY_SITUATION = not args.all_feels
    h.HIDA.MOOD_DULL = bool(args.mood_dull)
    h.HIDA.JUDGE_BY_CHANGE = not args.by_mood
    if args.no_chargers:
        h.WIDE_CHARGERS = ()
    STARTS.extend(EXTRA_STARTS[:args.bodies - 2])
    root = tempfile.mkdtemp(prefix="wide_")
    days = [[] for _ in range(args.days)]
    for line in range(args.lines):
        dirs = [os.path.join(root, f"line{line}", name) for name, _, _ in STARTS]
        for d in range(args.days):
            if not args.no_chargers:
                h.WIDE_CHARGERS = chargers_for(line, d, args.move_every)
            stat, left, t = one_day(line * 1000 + d, dirs, args.day_len, args.home_ticks)
            days[d].append((stat, left, t))
            if args.trace == line:
                for name, s in stat.items():
                    end = "眠った" if s['slept'] and not s['was_carried'] else ("運ばれて眠った" if s['slept'] else
                          ("倒れたまま" if s['down_end'] else "帰れなかった"))
                    print(f"  {d + 1:2d} 日目 {name}: 届けた {s['delivered']}、歩いた {s['moved']:3d} マス、"
                          f"弁当 {s['charges']}（朝 {s['battery_start']}）、充電場所 {s['stations']}"
                          f"（朝に覚えていた {s['right']} 正しい・{s['stale']} 古い"
                          + (f"、{s['missed_at']} ステップ目に無いと気づいた" if s['missed_at'] else "")
                          + (f"、{s['refound_at']} ステップ目に新しい場所を見つけた" if s['refound_at'] else "")
                          + (f"、{s['found_charger_at']} ステップ目に見つけた" if s['found_charger_at'] else "") + "）、"
                          f"休んだ {s['rests']:2d}、だるさ最大 {s['max_dull']:.2f}、"
                          + (f"{s['fell_at']} ステップ目に倒れた、" if s['fell_at'] else "") + end)
    shutil.rmtree(root, ignore_errors=True)
    print("=" * 110)
    print(f"広い世界  {args.lines} 系統 × {args.days} 日、1日 {args.day_len} ステップ（合図のあと {args.home_ticks} ステップ待つ）"
          + ("、充電できる場所なし" if args.no_chargers else "")
          + ("、やり方は気分で評価（v2.14 までと同じ）" if args.by_mood else
             ("、休みたさのやり方は 恐怖+切迫+だるさ の変わり方で評価（v2.15）" if args.all_feels
              else "、休みたさのやり方は だるさ の変わり方で評価（v2.16）"))
          + (f"、充電できる場所が {args.move_every} 日ごとに{'2つとも' if args.move_both else '片方'}移る" if args.move_every else ""))
    each_all = [s for runs in days for stat, _, _ in runs for s in stat.values()]
    print(f"  延べ {len(each_all)} 体・日: だるさの最大が 0.9 以上 {sum(s['max_dull'] >= 0.9 for s in each_all)}、"
          f"1回も休まなかった {sum(s['rests'] == 0 for s in each_all)}、倒れた {sum(s['fell_at'] is not None for s in each_all)}、"
          f"運ばれた {sum(s['was_carried'] for s in each_all)}、眠れなかった {sum(not s['slept'] for s in each_all)}")
    print(f"  数字は、本体1体・1日あたりの平均（眠れた・倒れた・運ばれた は、体の数）。体は 系統 × {args.bodies}")
    print("  日  届けた 残ったボール 歩いた  弁当  充電場所  休んだ  だるさ最大  朝に充電場所を知っていた  倒れた  運ばれた  眠れた(自分で)  眠れなかった")
    for d, runs in enumerate(days):
        each = [s for stat, _, _ in runs for s in stat.values()]
        n = len(each)
        by_name = "  ".join(f"{name} {mean([stat[name]['delivered'] for stat, _, _ in runs]):.2f}" for name, _, _ in STARTS)
        blocked = mean([s['blocked'] for s in each])
        tail = f"  ｜ 届けた（本体ごと） {by_name}  ｜ 塞がれた {blocked:.1f}"
        print(f"  {d + 1:2d}  {mean([s['delivered'] for s in each]):5.2f}  {mean([l for _, l, _ in runs]):8.2f}  "
              f"{mean([s['moved'] for s in each]):6.1f}  {mean([s['charges'] for s in each]):4.2f}  "
              f"{mean([s['stations'] for s in each]):6.2f}  {mean([s['rests'] for s in each]):6.1f}  "
              f"{mean([s['max_dull'] for s in each]):8.2f}  {sum(s['known_chargers'] > 0 for s in each):10d}/{n}"
              f"  {sum(s['fell_at'] is not None for s in each):8d}  {sum(s['was_carried'] for s in each):6d}"
              f"  {sum(s['slept'] and not s['was_carried'] for s in each):10d}  {sum(not s['slept'] for s in each):10d}" + tail)
    if args.move_every:
        by_phase(days, args.move_every)


def by_phase(days, move_every):
    """移った日から数えて何日目か、で分けて数える"""
    print("-" * 110)
    print(f"充電できる場所が {move_every} 日ごとに移る。移った日を 0 として、何日目かで分けた数（最初の {move_every} 日＝まだ移っていない日は別）")
    print("  何日目   体・日  朝に古い場所を覚えていた  無いと気づいた  同じ日に新しい場所を見つけた  倒れた  運ばれた  眠れなかった  届けた  充電場所  弁当")
    groups = {}
    for d, runs in enumerate(days):
        phase = '移る前' if d < move_every else str(d % move_every)
        groups.setdefault(phase, []).extend(s for stat, _, _ in runs for s in stat.values())
    for phase, each in groups.items():
        n = len(each)
        print(f"  {phase:>5s}  {n:6d}  {sum(s['stale'] > 0 for s in each):14d}  {sum(s['missed_at'] is not None for s in each):12d}"
              f"  {sum(s['refound_at'] is not None for s in each):18d}  {sum(s['fell_at'] is not None for s in each):12d}"
              f"  {sum(s['was_carried'] for s in each):6d}  {sum(not s['slept'] for s in each):8d}"
              f"  {mean([s['delivered'] for s in each]):8.2f}  {mean([s['stations'] for s in each]):6.2f}  {mean([s['charges'] for s in each]):5.2f}")
    missed = [s for runs in days for stat, _, _ in runs for s in stat.values() if s['missed_at'] is not None]
    took = [s['refound_at'] - s['missed_at'] for s in missed if s['refound_at'] is not None]
    print(f"  無いと気づいた {len(missed)} 回のうち、同じ日に新しい場所を見つけた {len(took)} 回"
          + (f"（気づいてから見つけるまで 平均 {mean(took):.0f} ステップ、いちばん長い {max(took)}）" if took else "")
          + f"、その日に倒れた {sum(s['fell_at'] is not None for s in missed)} 回")


if __name__ == "__main__":
    main()
