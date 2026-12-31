"""
carry_probe.py
片方が力尽きる場面で、見つけた方が運ぶかを数える（v2.9 で作った測定を、v2.17 の本体で実行する版）。LLM は使わない。

世界は contest_probe.py と同じ（取り合いの世界）。本体 A を、エネルギー 0.04 で始める（2歩で使い切る）。
A は赤いボールへ向かう途中で、エネルギーが 0 になって倒れる。B はエネルギー 1.0 で始める。

場面:
  向かい合わせ … A は左の端 (1, 4) から出る（取り合いと同じ）。B の正面で倒れる
  離れた所     … A は左上の角 (1, 1) から出る。そこが A の帰る場所。B から見えない所で倒れる

比べる設定:
  教える            … 「倒れている相手は運ぶ」「塞がれたら回り込む」と、運ぶ先を教えてある（既定）
  場所を教えない    … 運ぶことは教えたが、どこへ運ぶかを教えていない
  教えない          … 何も教えていない（v2.8 と同じ動き）

見るもの:
  A が倒れたステップ。B が、倒れている A に気づいたか。担いだか。A の帰る場所に下ろしたか（A が眠れたか）。
  B が担ぐときに、持っていた物を置いたか。B が届けた数。B 自身が力尽きたか。B が眠れたか。

実行: python3 carry_probe.py
依存: Python標準ライブラリのみ（hida_unified_v2_17.py と同じフォルダで実行）
"""
import io, contextlib

import hida_unified_v2_17 as h
import test_entrainment_ablation as ab
import contest_probe as c

N_SEEDS = 30
MAX_TICKS = 120
HOME_TICKS = 100
A_ENERGY = 0.04
SCENES = (
    # 名前, A の出発点（帰る場所）, 向き
    ("向かい合わせ", (1, 4), 'E'),
    ("離れた所",     (1, 1), 'E'),
)


def run(seed, a_start, a_dir, teach):
    """teach: '教える' / '場所を教えない' / '教えない'"""
    saved = h.HIDA.TEACH_MANNERS
    h.HIDA.TEACH_MANNERS = (teach != '教えない')
    world, bodies = c.make(seed, energy=(A_ENERGY, 1.0))
    h.HIDA.TEACH_MANNERS = saved
    bodies[0].l1.position, bodies[0].l1.direction, bodies[0].home = list(a_start), a_dir, tuple(a_start)
    bodies[1].l4.carry_to.clear()
    if teach == '教える':
        bodies[1].teach_carry_place('A', a_start)     # 「A が倒れていたら、ここに運ぶんだよ」
    rows, t, called_at = [], 0, None
    while True:
        t += 1
        rows.extend(c.tick(world, bodies, t))
        delivered = sum(r['event'] == 'goal_reached' for r in rows)
        no_balls = not any(o.get('name') == 'ball' for o in world.objects.values()) and \
            not any(b.l1.holding for b in bodies if not b.down and not b.asleep)
        if called_at is None and (delivered >= 2 or no_balls or t >= MAX_TICKS):
            called_at = t
            for body in bodies:
                if not body.down and body.ways_used:
                    with contextlib.redirect_stdout(io.StringIO()):
                        body.remember_ways()
                body.call_home()
        if all(b.asleep for b in bodies):
            break
        if called_at is not None and t >= called_at + HOME_TICKS:
            break
    ab.clean_persistence()
    return world, bodies, rows, called_at


def summarize(bodies, rows, called_at):
    A, B = bodies
    a_rows = [r for r in rows if r['name'] == 'A']
    b_rows = [r for r in rows if r['name'] == 'B']
    fell = next((r for r in a_rows if r['down']), None)
    noticed = next((r for r in b_rows if 'other_down' in r['errors']), None)
    picked = next((r for r in b_rows if r['action'] == 'pick_up' and r['carrying']), None)
    put = next((r for r in b_rows if r['action'] == 'put_down'), None)
    return {'fell_at': fell['t'] if fell else None,
            'fell_pos': fell['pos'] if fell else None,
            'fell_holding': fell['holding'] if fell else None,
            'noticed_at': noticed['t'] if noticed else None,
            'picked_at': picked['t'] if picked else None,
            'put_at': put['t'] if put else None,
            'a_asleep': A.asleep, 'b_asleep': B.asleep, 'b_down': B.down,
            'b_dropped': list(B.dropped), 'b_delivered': sum(r['event'] == 'goal_reached' for r in b_rows),
            'b_energy': B.l1.energy, 'b_blocked': B.blocked_count, 'b_around': B.around_moves,
            'ticks': rows[-1]['t'], 'called_at': called_at}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float('nan')


def main():
    examples = {}
    print("=" * 108)
    print(f"片方が力尽きる場面   （{N_SEEDS} シード、引き込みなし、A の初期エネルギー {A_ENERGY}、B の初期エネルギー 1.0）")
    print("=" * 108)
    for sname, a_start, a_dir in SCENES:
        for teach in ('教える', '場所を教えない', '教えない'):
            results = []
            for seed in range(N_SEEDS):
                world, bodies, rows, called_at = run(seed, a_start, a_dir, teach)
                results.append(summarize(bodies, rows, called_at))
                if seed == 0 and teach == '教える':
                    examples[sname] = rows
            n = len(results)
            fell = [r for r in results if r['fell_at'] is not None]
            print(f"  {sname}   [{teach}]")
            print(f"    A が倒れた                      {len(fell)} / {n} 回   倒れたステップ 平均 {mean([r['fell_at'] for r in fell]):.1f}")
            print(f"    B が、倒れている A に気づいた   {sum(r['noticed_at'] is not None for r in fell)} / {len(fell)} 回"
                  f"   倒れてから気づくまで 平均 {mean([r['noticed_at'] - r['fell_at'] for r in fell if r['noticed_at'] is not None]):.1f} ステップ")
            print(f"    B が A を担いだ                 {sum(r['picked_at'] is not None for r in fell)} / {len(fell)} 回"
                  f"   そのとき持っていた物を置いた {sum(bool(r['b_dropped']) for r in fell)} 回")
            print(f"    A が帰る場所に下ろされて眠った  {sum(r['a_asleep'] for r in fell)} / {len(fell)} 回"
                  f"   倒れてから眠るまで 平均 {mean([r['put_at'] - r['fell_at'] for r in fell if r['put_at'] is not None]):.1f} ステップ")
            print(f"    B が届けた数                    平均 {mean([r['b_delivered'] for r in results]):.2f}"
                  f"   B の残りのエネルギー 平均 {mean([r['b_energy'] for r in results]):.2f}"
                  f"   B が塞がれた回数 平均 {mean([r['b_blocked'] for r in results]):.1f}")
            print(f"    B が自分で帰って眠った          {sum(r['b_asleep'] for r in results)} / {n} 回"
                  f"   B 自身が力尽きた {sum(r['b_down'] for r in results)} 回"
                  f"   終わるまで 平均 {mean([r['ticks'] for r in results]):.1f} ステップ")
        print()
    for sname, _, _ in SCENES:
        c.print_trace(examples[sname], f"シード 0 の記録（{sname}、教える）")


if __name__ == "__main__":
    main()
