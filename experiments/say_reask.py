#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
say_reask.py … 記録に残っている「渡した文」を、そのまま別のモデル（OpenAI）に渡して、返事を取る

1〜15 日目に、本体（HIDA）の状態を LLM に渡して喋らせた記録（hida_v2_*/logs/say_log_*.jsonl）には、
そのとき渡した文が、そのまま残っている。このスクリプトは、本体を動かし直さずに、同じ文を OpenAI のモデルに渡す。
gemma や Claude と、まったく同じ場面・同じ文で比べられる。

- 返事は、本体には戻さない（本体は動かしていない）。
- API キーは、環境変数 OPENAI_API_KEY からだけ読む。表示も記録もしない。
- 結果は experiments/reask/ に書く。experiments/say_count.py が、一緒に数える。
- 途中で止めても、もう聞いた場面は飛ばして、続きから聞く。

使い方（リポジトリの一番上で）:
  python experiments/say_reask.py --dry-run        … 聞く数と、かかるお金の見当だけ出す（OpenAI には聞かない）
  python experiments/say_reask.py --limit 1        … 1 場面だけ聞いて、通るかを確かめる
  python experiments/say_reask.py                  … 数えている場面（補給・休み・塞がれた・回り込んだ・青いボール・歩き回る）を聞く
  python experiments/say_reask.py --all            … 159 場面ぜんぶを聞く
  python experiments/say_reask.py --model gpt-6.2-sol   … モデルを変える（既定は gpt-6.3-astra）
"""
import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(HERE, 'reask')
NOTE = '＋目盛り'
URL = 'https://api.openai.com/v1/responses'

# 100万トークンあたりのドル（入力, 出力）。2027年1月2日に OpenAI のモデルの一覧で見た値。見当を出すためだけに使う
PRICE = {'gpt-6.3-astra': (8.0, 40.0), 'gpt-6.2-sol': (2.0, 10.0), 'gpt-6.1-terra': (1.0, 5.0), 'gpt-6-luna': (0.1, 0.5)}


def load_scenes():
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'hida_v2_*', 'logs', 'say_log_*.jsonl'))):
        ver = os.path.basename(os.path.dirname(os.path.dirname(path)))[5:]
        for line in open(path, encoding='utf-8'):
            r = json.loads(line)
            r['ver'] = ver
            rows.append(r)
    rows.sort(key=lambda r: (r['day'], r['t'], r['name']))
    return rows


def counted(r):
    """say_count.py が数えている場面か"""
    m = r['moments']
    return ('charge' in m or 'rest' in m
            or ('blocked' in m and '回り込む' in r['prompt'])
            or '回り込む」と教えられているので' in r['actual']
            or re.search(r'いちばん高いものへ向かった（青いボール', r['actual'])
            or m == ['explore'])


def ask(model, prompt, key, effort):
    """OpenAI の Responses API に1回聞く。返すのは (返事の文, meta)。キーは、どこにも出さない"""
    body = {'model': model, 'input': prompt, 'reasoning': {'effort': effort}, 'max_output_tokens': 3000}
    data = json.dumps(body).encode('utf-8')
    last = ''
    for attempt in range(4):
        req = urllib.request.Request(URL, data=data, headers={
            'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=180) as res:
                j = json.loads(res.read().decode('utf-8'))
            return parse(j), {'seconds': round(time.time() - t0, 1), 'status': j.get('status'),
                              'incomplete': j.get('incomplete_details'), 'usage': j.get('usage')}
        except urllib.error.HTTPError as e:
            detail = e.read().decode('utf-8', 'replace')[:300].replace(key, '（キー）')
            last = f'HTTP {e.code}: {detail}'
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:                              # 通信の失敗など
            last = f'{type(e).__name__}: {str(e)[:200]}'.replace(key, '（キー）')
            time.sleep(5 * (attempt + 1))
    return '', {'error': last}


def parse(j):
    """返ってきた JSON から、返事の文だけを取り出す（output の中の message の、output_text を全部つなぐ）"""
    parts = []
    for item in j.get('output') or []:
        if item.get('type') != 'message':
            continue
        for c in item.get('content') or []:
            if c.get('type') == 'output_text':
                parts.append(c.get('text') or '')
    return ''.join(parts).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='gpt-6.3-astra')
    ap.add_argument('--effort', default='low', help='考える量（low など）。既定は low')
    ap.add_argument('--all', action='store_true', help='159 場面ぜんぶを聞く（既定は、数えている場面だけ）')
    ap.add_argument('--limit', type=int, default=0, help='聞く場面の数の上限（試しに 1 など）')
    ap.add_argument('--dry-run', action='store_true', help='聞かずに、数とお金の見当だけ出す')
    args = ap.parse_args()

    scenes = [r for r in load_scenes() if args.all or counted(r)]
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, f"reask_{args.model.replace(':', '_')}.jsonl")
    txt_path = out_path[:-6] + '.txt'
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding='utf-8'):
            r = json.loads(line)
            if all(not v.get('meta', {}).get('error') for v in r['replies'].values()):
                done.add((r['day'], r['t'], r['name']))
    todo = [r for r in scenes if (r['day'], r['t'], r['name']) not in done]
    if args.limit:
        todo = todo[:args.limit]

    calls = sum(2 if r.get('prompt_notes') else 1 for r in todo)
    chars = sum(len(r['prompt']) + len(r.get('prompt_notes') or '') for r in todo)
    pin, pout = PRICE.get(args.model, (0, 0))
    # 日本語は、だいたい 1 文字 1 トークンとして、多めに見る。出力は、考える分も入れて 1 回 600 トークンと見る
    est = chars / 1e6 * pin + calls * 600 / 1e6 * pout
    print(f'モデル: {args.model}　場面: {len(todo)} 個（済み {len(done)} 個は飛ばす）　聞く回数: {calls} 回')
    print(f'お金の見当: 多めに見て {est:.2f} ドルくらい（入力 約 {chars} 文字）')
    if args.dry_run or not todo:
        return

    key = os.environ.get('OPENAI_API_KEY', '').strip()
    if not key:
        sys.exit('環境変数 OPENAI_API_KEY がありません。Windows の環境変数に入れて、この窓を開き直してください。')

    used_in = used_out = 0
    with open(out_path, 'a', encoding='utf-8') as fj, open(txt_path, 'a', encoding='utf-8') as ft:
        for i, r in enumerate(todo, 1):
            replies = {}
            for label, prompt in ((args.model, r['prompt']), (args.model + NOTE, r.get('prompt_notes'))):
                if not prompt:
                    continue
                text, meta = ask(args.model, prompt, key, args.effort)
                replies[label] = {'reply': text, 'meta': meta}
                u = meta.get('usage') or {}
                used_in += u.get('input_tokens', 0) or 0
                used_out += u.get('output_tokens', 0) or 0
                if meta.get('error'):
                    print(f"  失敗: {r['day']}日目 t{r['t']} {r['name']} [{label}] {meta['error']}")
            row = {'day': r['day'], 't': r['t'], 'name': r['name'], 'ver': r['ver'], 'moments': r['moments'],
                   'actual': r['actual'], 'model': args.model, 'effort': args.effort, 'replies': replies}
            fj.write(json.dumps(row, ensure_ascii=False) + '\n')
            fj.flush()
            ft.write(f"\n## {r['day']}日目 t{r['t']} {r['name']}（{r['ver']}）{r['moments']}\n実際: {r['actual']}\n")
            for label, v in replies.items():
                ft.write(f"[{label}] {v['reply'] or '（返事が空だった）'}\n")
            ft.flush()
            print(f"{i}/{len(todo)} {r['day']}日目 t{r['t']} {r['name']} {r['moments']} … {'、'.join(k for k in replies)}")
            if any(v['meta'].get('error', '').startswith('HTTP 4') for v in replies.values()):
                sys.exit('OpenAI から断られました（上の「失敗」の行を見てください）。ここで止めます。')
    cost = used_in / 1e6 * pin + used_out / 1e6 * pout
    print(f'終わり。使ったトークン: 入力 {used_in}、出力 {used_out}（{cost:.2f} ドルくらい）')
    print(f'記録: {os.path.relpath(out_path, ROOT)}、{os.path.relpath(txt_path, ROOT)}')


if __name__ == '__main__':
    main()
