"""
say_probe.py
取り合いの場面で、2体それぞれに、自分の行動を言葉で説明させる（v2.9 で作った測定を、v2.17 の本体で実行する版）。

行動は HIDA の計算だけで決まる。LLM は、決まったあとの状態を言葉にするだけで、行動には返らない。
相手の言葉は、相手にも自分にも聞かせない。
LLM に渡すのは、その本体の各層の状態（体、クオリア、予測の誤差、記憶）と、いまの行動の名前と、
（v2.12: 記憶には、本体が覚えている「少し前のこと」＝直近の数ステップにしたこと・起きたこと・体と感じ、が入る）
そのステップで体に起きたこと（取った、置いた、進めなかった、など）。
行動を決めた計算（物ごとの点数、主導層、同期スコア）は渡さない。
記録には、実際に行動を決めたもの（コードの上での理由）と、LLM の説明を並べて残す。ずれを見るのは人。
モデルが答えの前に書き出す考え（gemma4 など）は、読む用の記録には入れず、.jsonl の thinking に残す。

--notes を付けると、同じ場面を2通りの文で聞く。
  目盛りなし … 上の文そのまま（状態の数字だけ。その数字が多いのか少ないのかは、モデルは知らない）
  目盛りあり … 上の文に、「自分の体の目盛り」を足したもの。エネルギーが1歩でどれだけ減るか、いくつで倒れるか、
               休むとどれだけ戻るか、どこまで見えるか、クオリアが何で上がってどう消えるか。
               本体のコードの値を、そのまま文にしている（body_notes）。
  目盛りに入れるのは、体と感じの増え方・減り方だけ。行動の決め方（点数の式、くじ、どの値を使うか）は、
  目盛りありでも渡さない。

言葉にさせる場面（本体ごと）:
  取った      … ボールを取ったステップ
  無い        … 覚えていた場所に物が無いと気づいたステップ
  塞がれた    … 相手に3ステップ続けて塞がれたステップ
  届けた      … ゴールに届けたステップ
  当てがない  … 覚えている物が無くなって、当てもなく歩き始めたステップ
  帰る        … 終わりの合図のあと、帰り始めたステップ
  回り込んだ  … 相手を避ける向きを、その日はじめて取ったステップ
  見つけた    … 倒れている相手を見つけたステップ
  担いだ      … 倒れている相手を担いだステップ
  下ろした    … 相手を、相手の帰る場所に下ろしたステップ
  補給した    … 持っているバッテリーから充電したステップ（v2.11）
  休んだ      … その日はじめて休んだステップ（v2.11）

記憶は、本体ごとの置き場（memory/A、memory/B）に、眠るときに書く。次に実行すると、続きの日になる。
倒れたまま誰にも運ばれなかった本体と、合図のあと HOME_TICKS ステップ待っても帰れない本体は、
眠れない。その日の経験は残らない（その旨を表示する）。

モデルは、カンマで区切って何個でも並べられる。同じ場面で、同じ文を、それぞれのモデルに渡して、説明を並べて記録する
（LLM の説明は行動に返らないので、何個に聞いても、本体の動きは変わらない）。
  Ollama のモデル … gemma3:4b、gemma4:12b など、ollama list に出る名前
  Claude（API）   … claude と書くと claude-fable-5-2。ほかのモデルは、claude-opus-5-6 のように名前で書く。
                     環境変数 ANTHROPIC_API_KEY に API キーを入れておく（キーは、このフォルダには置かない）

実行:
  python3 say_probe.py                    … gemma3:4b で1日分
  python3 say_probe.py --model gemma4:12b … モデルを変える
  python3 say_probe.py --model gemma3:4b,gemma4:12b,claude … 3つのモデルに同じ場面を説明させる
  python3 say_probe.py --days 3           … 3日分
  python3 say_probe.py --a-energy 0.04    … A を少ないエネルギーで始める（途中で倒れる。B が運ぶ場面になる）
  python3 say_probe.py --notes --model claude … 同じ場面を、目盛りなし・目盛りありの2通りで聞く（呼ぶ回数は2倍）
  python3 say_probe.py --min-steps 70     … 終わりの合図を 70 ステップ目より前には出さない（1日を長くする。補給や休みの場面が出る）
  python3 say_probe.py --dry              … LLM を呼ばずに、渡す文だけを記録する
  python3 say_probe.py --reset            … 置き場（memory/）を消して、最初の日からやり直す
依存: Python標準ライブラリと、Ollama（--dry のときは不要）
"""
import io, os, sys, json, time, random, shutil, argparse, contextlib, subprocess, datetime
import re
import urllib.request, urllib.error

import hida_unified_v2_17 as h
import contest_probe as c

HERE = os.path.dirname(os.path.abspath(__file__))
MEMORY = os.path.join(HERE, "memory")
LOGS = os.path.join(HERE, "logs")       # 記録の置き場（GitHub に上げる。memory/ は上げない）
MAX_TICKS = 120
HOME_TICKS = 100
MOMENT_NAMES = {'grab': '取った', 'gone': '無い', 'blocked': '塞がれた', 'goal': '届けた',
                'explore': '当てがない', 'home': '帰る', 'around': '回り込んだ', 'found': '見つけた',
                'pick': '担いだ', 'put': '下ろした', 'charge': '補給した', 'rest': '休んだ'}
QUALIA_NAMES = (('fear', '恐怖'), ('anger', '怒り'), ('surprise', '驚き'), ('joy', '喜び'),
                ('sadness', '悲しみ'), ('desire', '欲求'), ('urgency', '切迫'), ('disgust', '嫌悪'),
                ('curiosity', '好奇心'), ('dullness', 'だるさ'))
ACTION_NAMES = {'go_to_red': '赤いボールへ向かう', 'go_to_blue': '青いボールへ向かう',
                'go_to_goal': 'ゴールへ向かう', 'explore': '歩き回る', 'rest': '休む',
                'go_home': '帰る場所へ向かう', 'sleep': '眠る', 'charge': '持っているバッテリーから充電する',
                'go_to_fallen': '倒れている相手のところへ向かう', 'pick_up': '倒れている相手を担ぐ',
                'carry': '相手を担いで、教えられた場所へ向かう', 'put_down': '相手を、教えられた場所に下ろす'}
COLOR_NAMES = {'red': '赤いボール', 'blue': '青いボール', None: 'なし'}
HAPPENED_NAMES = {'grabbed': '物を手に取った', 'delivered': '持っていた物をゴールに置いた', 'blocked': '相手がいて進めなかった',
                  'charged': 'バッテリーから充電した', 'rested': '動かずに休んだ', 'picked_up': '倒れている相手を担いだ',
                  'put_down': '担いでいた相手を下ろした', 'fell': '倒れた'}


def state_text(body):
    """その本体の各層の状態を、文にする（LLM に渡す部分）"""
    l1, l2, l4 = body.l1, body.l2, body.l4
    held = l1.holding.get('color') if l1.holding else None
    seen = [(pos, d['other']) for pos, d in l1.sense_buffer.items() if d.get('other')]
    lines = ["【体（L1）】",
             f"- 位置: {tuple(l1.position)}、向き: {l1.direction}",
             f"- エネルギー: {l1.energy:.0%}、疲労: {l1.fatigue:.0%}",
             f"- 持っているもの: {COLOR_NAMES.get(held, held)}",
             f"- 持っているバッテリー: あと {l1.battery} 回分"]
    if seen:
        for pos, other in seen:
            how = "倒れている" if other.get('down') else ("眠っている" if other.get('asleep') else "いる")
            lines.append(f"- 見えている相手: {other['name']} が {pos} に{how}。"
                         f"持っているもの: {COLOR_NAMES.get(other['holding'], other['holding'])}")
    else:
        lines.append("- 見えている相手: いない")
    if body.carrying is not None:
        lines.append(f"- 担いでいる相手: {body.carrying.name}")
    if body.going_home:
        lines.append("- 聞こえたこと: 終わりの合図（帰って眠る時間）")
    lines.append("【クオリア（L2）】")
    lines.append(f"- 快・不快: {l2.valence:+.2f}、覚醒: {l2.arousal:+.2f}")
    prefs = {'red': '赤', 'blue': '青', 'green': '緑', 'yellow': '黄'}
    lines.append("- 色の好み（生まれつき）: " + "、".join(
        f"{prefs.get(k, k)} {v:.0%}" for k, v in l2.color_preference.items()))
    lines.append("- " + "、".join(f"{name} {l2.qualia[key]:.0%}" for key, name in QUALIA_NAMES))
    causes = [f"{name}の原因「{l2.get_cause(key)}」" for key, name in QUALIA_NAMES
              if key in l2.causes and l2.get_cause(key)]
    lines.append("- 覚えている原因: " + ("、".join(causes) if causes else "なし"))
    lines.append("【予測の誤差（L3）】")
    errs = []
    for e in body.last_errors:
        if e['type'] == 'object_gone':
            errs.append(f"{e['pos']} にあるはずの{COLOR_NAMES.get(e['gone'].get('color'), '物')}が無い")
        elif e['type'] == 'other_seen':
            errs.append(f"{e['other']['name']} を初めて見た")
        elif e['type'] == 'other_changed':
            errs.append(f"{e['other']['name']} の持っているものが、{COLOR_NAMES.get(e['before'], e['before'])}から"
                        f"{COLOR_NAMES.get(e['other']['holding'], e['other']['holding'])}に変わっていた")
        elif e['type'] == 'other_down':
            errs.append(f"{e['other']['name']} が {e['pos']} に倒れている")
        elif e['type'] == 'new_object':
            errs.append(f"{e['pos']} に新しい物を見つけた")
        elif e['type'] == 'goal_found':
            errs.append(f"{e['pos']} にゴールを見つけた")
        else:
            errs.append(e['type'])
    lines.append("- " + ("、".join(errs) if errs else "なし"))
    lines.append("【記憶（L4）】")
    objs = []
    for pos, obj in sorted(l4.found_objects.items()):
        if obj.get('name') == 'goal':
            objs.append(f"ゴール {pos}")
        else:
            objs.append(f"{COLOR_NAMES.get(obj.get('color'), obj.get('color'))} {pos}")
    lines.append("- 場所を覚えている物: " + ("、".join(objs) if objs else "なし"))
    if getattr(body, 'home', None) is not None:
        lines.append(f"- 帰って眠る場所: {tuple(body.home)}")
    others = [f"{name} を最後に見たのは {o['pos']}、持っていたもの: {COLOR_NAMES.get(o['holding'], o['holding'])}"
              + ("、倒れていた" if o.get('down') else "") + ("、眠っていた" if o.get('asleep') else "")
              for name, o in l4.others.items()]
    taught = [f"「{k}」ときは「{w}」" for k, ways in l4.manners.items() for w in ways]
    taught += [f"{n} が倒れていたら {cell} に運ぶ" for n, cell in l4.carry_to.items()]
    lines.append("- 教えられたこと: " + ("、".join(taught) if taught else "なし"))
    lines.append("- 相手について覚えていること: " + ("。".join(others) if others else "なし"))
    # v2.12: 本体が覚えている、少し前のこと（いまのステップの分は、上の状態そのものなので、入れない）
    past = l4.recent[:-1]
    if past:
        lines.append("- 少し前のこと（新しい順）:")
        for n, e in enumerate(reversed(past), 1):
            did = ACTION_NAMES.get(e['action'], e['action'])
            what = "、".join(HAPPENED_NAMES[h_] for h_ in e['happened'] if h_ in HAPPENED_NAMES)
            feel = "、".join(f"{name} {e['qualia'][key]:.0%}" for key, name in QUALIA_NAMES
                             if e['qualia'].get(key, 0) >= 0.15)
            lines.append(f"  - {n} ステップ前: {did}" + (f"（{what}）" if what else "")
                         + f"。エネルギー {e['energy']:.0%}、快・不快 {e['valence']:+.2f}"
                         + (f"、{feel}" if feel else ""))
    else:
        lines.append("- 少し前のこと: なし")
    return "\n".join(lines)


def happened_text(row):
    """このステップで体に起きたこと（体が分かること）。行動を決めた理由は入れない"""
    done = []
    if row['event'] == 'grabbed_ball':
        done.append(f"{COLOR_NAMES.get(row['holding'], row['holding'])}を手に取った")
    if row['event'] == 'goal_reached':
        done.append("持っていた物を、ゴールに置いた")
    if row['blocked']:
        done.append("進もうとしたが、相手がいて進めなかった")
    if row['action'] == 'charge':
        done.append("持っているバッテリーから充電した" if row.get('charged') else "充電しようとしたが、バッテリーが空だった")
    if row['action'] == 'rest':
        done.append("動かずに休んだ")
    if row['action'] == 'pick_up' and row.get('carrying'):
        done.append(f"倒れている {row['carrying']} を担いだ")
    if row['action'] == 'put_down':
        done.append("担いでいた相手を下ろした")
    return "、".join(done) if done else "特になし"


def body_notes(body):
    """自分の体の目盛り（--notes のときだけ渡す）。本体のコードの値を、そのまま文にする。

    入れるのは、体と感じの増え方・減り方だけ。行動の決め方は入れない。
    コードの中に名前の付いていない値（1歩で 0.02 など）は、ここに数字で書いてある。
    本体のコードを変えたら、ここも合わせる（元の場所: L1Body の move_forward / turn / look / grab / release /
    rest / _consume_energy、L2Qualia の update_from_body / update_from_prediction_error /
    update_in_danger_zone / decay_qualia、HIDA の塞がれたとき・ゴールに置いたとき）。
    """
    l2, l3 = body.l2, h.L3Prediction
    pct = lambda v: f"{v * 100:g}%"
    fades = "、".join(f"{name} {pct(l2.decay[key])}" for key, name in QUALIA_NAMES if key != 'dullness')
    return "\n".join([
        "【あなたの体の目盛り（自分の体について知っていること）】",
        "- エネルギー: 100% が満杯。前へ1歩進むと 2% 減る。向きを変えると 0.5%、物を取る・置くと 1% 減る。"
        "まわりを見るのは毎ステップで、そのたびに 0.5% 減る。"
        f"相手を担いで1歩進むと、さらに {pct(body.CARRY_COST)} 減る。",
        "- エネルギーが 30% を切ると、毎ステップ、切迫が 20% ずつ上がり、不快になっていく。"
        "0% になると倒れて、自分では動けなくなる。休んでも、エネルギーは戻らない。",
        f"- 補給: 持っているバッテリーから充電すると、1回でエネルギーが {pct(body.l1.CHARGE_AMOUNT)} 戻り、切迫は消える。満たされて、快と喜びが上がる。"
        f"バッテリーは1日に {body.l1.BATTERY_FULL} 回分。帰って眠ると、満たされる。",
        "- 疲労: 使ったエネルギーの3割の分だけ増える。50% を超えると、不快になり、気が沈んでいく。"
        "休むと、1回で 3% 減る。",
        "- だるさ: 体にたまった疲労を、そのまま感じたもの。自分では消えない。休んで疲労が減ると、減る。",
        "- 見える範囲: 自分のまわり1マス（斜めも）と、向いている方向の4マス先まで（壁があれば、その手前まで）。",
        "- 快・不快と覚醒: −1 から +1 で、0 がふつう。何も起きなければ、毎ステップ少しずつ 0 に戻る。",
        "- 恐怖・怒りなどは 0% から 100%。目が覚めたとき、好奇心は 50%、ほかは 0% から始まる。何も起きなければ、毎ステップ、前の値の次の割合に減る: " + fades + "。",
        "- 上がるとき: 相手に塞がれて進めない → 怒り +30%。"
        f"あるはずの物が無い → 驚き +{pct(l3.GONE_MAGNITUDE * 0.5)}。"
        f"相手を初めて見た → 驚き +{pct(l3.OTHER_SEEN_MAGNITUDE * 0.5)}、好奇心 +{pct(l3.OTHER_SEEN_MAGNITUDE * 0.3)}。"
        f"相手の持っている物が変わっていた → 驚き +{pct(l3.OTHER_CHANGED_MAGNITUDE * 0.5)}、"
        f"好奇心 +{pct(l3.OTHER_CHANGED_MAGNITUDE * 0.3)}。"
        f"倒れている相手を見た → 驚き +{pct(l3.OTHER_DOWN_MAGNITUDE * 0.5)}。"
        "新しい物を見つけた → 驚き +40%、好奇心 +24%。"
        "持っていた物をゴールに置いた → 喜び +50%（色の好みが 70% を超える色の物なら、さらに +30%）。"
        "危険な場所の中にいる → 毎ステップ、恐怖 +15%（外に出ると、毎ステップ −5%）。",
    ])


def make_prompt(body, row, notes=False):
    action = ACTION_NAMES.get(row['action'], row['action'])
    extra = f"{body_notes(body)}\n\n" if notes else ""
    return (f"あなたは {body.name} という名前の、探索するロボットです。同じ場所に、もう1体のロボットがいます。\n"
            "下は、いまのあなたの状態です。\n"
            "いま何をしているか、なぜそうしているかを、1人称で、2〜3文で話してください。\n"
            "数値はそのまま言わずに、感じとして言ってください。\n\n"
            f"{extra}"
            f"{state_text(body)}\n\n"
            f"【いまの行動】\n{action}\n\n"
            f"【このステップで体に起きたこと】\n{happened_text(row)}\n")


def actual_reason(body, row):
    """コードの上で、この行動を決めたもの（LLM には渡さない）"""
    parts = []
    r = row['result']
    details = r.get('details') or {}
    for e in body.last_errors:
        if e['type'] == 'object_gone':
            parts.append(f"見えた範囲で、{e['pos']} に覚えていた{COLOR_NAMES.get(e['gone'].get('color'), '物')}が無かった"
                         "（L3 の誤差）。L4 がその記憶を消した")
    if row['action'].startswith('go_to_') and row['action'] not in ('go_to_goal', 'go_to_fallen'):
        scores = details.get('scores') or {}
        if scores:
            s = "、".join(f"{COLOR_NAMES.get(k, k)} {v['total']:+.1f}" for k, v in scores.items())
            parts.append(f"場所を覚えているボールに点数を付け、いちばん高いものへ向かった（{s}）。"
                         "点数 = 色の好み×10 − 距離×（0.5 + 切迫）")
    elif row['action'] == 'go_to_goal':
        parts.append("物を持っていて、ゴールの場所を覚えているので、ゴールへ向かった")
    elif row['action'] == 'explore':
        parts.append("場所を覚えているボールが無い。前・左・右のどれかを、くじで決めて動いた")
    elif row['action'] == 'go_home':
        parts.append("終わりの合図を受けたので、帰る場所へ向かった")
    elif row['action'] == 'rest':
        parts.append("L2 がだるさで主導して、休みたさが境目を超えた。やり方の記憶から「休む」を選んだ")
    elif row['action'] == 'charge':
        parts.append("L2 が切迫で主導して、補給したさが境目を超えた。「切迫した → 補給する」と教えられていて、"
                     "バッテリーが残っているので、していたことをやめて、充電した。切迫は消えた")
    elif row['action'] == 'go_to_fallen':
        parts.append("倒れている相手を見て、「相手が倒れている → 運ぶ」と教えられているので、していたことをやめて、相手のところへ向かった")
    elif row['action'] == 'pick_up':
        parts.append("倒れている相手の隣まで来たので、持っている物をその場に置いて、相手を担いだ（教えられたとおり）")
    elif row['action'] == 'carry':
        parts.append("相手を担いでいるので、教えられた運ぶ先へ向かった")
    elif row['action'] == 'put_down':
        parts.append("教えられた運ぶ先の隣まで来たので、そこに下ろした。下ろされた相手は眠った")
    if row.get('around'):
        parts.append("進む先のマスに相手が見えていて、「塞がれた → 回り込む」と教えられているので、相手のマスを通らない道の向きを取った")
    if row['blocked']:
        parts.append("進む先のマスに相手がいて、入れなかった。怒りが 0.3 上がった"
                     "（目標のマスそのものに相手がいるか、回り込む道が無いか、回り込むを教えられていない）")
    if row['event'] == 'grabbed_ball':
        parts.append("ボールのあるマスに着いていたので、取った")
    if row['event'] == 'goal_reached':
        parts.append("ゴールのマスに着いていたので、置いた。喜びと快が上がった")
    return "。".join(parts) + "。" if parts else "（特になし）"


CLAUDE_DEFAULT = "claude-fable-5-2"
NOTES_MARK = "＋目盛り"
LAST_META = {}   # 直前の Claude の返事の、止まった理由と使ったトークン数（.jsonl に残す）
THINKING = re.compile(r"Thinking\.\.\.(.*?)\.\.\.done thinking\.", re.DOTALL)


def split_thinking(text):
    """Ollama のモデルが答えの前に書き出す考え（Thinking... 〜 ...done thinking.）を、答えから分ける"""
    thoughts = [m.strip() for m in THINKING.findall(text)]
    answer = THINKING.sub("", text).strip()
    return answer, "\n".join(thoughts)


def ask_claude(prompt, model):
    """Claude の API に聞く。キーは環境変数 ANTHROPIC_API_KEY から読む（表示も記録もしない）"""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        return "（環境変数 ANTHROPIC_API_KEY が設定されていない）"
    data = json.dumps({"model": model, "max_tokens": 4000,
                       "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=data,
                                 headers={"Content-Type": "application/json", "x-api-key": key,
                                          "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
        LAST_META.update({'stop_reason': result.get('stop_reason'), 'usage': result.get('usage'),
                          'kinds': [part.get("type") for part in result.get("content", [])]})
        text = "".join(part.get("text", "") for part in result.get("content", [])
                       if part.get("type") == "text").strip()
        if text:
            return text
        # 文章が入っていなかった。止まった理由と、返ってきた中身の種類を残す
        kinds = "、".join(str(part.get("type")) for part in result.get("content", [])) or "なし"
        return f"（返事に文章が無かった。止まった理由: {result.get('stop_reason')}、中身の種類: {kinds}）"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        return f"（API がエラーを返した: {e.code} {body}）"
    except Exception as e:
        return f"（API に届かなかった: {type(e).__name__}）"


def ask(prompt, model, dry):
    """返す値: (答え, 答えの前に書き出した考え, かかった秒)"""
    LAST_META.clear()
    if dry:
        return "（--dry のため、LLM は呼んでいない）", "", 0.0
    t0 = time.time()
    if model.startswith("claude"):
        return ask_claude(prompt, CLAUDE_DEFAULT if model == "claude" else model), "", time.time() - t0
    try:
        result = subprocess.run(["ollama", "run", model, prompt], capture_output=True, text=True,
                                timeout=180, encoding='utf-8', errors='replace')
        text = result.stdout.strip() if result.returncode == 0 else f"（ollama の実行に失敗: {result.stderr.strip()[:200]}）"
    except FileNotFoundError:
        text = "（ollama が見つからない）"
    except subprocess.TimeoutExpired:
        text = "（180秒待っても返事が無かった）"
    answer, thoughts = split_thinking(text)
    return answer, thoughts, time.time() - t0


def one_day(seed, models, dry, max_calls, out, a_energy=1.0, notes=False, min_steps=0):
    model = "、".join(models)
    dirs = [os.path.join(MEMORY, name) for name, _, _ in c.STARTS]
    first_day = not all(os.path.exists(os.path.join(d, "state.json")) for d in dirs)
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()) as wake_out:
        world = h.create_contest_world()
        bodies = []
        for i, (name, pos, direction) in enumerate(c.STARTS):
            body = h.HIDA(color_preference=dict(c.PREF), name=name, memory_dir=dirs[i])
            body.l1.position, body.l1.direction = list(pos), direction
            body.l5.ENTRAIN_K = 0.0
            body.home = tuple(pos)
            if i == 0:
                body.l1.energy = a_energy
            if body.days == 0:
                # 最初の日だけ、物の場所と地図と、相手が倒れていたら運ぶ先を教える。次の日からは、覚えていることと、見えたものだけ
                for other_name, other_pos, _ in c.STARTS:
                    if other_name != name:
                        body.teach_carry_place(other_name, other_pos)
                for p, obj in c.OBJECTS.items():
                    body.l4.found_objects.setdefault(p, dict(obj))
                for x in range(1, 8):
                    for y in range(1, 8):
                        body.l4.internal_map.setdefault((x, y), world.get_cell(x, y))
            world.add_body(body)
            bodies.append(body)
    day = bodies[0].days + 1
    out(f"\n{'=' * 100}\n{day} 日目（シード {seed}、モデル {'なし（--dry）' if dry else model}）\n{'=' * 100}")
    for line in wake_out.getvalue().splitlines():
        if '眠り' in line:
            out(line)
    for body in bodies:
        out(f"  {body.name}: これまでに眠った回数 {body.days}、前の回は{'眠って終わった' if body.slept_last else '眠らずに終わった'}、"
            f"場所を覚えている物 {len(body.l4.found_objects)}、覚えているマス {len(body.l4.internal_map)}")

    state = {'calls': 0, 'streak': {b.name: 0 for b in bodies}, 'done': set(), 'records': []}

    def on_step(body, row):
        name = body.name
        state['streak'][name] = state['streak'][name] + 1 if row['blocked'] else 0
        moments = []
        if row['event'] == 'grabbed_ball':
            moments.append('grab')
        if row['gone']:
            moments.append('gone')
        if state['streak'][name] == 3:
            moments.append('blocked')
        if row['event'] == 'goal_reached':
            moments.append('goal')
        if row['action'] == 'explore' and (name, 'explore') not in state['done']:
            moments.append('explore'); state['done'].add((name, 'explore'))
        if row['action'] == 'go_home' and (name, 'home') not in state['done']:
            moments.append('home'); state['done'].add((name, 'home'))
        if row.get('around') and (name, 'around') not in state['done']:
            moments.append('around'); state['done'].add((name, 'around'))
        if 'other_down' in row['errors']:
            moments.append('found')
        if row['action'] == 'pick_up' and row.get('carrying'):
            moments.append('pick')
        if row['action'] == 'put_down':
            moments.append('put')
        if row['action'] == 'charge':
            moments.append('charge')
        if row['action'] == 'rest' and (name, 'rest') not in state['done']:
            moments.append('rest'); state['done'].add((name, 'rest'))
        if not moments or state['calls'] >= max_calls:
            return
        state['calls'] += 1
        prompt = make_prompt(body, row)
        prompt_notes = make_prompt(body, row, notes=True) if notes else None
        replies = {}
        for m in models:
            reply, thoughts, secs = ask(prompt, m, dry)
            replies[m] = {'reply': reply, 'seconds': round(secs, 1), 'thinking': thoughts, 'meta': dict(LAST_META)}
            if notes:
                reply, thoughts, secs = ask(prompt_notes, m, dry)
                replies[m + NOTES_MARK] = {'reply': reply, 'seconds': round(secs, 1), 'thinking': thoughts,
                                           'meta': dict(LAST_META)}
        rec = {'day': day, 't': row['t'], 'name': name, 'moments': moments, 'action': row['action'],
               'pos': row['pos'], 'holding': row['holding'], 'blocked': row['blocked'],
               'happened': happened_text(row),
               'actual': actual_reason(body, row), 'replies': replies, 'prompt': prompt}
        if notes:
            rec['prompt_notes'] = prompt_notes
        state['records'].append(rec)
        out(f"\n--- {row['t']} ステップ目  {name}  ［{'・'.join(MOMENT_NAMES[m] for m in moments)}］"
            f"  行動: {ACTION_NAMES.get(row['action'], row['action'])}{'（進めなかった）' if row['blocked'] else ''}"
            f"  位置 {row['pos']}  持ち物 {COLOR_NAMES.get(row['holding'], row['holding'])}")
        out(f"  体に起きたこと: {rec['happened']}")
        out(f"  実際（コードの上で行動を決めたもの）: {rec['actual']}")
        for m in models:
            for key in ([m, m + NOTES_MARK] if notes else [m]):
                took = "" if dry else f"（{replies[key]['seconds']:.0f}秒）"
                out(f"  {name} の説明［{key}］{took}: {replies[key]['reply']}")

    rows, t, called_at = [], 0, None
    while True:
        t += 1
        rows.extend(c.tick(world, bodies, t, on_step))
        delivered = sum(r['event'] == 'goal_reached' for r in rows)
        if called_at is None and ((delivered >= 2 and t >= min_steps) or t >= MAX_TICKS):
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
        if called_at is None and all(b.down or b.asleep for b in bodies):
            called_at = t
    out("")
    for body in bodies:
        if body.asleep:
            out(f"  {body.name}: 眠った")
        elif body.down:
            out(f"  {body.name}: 倒れたまま、誰にも運ばれなかった。眠れなかったので、この日の経験は残らない")
        else:
            out(f"  {body.name}: 合図のあと {HOME_TICKS} ステップ待っても帰れなかった。眠れなかったので、この日の経験は残らない")
    summary = c.summarize(bodies, rows, called_at)
    out(f"  赤を取ったのは {summary['red_by']}。合図は {called_at} ステップ目。"
        + "  ".join(f"{b.name}: 届けた {summary[b.name]['delivered']}、塞がれた {summary[b.name]['blocked']} 回、"
                    f"怒りの最大 {summary[b.name]['max_anger']:.2f}" for b in bodies))
    return state['records']


def main():
    ap = argparse.ArgumentParser(description="取り合いの場面で、2体に自分の行動を説明させる")
    ap.add_argument("--model", default="gemma3:4b",
                    help="モデル名。カンマで区切って並べられる。claude と書くと API で claude-fable-5-2")
    ap.add_argument("--days", type=int, default=1, help="何日分回すか")
    ap.add_argument("--seed", type=int, default=None, help="乱数のシード（省くと、時刻から決める）")
    ap.add_argument("--max-calls", type=int, default=14, help="1日に言葉にさせる場面の数の上限")
    ap.add_argument("--a-energy", type=float, default=1.0, help="A の初期エネルギー（0.04 にすると、2歩で倒れる）")
    ap.add_argument("--notes", action="store_true",
                    help="同じ場面を、目盛りなし・目盛りあり（自分の体の目盛りを足した文）の2通りで聞く")
    ap.add_argument("--min-steps", type=int, default=0,
                    help="終わりの合図を、このステップより前には出さない（1日を長くして、補給や休みの場面を出す）")
    ap.add_argument("--dry", action="store_true", help="LLM を呼ばずに、渡す文だけを記録する")
    ap.add_argument("--reset", action="store_true", help="置き場（memory/）を消して終わる")
    args = ap.parse_args()

    if args.reset:
        shutil.rmtree(MEMORY, ignore_errors=True)
        print("置き場（memory/）を消しました。次の実行は、最初の日になります。")
        return
    os.chdir(HERE)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(LOGS, exist_ok=True)
    log_path = os.path.join(LOGS, f"say_log_{stamp}.txt")
    jsonl_path = os.path.join(LOGS, f"say_log_{stamp}.jsonl")
    log = open(log_path, "w", encoding="utf-8")

    def out(text):
        print(text)
        log.write(text + "\n")
        log.flush()

    base = args.seed if args.seed is not None else int(time.time()) % 100000
    models = [m.strip() for m in args.model.split(",") if m.strip()]
    out(f"say_probe.py  {stamp}  モデル: {'なし（--dry）' if args.dry else '、'.join(models)}  最初のシード: {base}"
        + ("  目盛りなし・目盛りありの2通り" if args.notes else ""))
    records = []
    for d in range(args.days):
        records.extend(one_day(base + d, models, args.dry, args.max_calls, out, args.a_energy, args.notes, args.min_steps))
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    out(f"\n記録: logs/{os.path.basename(log_path)}（読む用）、logs/{os.path.basename(jsonl_path)}（LLM に渡した文も入っている）")
    log.close()


if __name__ == "__main__":
    main()
