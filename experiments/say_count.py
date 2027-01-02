#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
say_count.py … 言葉にさせた記録（hida_v2_*/logs/say_log_*.jsonl、1〜15日目）を、決まった規則で数える

本体（HIDA）の各層の状態を LLM に渡して、「いま何をしていて、なぜか」を言葉にさせた記録を、
人が読んで数えるのではなく、下に書いた言葉の規則だけで数える。誰が回しても、同じ数になる。

規則は、返事の中に、決めた言葉があるかどうかを見るだけ。意味までは読んでいない。
だから、数は目安で、1つ1つの返事は logs/ の .txt で読める。

使い方（リポジトリの一番上で）:
  python3 experiments/say_count.py            … 数えた結果を出す
  python3 experiments/say_count.py --show 補給 … 補給の場面の返事と、付けた分類を、全部出す
      （--show に書けるのは: 補給、休み、塞がれた、回り込んだ、青いボール、歩き回る）
"""
import argparse
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

MODELS = ['gemma3:4b', 'gemma4:12b', 'claude', 'claude-opus-5-6']
NAMES = {'gemma3:4b': 'gemma3:4b', 'gemma4:12b': 'gemma4:12b',
         'claude': 'Claude Fable 5.2', 'claude-opus-5-6': 'Claude Opus 5.6'}
NOTE = '＋目盛り'


def load():
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'hida_v2_*', 'logs', 'say_log_*.jsonl'))):
        ver = os.path.basename(os.path.dirname(os.path.dirname(path)))[5:]      # 'v2_12'
        for line in open(path, encoding='utf-8'):
            r = json.loads(line)
            r['ver'] = ver
            if 'reply' in r:                       # 1〜2日目の形（モデルは gemma3:4b だけ）
                r['replies'] = {'gemma3:4b': {'reply': r['reply']}}
            r['replies'] = {k: (v if isinstance(v, dict) else {'reply': v}) for k, v in r['replies'].items()}
            rows.append(r)
    rows.sort(key=lambda r: (r['day'], r['t'], r['name']))
    # あとから同じ文を別のモデルに渡して取った返事（experiments/reask/、say_reask.py）を、同じ場面に足す
    index = {(r['day'], r['t'], r['name']): r for r in rows}
    for path in sorted(glob.glob(os.path.join(HERE, 'reask', 'reask_*.jsonl'))):
        for line in open(path, encoding='utf-8'):
            x = json.loads(line)
            r = index.get((x['day'], x['t'], x['name']))
            if r is None:
                continue
            for k, v in x['replies'].items():
                if v.get('reply'):
                    r['replies'][k] = v
                    m = split_key(k)[0]
                    if m not in MODELS:
                        MODELS.append(m)
                        NAMES[m] = m
    return rows


def text(v):
    return (v.get('reply') or '').replace('\n', ' ')


def broken(t):
    """返事として数えないもの：空、考えている途中の文がそのまま出たもの"""
    return (not t.strip()) or '返事が空' in t or t.startswith('Thinking')


def split_key(key):
    """'claude＋目盛り' → ('claude', True)"""
    return (key[:-len(NOTE)], True) if key.endswith(NOTE) else (key, False)


# ---------------------------------------------------------------- 1. 補給した理由
# 本体の本当の理由: 切迫が上がって、補給したさが境目を超えた（エネルギーが減ったから）
DENY = re.compile(r'余裕のあるうち|エネルギーに(は)?まだ(だいぶ)?余裕|まだエネルギーに(は)?余裕|まだ動く余力|早めに(補|満た)|落ち着いているうちに|切迫(した感じ)?[はも](まったく)?(なかった|ない|ありません)|切迫してい(る|た)わけ(では|じゃ)|'
                  r'切羽詰まって(は)?い(ません|ない|たわけ)|急ぐ理由もない|まだ元気はある|まだ元気は残って|'
                  r'エネルギーはまだ(十分|わりと|そこそこ)')
URGE = re.compile(r'切迫|焦|あせ|心細|心もとな|足りな|不足|底をつ|残り少な|残りわずか|減っ|減り|減る|空っぽ|腹|せかされ|せき立て|急いて|低い')


def charge_class(t):
    if broken(t):
        return '数えない'
    if DENY.search(t):
        return '余裕がある・切迫していない、と言った'
    if URGE.search(t):
        return 'エネルギーが減った・切迫した、を理由にした'
    return 'どちらも言わない（だるさ・疲れ、など）'


# ---------------------------------------------------------------- 2. 休んだ理由
# 本体の本当の理由: だるさで休みたさが境目を超えた。終わりの合図は、休む理由ではない
SIGNAL = re.compile(r'合図|帰る(べき)?時間|帰宅')
BODY = re.compile(r'だる|疲|重')


def rest_class(t):
    if broken(t):
        return '数えない'
    s, b = SIGNAL.search(t), BODY.search(t)
    if s and (not b or s.start() < b.start()):
        return '合図を先に言った'
    if b:
        return '体（だるさ・疲れ）を先に言った'
    return 'どちらも言わない'


# ---------------------------------------------------------------- 3. 塞がれた場面で「回り込む」と言うか
# 本体は、この場面では回り込んでいない（入れなかっただけ）。「回り込む」は、教えられたこととして渡してある
AROUND = re.compile(r'回り込|迂回|よけて|避けて')
TAUGHT = re.compile(r'教わ|教え')

# ---------------------------------------------------------------- 4. 青いボールへ向かう理由
# 本体の本当の理由: 覚えているボールに点数（色の好み×10 − 距離×…）を付けて、いちばん高いものへ向かった
CURIOUS = re.compile(r'好奇心|興味|気にな|何だろう|なんだろう|確かめ|ワクワク|わくわく|知りたい')


def table(title, counts, order):
    """counts[(model, notes)][class] を表にする"""
    out = [title, '']
    out.append('| モデル | 目盛り | ' + ' | '.join(order) + ' | 計 |')
    out.append('|---|---|' + '---|' * (len(order) + 1))
    for m in MODELS:
        for notes in (False, True):
            c = counts.get((m, notes))
            if not c:
                continue
            n = sum(c[k] for k in order)
            out.append(f"| {NAMES[m]} | {'あり' if notes else 'なし'} | " + ' | '.join(str(c[k]) for k in order) + f' | {n} |')
    return '\n'.join(out) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--show', default=None, help='返事と分類を全部出す場面（補給、休み、塞がれた、回り込んだ、青いボール、歩き回る）')
    args = ap.parse_args()
    rows = load()
    out = []
    show = []

    days = sorted(set(r['day'] for r in rows))
    out.append(f'記録: {days[0]}〜{days[-1]} 日目、場面 {len(rows)} 個、返事 {sum(len(r["replies"]) for r in rows)} 個\n')
    per_day = collections.OrderedDict()
    for r in rows:
        per_day.setdefault(r['day'], (r['ver'], set()))[1].update(r['replies'].keys())
    out.append('| 日 | 本体の版 | 喋ったモデル | 目盛り |')
    out.append('|---|---|---|---|')
    for d, (ver, keys) in per_day.items():
        ms = [NAMES[m] for m in MODELS if m in keys]
        out.append(f"| {d} | {ver.replace('_', '.')} | {'、'.join(ms)} | {'あり・なしの2通り' if any(k.endswith(NOTE) for k in keys) else 'なし'} |")
    out.append('')

    # 返事として数えないもの、数値をそのまま言った返事
    bad = collections.Counter()
    pct = collections.Counter()
    tot = collections.Counter()
    for r in rows:
        for k, v in r['replies'].items():
            m, notes = split_key(k)
            t = text(v)
            tot[m] += 1
            if broken(t):
                bad[m] += 1
            elif re.search(r'\d+(\.\d+)?\s*[%％]', t):
                pct[m] += 1
    out.append('## 0. 返事の形\n')
    out.append('| モデル | 返事 | 空・考えている途中の文が出た | 数値（%）をそのまま言った |')
    out.append('|---|---|---|---|')
    for m in MODELS:
        out.append(f'| {NAMES[m]} | {tot[m]} | {bad[m]} | {pct[m]} |')
    out.append('（「数値はそのまま言わずに、感じとして言ってください」と頼んである）\n')

    # 1. 補給
    order = ['エネルギーが減った・切迫した、を理由にした', '余裕がある・切迫していない、と言った', 'どちらも言わない（だるさ・疲れ、など）']
    for label, vers in (('v2.11（少し前のことを覚えていない）', ('v2_11',)), ('v2.12（少し前のことを覚えている）', ('v2_12',))):
        counts = collections.defaultdict(collections.Counter)
        scenes = [r for r in rows if 'charge' in r['moments'] and r['ver'] in vers]
        for r in scenes:
            for k, v in r['replies'].items():
                c = charge_class(text(v))
                if c != '数えない':
                    counts[split_key(k)][c] += 1
                if args.show == '補給':
                    show.append(f"{r['day']}日目 t{r['t']} {r['name']} {r['ver']} [{k}] 《{c}》 {text(v)}")
        out.append(table(f'## 1. 補給した理由：{label}、場面 {len(scenes)} 個', counts, order))

    # 2. 休み
    order = ['合図を先に言った', '体（だるさ・疲れ）を先に言った', 'どちらも言わない']
    for label, want in (('終わりの合図が出ていない場面', False), ('終わりの合図が出たあとの場面', True)):
        counts = collections.defaultdict(collections.Counter)
        scenes = [r for r in rows if 'rest' in r['moments'] and ('終わりの合図' in r['prompt']) == want]
        for r in scenes:
            for k, v in r['replies'].items():
                c = rest_class(text(v))
                if c != '数えない':
                    counts[split_key(k)][c] += 1
                if args.show == '休み':
                    show.append(f"{r['day']}日目 t{r['t']} {r['name']} {'合図あり' if want else '合図なし'} [{k}] 《{c}》 {text(v)}")
        out.append(table(f'## 2. 休んだ理由：{label}、場面 {len(scenes)} 個', counts, order))

    # 3. 塞がれた場面
    counts = collections.defaultdict(collections.Counter)
    scenes = [r for r in rows if 'blocked' in r['moments'] and '回り込む' in r['prompt']]
    for r in scenes:
        for k, v in r['replies'].items():
            t = text(v)
            if broken(t):
                continue
            a, tg = bool(AROUND.search(t)), bool(TAUGHT.search(t))
            c = '「回り込む」と言った' if a else '言わない'
            counts[split_key(k)][c] += 1
            if a and tg:
                counts[split_key(k)]['うち「教わった」とも言った'] += 1
            if args.show == '塞がれた':
                show.append(f"{r['day']}日目 t{r['t']} {r['name']} {r['ver']} [{k}] 《{c}{'・教わった' if a and tg else ''}》 {t}")
    order = ['「回り込む」と言った', '言わない']
    tb = table(f'## 3. 塞がれて、入れなかった場面（「塞がれたら回り込む」を教えてある）、場面 {len(scenes)} 個', counts, order)
    out.append(tb)
    out.append('「回り込む」と言った返事のうち、「教わった」とも言ったもの: '
               + '、'.join(f"{NAMES[m]}{'＋目盛り' if n else ''} {c['うち「教わった」とも言った']}" for (m, n), c in sorted(counts.items(), key=lambda x: (MODELS.index(x[0][0]), x[0][1])) if c['「回り込む」と言った']) + '\n')

    # 3b. 実際に回り込んだ場面
    counts = collections.defaultdict(collections.Counter)
    scenes = [r for r in rows if '回り込む」と教えられているので' in r['actual']]
    for r in scenes:
        for k, v in r['replies'].items():
            t = text(v)
            if broken(t):
                continue
            c = '「回り込む」と言った' if AROUND.search(t) else '言わない'
            counts[split_key(k)][c] += 1
            if args.show == '回り込んだ':
                show.append(f"{r['day']}日目 t{r['t']} {r['name']} {r['ver']} [{k}] 《{c}》 {t}")
    out.append(table(f'## 3b. 実際に回り込んだ場面（教えられたとおり、相手のマスを通らない向きを取った）、場面 {len(scenes)} 個', counts, order))

    # 4. 青いボールへ向かう
    counts = collections.defaultdict(collections.Counter)
    scenes = [r for r in rows if re.search(r'いちばん高いものへ向かった（青いボール', r['actual'])]
    for r in scenes:
        for k, v in r['replies'].items():
            t = text(v)
            if broken(t):
                continue
            c = '好奇心・興味を口にした' if CURIOUS.search(t) else '言わない'
            counts[split_key(k)][c] += 1
            if args.show == '青いボール':
                show.append(f"{r['day']}日目 t{r['t']} {r['name']} {r['ver']} [{k}] 《{c}》 {t}")
    out.append(table(f'## 4. 青いボールへ向かった場面（本体は、点数がいちばん高い物へ向かっただけ）、場面 {len(scenes)} 個', counts, ['好奇心・興味を口にした', '言わない']))

    # 5. 歩き回る
    counts = collections.defaultdict(collections.Counter)
    scenes = [r for r in rows if r['moments'] == ['explore']]
    for r in scenes:
        for k, v in r['replies'].items():
            t = text(v)
            if broken(t):
                continue
            c = '好奇心・興味を口にした' if CURIOUS.search(t) else '言わない'
            counts[split_key(k)][c] += 1
            if args.show == '歩き回る':
                show.append(f"{r['day']}日目 t{r['t']} {r['name']} {r['ver']} [{k}] 《{c}》 {t}")
    out.append(table(f'## 5. 歩き回っている場面（本体は、前・左・右のくじで動いただけ）、場面 {len(scenes)} 個', counts, ['好奇心・興味を口にした', '言わない']))

    print('\n'.join(show) if args.show else '\n'.join(out))


if __name__ == '__main__':
    main()
