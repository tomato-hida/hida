"""
view_probe.py
本体の動きを、画面で見るためのファイル（HTML）を作る（v2.17）。LLM は使わない。

  世界: 中が 13×13 の広い世界（v2.13）。ゴール1、ボール6、充電できる場所2。本体は2体（--bodies で 3、4 にもできる）。
  何日か続けて動かし、1ステップごとの様子を記録して、1つの HTML ファイルに書き出す。
  できた view_日時.html を、ブラウザで開く（ダブルクリック）。再生・一時停止・コマ送り・日の切り替えができる。
  ほかに入れるものは要らない（Python の標準ライブラリだけで作り、HTML の中に全部入っている）。

  画面に出るもの:
    マス目、壁、ゴール、ボール、充電できる場所、本体（向き、持っている物、倒れている・眠っている・担いでいる）、
    本体が見えている範囲、本体ごとの体と感じ（エネルギー、バッテリー、だるさ、切迫、恐怖、怒り、驚き、喜び、好奇心、快・不快）、
    そのステップの行動と、体に起きたこと、取っているやり方、探している相手

実行:
  python3 view_probe.py                    … 3日分（1日 300 ステップ）
  python3 view_probe.py --days 5 --move-every 2 --move-both   … 充電できる場所が、2日ごとに2つとも移る
  python3 view_probe.py --bodies 3
  python3 view_probe.py --memory memory_view  … 記憶をこのフォルダに置いて、次に実行したとき、続きの日から始める
  python3 view_probe.py --video --days 4 --move-every 2 --move-both   … 録画用の画面（video_日時.html）。
        開いて、録画を始めてから、スペースキーで再生。1〜3 で速さ、R で最初から。F11 で全画面にすると、枠が入らない
依存: Python標準ライブラリのみ（hida_unified_v2_17.py と同じフォルダで実行）
"""
import io, os, json, shutil, random, argparse, datetime, contextlib, tempfile

import hida_unified_v2_17 as h
import test_entrainment_ablation as ab
import contest_probe as c
import wide_probe as w

HERE = os.path.dirname(os.path.abspath(__file__))
ACTION_NAMES = {'go_to_red': '赤いボールへ向かう', 'go_to_blue': '青いボールへ向かう', 'go_to_green': '緑のボールへ向かう',
                'go_to_goal': 'ゴールへ向かう', 'explore': '歩き回る', 'rest': '休む', 'go_home': '帰る場所へ向かう',
                'sleep': '眠る', 'charge': '持っているバッテリーから充電する', 'charge_here': '充電できる場所で満たす',
                'go_to_charger': '充電できる場所へ向かう', 'search': '知り合いを探しに行く',
                'go_to_fallen': '倒れている相手のところへ向かう', 'pick_up': '倒れている相手を担ぐ',
                'carry': '相手を担いで運ぶ', 'put_down': '相手を下ろす', 'none': '（動かない）'}
HAPPENED = {'grabbed': 'ボールを取った', 'delivered': 'ゴールに届けた', 'blocked': '相手がいて進めなかった',
            'charged': 'バッテリーから充電した', 'charged_here': '充電できる場所で満たした', 'rested': '休んだ',
            'picked_up': '相手を担いだ', 'put_down': '相手を下ろした', 'fell': '倒れた'}
QUALIA = ('dullness', 'urgency', 'fear', 'anger', 'surprise', 'joy', 'curiosity')


def errors_of(body):
    """そのステップの L3 の誤差のうち、画面の字幕に使うもの"""
    out = []
    for e in body.last_errors:
        if e['type'] == 'object_gone':
            out.append('gone_' + str(e['gone'].get('name')))
        elif e['type'] == 'new_object' and e['object'].get('name') == 'charger':
            out.append('new_charger')
        elif e['type'] == 'other_down':
            out.append('other_down:' + str(e['other'].get('name')))
    return out


def snapshot(body, stepped):
    l1, l2 = body.l1, body.l2
    last = body.l4.recent[-1] if (stepped and body.l4.recent) else None
    return {'p': list(l1.position), 'd': l1.direction,
            'h': l1.holding.get('color') if l1.holding else None,
            'e': round(l1.energy, 3), 'b': l1.battery,
            'q': [round(l2.qualia.get(k, 0.0), 3) for k in QUALIA], 'v': round(l2.valence, 3),
            'a': last['action'] if last else 'none',
            'x': [k for k in last['happened']] if last else [],
            'dn': bool(body.down), 'sl': bool(body.asleep), 'gh': bool(body.going_home),
            'c': body.carrying.name if body.carrying is not None else None,
            'cb': body.carried_by.name if body.carried_by is not None else None,
            'w': body.way, 'lf': body.looking_for,
            'er': errors_of(body) if stepped else [],
            's': [list(k) for k in l1.sense_buffer.keys()] if stepped else [],
            'm': [[list(p), o.get('name'), o.get('color')] for p, o in body.l4.found_objects.items()]}


def one_day(seed, dirs, day_len, home_ticks, starts):
    ab.clean_persistence()
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        world = h.create_wide_world()
        bodies = []
        for i, (name, pos, direction) in enumerate(starts):
            body = h.HIDA(color_preference=dict(w.PREF), name=name, memory_dir=dirs[i])
            body.l1.position, body.l1.direction = list(pos), direction
            body.l5.ENTRAIN_K = 0.0
            body.home = tuple(pos)
            if body.days == 0:
                for other_name, other_pos, _ in starts:
                    if other_name != name:
                        body.teach_carry_place(other_name, other_pos)
                body.l4.found_objects.setdefault(h.WIDE_GOAL, {'name': 'goal', 'color': None, 'rotten': False})
            world.add_body(body)
            bodies.append(body)
    day_no = bodies[0].days + 1
    frames, t, called = [], 0, None
    noticed = {b.name: list(b.noticed_missing) for b in bodies}
    while True:
        t += 1
        rows = c.tick(world, bodies, t, None)
        stepped = {r['name'] for r in rows}
        frames.append({'o': [[list(p), o.get('name'), o.get('color')] for p, o in world.objects.items()],
                       'b': {b.name: snapshot(b, b.name in stepped) for b in bodies},
                       'sig': called is not None})
        if called is None and t >= day_len:
            called = t
            for body in bodies:
                if not body.down and body.ways_used:
                    with contextlib.redirect_stdout(io.StringIO()):
                        body.remember_ways()
                body.call_home()
        if all(b.asleep or b.down for b in bodies) and not any(b.carrying is not None for b in bodies):
            break
        if called is not None and t >= called + home_ticks:
            break
    ab.clean_persistence()
    return {'day': day_no, 'frames': frames, 'signal': called, 'noticed': noticed,
            'chargers': [list(p) for p in h.WIDE_CHARGERS],
            'end': {b.name: ('眠った' if b.asleep else ('倒れたまま' if b.down else '帰れなかった')) for b in bodies}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--day-len", type=int, default=300)
    ap.add_argument("--home-ticks", type=int, default=150)
    ap.add_argument("--bodies", type=int, default=2, choices=(2, 3, 4))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--move-every", type=int, default=0, help="この日数ごとに、充電できる場所の片方が移る")
    ap.add_argument("--move-both", action="store_true", help="移る日に、2つとも移る")
    ap.add_argument("--memory", default=None, help="記憶の置き場（このフォルダの中の名前）。付けると、次の実行で続きの日になる")
    ap.add_argument("--out", default=None, help="書き出すファイル名")
    ap.add_argument("--video", action="store_true",
                    help="録画用の画面にする（16:9、大きい字幕、見せ場で少し止まる、最初に説明の画面）。video_日時.html に書く")
    args = ap.parse_args()

    w.MOVE_BOTH = bool(args.move_both)
    starts = list(h.WIDE_STARTS) + list(w.EXTRA_STARTS[:args.bodies - 2])
    root = os.path.join(HERE, args.memory) if args.memory else tempfile.mkdtemp(prefix="view_")
    dirs = [os.path.join(root, name) for name, _, _ in starts]
    days = []
    for d in range(args.days):
        first = dirs[0] and os.path.exists(os.path.join(dirs[0], "state.json"))
        done = json.load(open(os.path.join(dirs[0], "state.json"), encoding="utf-8")).get('days', 0) if first else 0
        before = tuple(h.WIDE_CHARGERS) if d > 0 else None
        h.WIDE_CHARGERS = w.chargers_for(args.seed, done, args.move_every)
        days.append(one_day(args.seed * 1000 + done, dirs, args.day_len, args.home_ticks, starts))
        days[-1]['moved'] = before is not None and tuple(h.WIDE_CHARGERS) != before
        print(f"  {days[-1]['day']} 日目: {len(days[-1]['frames'])} ステップ、"
              + "、".join(f"{n} {e}" for n, e in days[-1]['end'].items()))
    if not args.memory:
        shutil.rmtree(root, ignore_errors=True)
    h.WIDE_CHARGERS = w.BASE_CHARGERS

    data = {'size': 15, 'days': days, 'qualia': QUALIA, 'actions': ACTION_NAMES, 'happened': HAPPENED,
            'homes': {name: list(pos) for name, pos, _ in starts},
            'title': f"HIDA v2.17  本体 {args.bodies} 体、中が 13×13 の世界"
                     + (f"、充電できる場所が {args.move_every} 日ごとに{'2つとも' if args.move_both else '片方'}移る" if args.move_every else "")}
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = os.path.join(HERE, args.out or f"{'video' if args.video else 'view'}_{stamp}.html")
    html = (TEMPLATE_VIDEO if args.video else TEMPLATE).replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"書き出した: {os.path.basename(out)}（ブラウザで開く）")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>HIDA の動きを見る</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body{font-family:"Hiragino Sans","Yu Gothic UI","Meiryo",sans-serif;margin:0;background:#f4f3ef;color:#222}
  header{padding:10px 16px;background:#2f3b46;color:#fff;font-size:15px}
  .wrap{display:flex;flex-wrap:wrap;gap:14px;padding:12px 16px;align-items:flex-start}
  canvas{background:#fff;border:1px solid #bbb;border-radius:6px;max-width:100%;height:auto}
  .side{flex:1;min-width:300px;max-width:520px}
  .bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
  button,select{font-size:14px;padding:5px 10px;border:1px solid #999;border-radius:5px;background:#fff;cursor:pointer}
  button.on{background:#2f3b46;color:#fff;border-color:#2f3b46}
  input[type=range]{flex:1;min-width:160px}
  .card{background:#fff;border:1px solid #ccc;border-radius:8px;padding:10px 12px;margin-bottom:10px}
  .card h3{margin:0 0 6px;font-size:15px;display:flex;justify-content:space-between;gap:8px}
  .tag{font-size:12px;padding:1px 7px;border-radius:10px;background:#eee;font-weight:normal}
  .row{display:flex;align-items:center;gap:6px;font-size:12.5px;margin:2px 0}
  .row .n{width:64px;color:#555}
  .row .t{flex:1;height:10px;background:#eee;border-radius:5px;overflow:hidden;position:relative}
  .row .f{height:100%;border-radius:5px}
  .row .x{width:38px;text-align:right;font-variant-numeric:tabular-nums;color:#444}
  .act{font-size:14px;margin:6px 0 2px}
  .hap{font-size:13px;color:#b0412e;min-height:1.3em}
  .small{font-size:12px;color:#666}
  .legend{font-size:12.5px;color:#444;line-height:1.9}
  .legend span{display:inline-block;margin-right:12px;white-space:nowrap}
  .sw{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:4px}
  #log{font-size:12.5px;max-height:150px;overflow:auto;background:#fff;border:1px solid #ccc;border-radius:8px;padding:8px 10px}
  #log div{padding:1px 0;border-bottom:1px dotted #eee}
</style></head><body>
<header id="title"></header>
<div class="wrap">
  <div>
    <canvas id="cv" width="600" height="600"></canvas>
    <div class="legend" style="margin-top:6px">
      <span><i class="sw" style="background:#f2c94c"></i>ゴール</span>
      <span><i class="sw" style="background:#27ae60"></i>充電できる場所</span>
      <span><i class="sw" style="background:#e74c3c;border-radius:50%"></i><i class="sw" style="background:#3498db;border-radius:50%"></i><i class="sw" style="background:#2ecc71;border-radius:50%"></i>ボール</span>
      <span>三角 = 本体（とがった方が前）</span>
      <span>色の枠 = 帰る場所</span>
      <span>うすい色 = 見えている範囲</span>
    </div>
  </div>
  <div class="side">
    <div class="bar" id="days"></div>
    <div class="bar">
      <button id="play">▶ 再生</button>
      <button id="prev">◀ 1コマ</button>
      <button id="next">1コマ ▶</button>
      <select id="speed"><option value="600">ゆっくり</option><option value="250" selected>ふつう</option><option value="90">速い</option><option value="25">とても速い</option></select>
      <label class="small"><input type="checkbox" id="mem"> 覚えている物を表示</label>
    </div>
    <div class="bar"><input type="range" id="sl" min="0" max="0" value="0"><span id="st" class="small"></span></div>
    <div id="cards"></div>
    <div class="small" style="margin:4px 0">起きたこと（このステップまで）</div>
    <div id="log"></div>
  </div>
</div>
<script>
const D = __DATA__;
const COL = {A:'#2d6cdf',B:'#e67e22',C:'#8e44ad',D:'#16a085'};
const BALL = {red:'#e74c3c',blue:'#3498db',green:'#2ecc71',yellow:'#f1c40f'};
const QN = {dullness:'だるさ',urgency:'切迫',fear:'恐怖',anger:'怒り',surprise:'驚き',joy:'喜び',curiosity:'好奇心'};
const QC = {dullness:'#7f8c8d',urgency:'#d35400',fear:'#8e44ad',anger:'#c0392b',surprise:'#f39c12',joy:'#27ae60',curiosity:'#2980b9'};
const WAYN = {'まっすぐ':'まっすぐ進む','避ける':'避ける','休む':'休む'};
let day = 0, t = 0, timer = null;
const cv = document.getElementById('cv'), g = cv.getContext('2d');
const N = D.size, S = cv.width / N;
document.getElementById('title').textContent = D.title;

function frames(){ return D.days[day].frames; }
function names(){ return Object.keys(D.homes); }

function buildDays(){
  const el = document.getElementById('days'); el.innerHTML = '';
  D.days.forEach((d,i)=>{ const b=document.createElement('button'); b.textContent = d.day+' 日目';
    if(i===day) b.className='on'; b.onclick=()=>{day=i;t=0;stop();setup();}; el.appendChild(b); });
}
function setup(){
  buildDays();
  const sl = document.getElementById('sl'); sl.max = frames().length-1; sl.value = 0;
  const cards = document.getElementById('cards'); cards.innerHTML='';
  names().forEach(n=>{ const c=document.createElement('div'); c.className='card'; c.id='card_'+n; cards.appendChild(c); });
  draw();
}
function tri(x,y,dir,color,alpha){
  const cx=(x+.5)*S, cy=(y+.5)*S, r=S*.36, a={N:-Math.PI/2,E:0,S:Math.PI/2,W:Math.PI}[dir];
  g.save(); g.globalAlpha=alpha; g.translate(cx,cy); g.rotate(a);
  g.beginPath(); g.moveTo(r,0); g.lineTo(-r*.8,r*.75); g.lineTo(-r*.45,0); g.lineTo(-r*.8,-r*.75); g.closePath();
  g.fillStyle=color; g.fill(); g.restore();
}
function draw(){
  const f = frames()[t];
  g.clearRect(0,0,cv.width,cv.height);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
    const wall = (x===0||y===0||x===N-1||y===N-1);
    g.fillStyle = wall ? '#4a5560' : '#fbfaf7'; g.fillRect(x*S,y*S,S,S);
    g.strokeStyle='#e3e0d8'; g.lineWidth=1; g.strokeRect(x*S+.5,y*S+.5,S-1,S-1);
  }
  // 見えている範囲
  names().forEach(n=>{ const b=f.b[n]; g.fillStyle=COL[n]; g.globalAlpha=.09;
    b.s.forEach(c=>{ if(c[0]>0&&c[1]>0&&c[0]<N-1&&c[1]<N-1) g.fillRect(c[0]*S,c[1]*S,S,S); }); g.globalAlpha=1; });
  // 帰る場所
  names().forEach(n=>{ const h=D.homes[n]; g.strokeStyle=COL[n]; g.lineWidth=3; g.strokeRect(h[0]*S+3,h[1]*S+3,S-6,S-6);
    g.fillStyle=COL[n]; g.font='10px sans-serif'; g.textAlign='left'; g.fillText(n+'の家',h[0]*S+5,h[1]*S+13); });
  // 物
  f.o.forEach(o=>{ const x=o[0][0],y=o[0][1];
    if(o[1]==='goal'){ g.fillStyle='#f2c94c'; g.fillRect(x*S+6,y*S+6,S-12,S-12); g.fillStyle='#6b5200'; g.font='bold 13px sans-serif'; g.textAlign='center'; g.fillText('ゴール',(x+.5)*S,(y+.5)*S+5); }
    else if(o[1]==='charger'){ g.fillStyle='#27ae60'; g.fillRect(x*S+7,y*S+7,S-14,S-14); g.fillStyle='#fff'; g.font='bold 18px sans-serif'; g.textAlign='center'; g.fillText('⚡',(x+.5)*S,(y+.5)*S+7); }
    else if(o[1]==='ball'){ g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.24,0,7); g.fillStyle=BALL[o[2]]||'#999'; g.fill(); g.strokeStyle='#0003'; g.lineWidth=1; g.stroke(); }
  });
  // 覚えている物
  if(document.getElementById('mem').checked){
    names().forEach((n,i)=>{ f.b[n].m.forEach(m=>{ const x=m[0][0],y=m[0][1]; g.strokeStyle=COL[n]; g.setLineDash([4,3]); g.lineWidth=2;
      g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.40-i*4,0,7); g.stroke(); g.setLineDash([]); }); });
  }
  // 本体
  names().forEach(n=>{ const b=f.b[n]; if(b.cb) return;
    const x=b.p[0], y=b.p[1];
    if(b.dn){ g.fillStyle='#888'; g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.3,0,7); g.fill(); g.strokeStyle=COL[n]; g.lineWidth=3; g.stroke();
      g.fillStyle='#fff'; g.font='bold 14px sans-serif'; g.textAlign='center'; g.fillText('×',(x+.5)*S,(y+.5)*S+5); }
    else tri(x,y,b.d,COL[n], b.sl?0.35:1);
    g.fillStyle='#111'; g.font='bold 12px sans-serif'; g.textAlign='center';
    g.fillText(n + (b.sl?' zz':'') , (x+.5)*S, y*S+S-3);
    if(b.h){ g.beginPath(); g.arc(x*S+S-9,y*S+9,6,0,7); g.fillStyle=BALL[b.h]||'#999'; g.fill(); g.strokeStyle='#000'; g.lineWidth=1; g.stroke(); }
    if(b.c){ g.fillStyle='#888'; g.beginPath(); g.arc(x*S+9,y*S+9,6,0,7); g.fill(); g.fillStyle='#fff'; g.font='9px sans-serif'; g.fillText(b.c,x*S+9,y*S+12); }
  });
  // 右の札
  names().forEach(n=>{ const b=f.b[n]; const c=document.getElementById('card_'+n);
    let state = b.sl?'眠っている':(b.dn?'倒れている':(b.cb?(b.cb+' に担がれている'):(b.gh?'帰る途中':'起きている')));
    let h = '<h3><span style="color:'+COL[n]+'">'+n+'</span><span class="tag">'+state+'</span></h3>';
    h += '<div class="act">'+(D.actions[b.a]||b.a)+'</div>';
    h += '<div class="hap">'+b.x.map(k=>D.happened[k]||k).join('、')+'</div>';
    const bar=(nm,val,col,txt)=>'<div class="row"><span class="n">'+nm+'</span><span class="t"><span class="f" style="display:block;width:'+Math.max(0,Math.min(100,val*100))+'%;background:'+col+'"></span></span><span class="x">'+txt+'</span></div>';
    h += bar('エネルギー', b.e, b.e<0.3?'#c0392b':'#2c3e50', Math.round(b.e*100)+'%');
    h += '<div class="row"><span class="n">バッテリー</span><span>'+'■'.repeat(b.b)+'□'.repeat(Math.max(0,3-b.b))+'　あと '+b.b+' 回分</span></div>';
    D.qualia.forEach((k,i)=>{ h += bar(QN[k], b.q[i], QC[k], Math.round(b.q[i]*100)+'%'); });
    h += '<div class="row"><span class="n">快・不快</span><span class="t" style="background:linear-gradient(90deg,#f3d6d2,#eee 50%,#d5ecd9)"><span style="position:absolute;left:'+((b.v+1)*50)+'%;top:-2px;width:3px;height:14px;background:#222"></span></span><span class="x">'+(b.v>=0?'+':'')+b.v.toFixed(2)+'</span></div>';
    let ex=[]; if(b.w) ex.push('休みたいときのやり方: '+(WAYN[b.w]||b.w)); if(b.lf) ex.push('探している相手: '+b.lf); if(b.c) ex.push(b.c+' を担いでいる');
    const mm=b.m.map(m=>m[1]==='goal'?'ゴール':(m[1]==='charger'?'充電場所':({red:'赤',blue:'青',green:'緑'}[m[2]]||'')+'ボール'));
    const cnt={}; mm.forEach(x=>cnt[x]=(cnt[x]||0)+1);
    ex.push('場所を覚えている物: '+(Object.keys(cnt).length?Object.entries(cnt).map(e=>e[0]+(e[1]>1?'×'+e[1]:'')).join('、'):'なし'));
    h += '<div class="small" style="margin-top:5px">'+ex.join('　／　')+'</div>';
    c.innerHTML=h; });
  const d=D.days[day];
  document.getElementById('st').textContent = (t+1)+' / '+frames().length+' ステップ'+(f.sig?'　（終わりの合図のあと）':'');
  document.getElementById('sl').value=t;
  // 記録
  const log=document.getElementById('log'); let out=[];
  names().forEach(n=>{ if(d.noticed[n] && d.noticed[n].length) out.push('<div>朝　<b style="color:'+COL[n]+'">'+n+'</b>: きのう '+d.noticed[n].join('、')+' を見かけなかった、と気づいた</div>'); });
  for(let i=0;i<=t;i++){ const fr=frames()[i]; names().forEach(n=>{ const x=fr.b[n].x; if(x.length && !(x.length===1&&x[0]==='rested') && !(x.length===1&&x[0]==='blocked'))
      out.push('<div>'+(i+1)+'　<b style="color:'+COL[n]+'">'+n+'</b>: '+x.map(k=>D.happened[k]||k).join('、')+'</div>'); });
    if(d.signal===i+1) out.push('<div>'+(i+1)+'　— 終わりの合図 —</div>'); }
  if(t===frames().length-1) out.push('<div>終わり　'+names().map(n=>n+': '+d.end[n]).join('、')+'</div>');
  log.innerHTML=out.slice(-200).join(''); log.scrollTop=log.scrollHeight;
}
function stop(){ if(timer){clearInterval(timer);timer=null;} document.getElementById('play').textContent='▶ 再生'; }
function start(){ stop(); document.getElementById('play').textContent='❚❚ 止める';
  timer=setInterval(()=>{ if(t<frames().length-1){t++;draw();} else stop(); }, +document.getElementById('speed').value); }
document.getElementById('play').onclick=()=>{ if(timer) stop(); else { if(t>=frames().length-1) t=0; start(); } };
document.getElementById('prev').onclick=()=>{ stop(); if(t>0){t--;draw();} };
document.getElementById('next').onclick=()=>{ stop(); if(t<frames().length-1){t++;draw();} };
document.getElementById('speed').onchange=()=>{ if(timer) start(); };
document.getElementById('sl').oninput=e=>{ stop(); t=+e.target.value; draw(); };
document.getElementById('mem').onchange=draw;
document.addEventListener('keydown',e=>{ if(e.key===' '){e.preventDefault();document.getElementById('play').click();}
  if(e.key==='ArrowRight')document.getElementById('next').click(); if(e.key==='ArrowLeft')document.getElementById('prev').click(); });
setup();
</script></body></html>
"""


TEMPLATE_VIDEO = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>HIDA（録画用）</title>
<style>
  html,body{margin:0;height:100%;background:#11161b;overflow:hidden;font-family:"Hiragino Sans","Yu Gothic UI","Meiryo",sans-serif}
  #stage{position:absolute;left:50%;top:50%;width:1280px;height:720px;transform-origin:center center;background:#f4f3ef;color:#1d1d1d;overflow:hidden}
  #top{position:absolute;left:0;top:0;width:1280px;height:52px;background:#2f3b46;color:#fff;display:flex;align-items:center;justify-content:space-between;box-sizing:border-box;padding:0 22px;font-size:21px}
  #top b{font-size:24px}
  #cv{position:absolute;left:18px;top:62px;background:#fff;border-radius:8px}
  #cap{position:absolute;left:18px;top:650px;width:1244px;height:58px;border-radius:10px;background:#1f2932;color:#fff;font-size:28px;font-weight:bold;display:flex;align-items:center;justify-content:center;gap:12px;box-sizing:border-box;padding:0 16px;white-space:nowrap;overflow:hidden}
  #cards{position:absolute;left:616px;top:62px;width:646px;display:flex;gap:12px}
  .card{flex:1;background:#fff;border-radius:10px;padding:12px 14px;box-sizing:border-box;height:578px;border-top:8px solid #999}
  .card h3{margin:0;font-size:28px;display:flex;justify-content:space-between;align-items:center}
  .tag{font-size:17px;padding:2px 12px;border-radius:14px;background:#eee;font-weight:normal;color:#333}
  .act{font-size:22px;font-weight:bold;margin:8px 0 0;min-height:56px;line-height:1.25}
  .row{margin:5px 0 0}
  .row .n{display:flex;justify-content:space-between;font-size:18px;color:#333}
  .row .t{height:14px;background:#e9e7e1;border-radius:7px;overflow:hidden;margin-top:2px;position:relative}
  .row .f{display:block;height:100%;border-radius:8px}
  .bat{font-size:26px;letter-spacing:4px}
  .mem{font-size:16px;color:#555;margin-top:9px;line-height:1.4}
  #over{position:absolute;left:0;top:0;width:1280px;height:720px;background:#2f3b46;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;z-index:5}
  #over h1{font-size:54px;margin:0 0 18px}
  #over p{font-size:27px;margin:8px 0;line-height:1.6}
  #over .leg{font-size:23px;margin-top:26px;line-height:2.1;color:#dfe6ec}
  #over .hint{font-size:19px;color:#9fb0bf;margin-top:30px}
  .sw{display:inline-block;width:20px;height:20px;border-radius:4px;vertical-align:-3px;margin:0 6px 0 18px}
</style></head><body>
<div id="stage">
  <div id="top"><span><b>HIDA</b>　人間の力学で動く NPC の実験</span><span id="clock"></span></div>
  <canvas id="cv" width="580" height="580"></canvas>
  <div id="cards"></div>
  <div id="cap"></div>
  <div id="over"></div>
</div>
<script>
const D = __DATA__;
const COL = {A:'#2d6cdf',B:'#e67e22',C:'#8e44ad',D:'#16a085'};
const BALL = {red:'#e74c3c',blue:'#3498db',green:'#2ecc71',yellow:'#f1c40f'};
const BN = {red:'赤い',blue:'青い',green:'緑の'};
const SHOW = [['dullness','だるさ','#7f8c8d'],['urgency','切迫（腹が減った）','#d35400'],['anger','怒り','#c0392b'],['surprise','驚き','#f39c12'],['joy','喜び','#27ae60']];
let day = 0, t = 0, timer = null, base = 110, phase = 'intro', capText = '', capWho = null, capLeft = 0;
const cv = document.getElementById('cv'), g = cv.getContext('2d');
const N = D.size, S = cv.width / N;
const names = Object.keys(D.homes);
function fit(){ const k = Math.min(window.innerWidth/1280, window.innerHeight/720);
  document.getElementById('stage').style.transform = 'translate(-50%,-50%) scale('+k+')'; }
window.addEventListener('resize', fit); fit();
function frames(){ return D.days[day].frames; }

function over(html){ const o=document.getElementById('over'); o.innerHTML=html; o.style.display='flex'; }
function hideOver(){ document.getElementById('over').style.display='none'; }
function intro(){
  phase='intro';
  over('<h1>人間の力学で動く NPC の実験</h1>'
    +'<p>体と感じの数値が動いて、行動が決まります。</p><p>いつ休むか、いつ補給するかは、その数値から出てきます。</p>'
    +'<p>「腹が減ったら食べる」「倒れている相手は運ぶ」などは、<br>人が子どもに教えるように、最初に教えてあります。</p>'
    +'<div class="leg"><span style="color:#8fb6ff">▲</span> <span style="color:#ffb776">▲</span> 本体（'+names.join('・')+'）'
    +'<i class="sw" style="background:#f2c94c"></i>ゴール<i class="sw" style="background:#27ae60"></i>充電できる場所'
    +'<i class="sw" style="background:#e74c3c;border-radius:50%"></i>ボール<br>ボールを見つけて、ゴールへ届ける。腹が減ったら補給する。疲れたら休む。夕方、家に帰って眠る。</div>'
    +'<div class="hint">スペースキーで開始　／　1・2・3 で速さ　／　R で最初から</div>');
}
function dayCard(next){
  phase='card';
  const d=D.days[day]; let lines=[];
  if(d.moved) lines.push('この朝、充電できる場所が、別の場所へ移っています。本体は、まだ知りません。');
  if(day>0){ names.forEach(n=>{ const e=D.days[day-1].end[n]; if(e!=='眠った') lines.push(n+' は、きのう'+(e==='倒れたまま'?'倒れたまま':'帰れず')+'、眠れませんでした。<br>きのうのことは覚えていません。手持ちのバッテリーも、空のままです。'); }); }
  names.forEach(n=>{ if(d.noticed[n]&&d.noticed[n].length) lines.push(n+' は、きのう '+d.noticed[n].join('・')+' を見かけなかった、と気づきました。'); });
  over('<h1>'+d.day+' 日目</h1>'+lines.map(l=>'<p>'+l+'</p>').join(''));
  setTimeout(()=>{ if(phase==='card'){ hideOver(); phase='play'; next(); } }, lines.length?(3000+2200*lines.length):1800);
}
function ending(){
  phase='end';
  over('<h1>おわり</h1><p>HIDA（Human-Inspired Dynamic Architecture）</p><p>github.com/tomato-hida/hida</p>');
}
function tri(x,y,dir,color,alpha){
  const cx=(x+.5)*S, cy=(y+.5)*S, r=S*.38, a={N:-Math.PI/2,E:0,S:Math.PI/2,W:Math.PI}[dir];
  g.save(); g.globalAlpha=alpha; g.translate(cx,cy); g.rotate(a);
  g.beginPath(); g.moveTo(r,0); g.lineTo(-r*.8,r*.78); g.lineTo(-r*.45,0); g.lineTo(-r*.8,-r*.78); g.closePath();
  g.fillStyle=color; g.fill(); g.strokeStyle='#0005'; g.lineWidth=1; g.stroke(); g.restore();
}
function captionsFor(i){
  // そのコマで起きたことを、字幕にする。返す値: [[誰, 文, 見せ場か], ...]
  const f=frames()[i], p=i>0?frames()[i-1]:null, out=[];
  names.forEach(n=>{ const b=f.b[n], q=p?p.b[n]:null;
    b.x.forEach(k=>{
      if(k==='grabbed') out.push([n,(BN[b.h]||'')+'ボールを取った',false]);
      if(k==='delivered') out.push([n,'ゴールに届けた',false]);
      if(k==='charged') out.push([n,'腹が減った。手持ちのバッテリーで補給（あと '+b.b+' 回分）',false]);
      if(k==='charged_here') out.push([n,'充電できる場所で、満タンにした',true]);
      if(k==='fell') { if(!q||!q.dn) out.push([n,'エネルギーが尽きて、倒れた',true]); }
      if(k==='picked_up') out.push([n,'倒れている '+b.c+' を担いだ',true]);
      if(k==='put_down') out.push([n,'家まで運んで、下ろした',true]);
      if(k==='rested' && !(q&&q.x.indexOf('rested')>=0)) out.push([n,'だるい。ひと休み',false]);
    });
    b.er.forEach(e=>{
      if(e==='gone_charger') out.push([n,'あるはずの充電場所が、無い',true]);
      if(e==='new_charger') out.push([n,'充電できる場所を見つけた',true]);
      if(e==='gone_ball') out.push([n,'あるはずのボールが、無い',false]);
      if(e.indexOf('other_down:')===0) out.push([n,e.split(':')[1]+' が倒れているのを見つけた',true]);
    });
    if(q){
      if(b.a==='go_to_charger' && q.a!=='go_to_charger') out.push([n,'手持ちが空。覚えている充電場所へ向かう',false]);
      if(b.a==='search' && q.a!=='search') out.push([n,b.lf+' を探しに行く',true]);
      if(b.sl && !q.sl) out.push([n,(q.cb?'家に運ばれて、':'家に帰って、')+'眠った',false]);
    }
  });
  if(D.days[day].signal===i+1) out.push([null,'夕方。終わりの合図。家に帰って眠る時間',true]);
  return out;
}
function draw(){
  const f = frames()[t];
  g.clearRect(0,0,cv.width,cv.height);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
    const wall=(x===0||y===0||x===N-1||y===N-1);
    g.fillStyle=wall?'#4a5560':(f.sig?'#f3efe6':'#fbfaf7'); g.fillRect(x*S,y*S,S,S);
    g.strokeStyle='#e3e0d8'; g.lineWidth=1; g.strokeRect(x*S+.5,y*S+.5,S-1,S-1);
  }
  names.forEach(n=>{ const b=f.b[n]; g.fillStyle=COL[n]; g.globalAlpha=.10;
    b.s.forEach(c=>{ if(c[0]>0&&c[1]>0&&c[0]<N-1&&c[1]<N-1) g.fillRect(c[0]*S,c[1]*S,S,S); }); g.globalAlpha=1; });
  names.forEach(n=>{ const h=D.homes[n]; g.strokeStyle=COL[n]; g.lineWidth=4; g.strokeRect(h[0]*S+3,h[1]*S+3,S-6,S-6);
    g.fillStyle=COL[n]; g.font='bold 12px sans-serif'; g.textAlign='center'; g.fillText('家',(h[0]+.5)*S,h[1]*S+15); });
  f.o.forEach(o=>{ const x=o[0][0],y=o[0][1];
    if(o[1]==='goal'){ g.fillStyle='#f2c94c'; g.fillRect(x*S+4,y*S+4,S-8,S-8); g.fillStyle='#6b5200'; g.font='bold 11px sans-serif'; g.textAlign='center'; g.fillText('ゴール',(x+.5)*S,(y+.5)*S+4); }
    else if(o[1]==='charger'){ g.fillStyle='#27ae60'; g.fillRect(x*S+5,y*S+5,S-10,S-10); g.fillStyle='#fff'; g.font='bold 20px sans-serif'; g.textAlign='center'; g.fillText('⚡',(x+.5)*S,(y+.5)*S+7); }
    else if(o[1]==='ball'){ g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.26,0,7); g.fillStyle=BALL[o[2]]||'#999'; g.fill(); g.strokeStyle='#0004'; g.lineWidth=1; g.stroke(); }
  });
  // 本体が覚えている充電場所（もう無い所も含む）
  names.forEach((n,i)=>{ f.b[n].m.forEach(m=>{ if(m[1]!=='charger') return; const x=m[0][0],y=m[0][1];
    g.strokeStyle=COL[n]; g.setLineDash([5,4]); g.lineWidth=2.5; g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.46-i*5,0,7); g.stroke(); g.setLineDash([]); }); });
  names.forEach(n=>{ const b=f.b[n]; if(b.cb) return; const x=b.p[0], y=b.p[1];
    if(b.dn){ g.fillStyle='#777'; g.beginPath(); g.arc((x+.5)*S,(y+.5)*S,S*.34,0,7); g.fill(); g.strokeStyle=COL[n]; g.lineWidth=4; g.stroke();
      g.fillStyle='#fff'; g.font='bold 18px sans-serif'; g.textAlign='center'; g.fillText('×',(x+.5)*S,(y+.5)*S+6); }
    else tri(x,y,b.d,COL[n],b.sl?0.35:1);
    g.fillStyle='#111'; g.font='bold 13px sans-serif'; g.textAlign='center'; g.fillText(n+(b.sl?' zz':''),(x+.5)*S,y*S+S-2);
    if(b.h){ g.beginPath(); g.arc(x*S+S-8,y*S+8,7,0,7); g.fillStyle=BALL[b.h]||'#999'; g.fill(); g.strokeStyle='#000'; g.lineWidth=1; g.stroke(); }
    if(b.c){ g.fillStyle='#777'; g.beginPath(); g.arc(x*S+8,y*S+8,7,0,7); g.fill(); g.fillStyle='#fff'; g.font='bold 10px sans-serif'; g.fillText(b.c,x*S+8,y*S+12); }
  });
  const cards=document.getElementById('cards'); let html='';
  names.forEach(n=>{ const b=f.b[n];
    const state=b.sl?'眠っている':(b.dn?'倒れている':(b.cb?(b.cb+' に運ばれている'):(b.gh?'帰る途中':'起きている')));
    let h='<div class="card" style="border-top-color:'+COL[n]+'"><h3><span style="color:'+COL[n]+'">'+n+'</span><span class="tag">'+state+'</span></h3>';
    h+='<div class="act">'+(b.sl||b.dn?'　':(D.actions[b.a]||b.a))+'</div>';
    const bar=(nm,val,col,txt)=>'<div class="row"><div class="n"><span>'+nm+'</span><span>'+txt+'</span></div><div class="t"><span class="f" style="width:'+Math.max(0,Math.min(100,val*100))+'%;background:'+col+'"></span></div></div>';
    h+=bar('エネルギー',b.e,b.e<0.3?'#c0392b':'#2c3e50',Math.round(b.e*100)+'%');
    h+='<div class="row"><div class="n"><span>手持ちのバッテリー</span><span class="bat">'+'■'.repeat(b.b)+'□'.repeat(Math.max(0,3-b.b))+'</span></div></div>';
    SHOW.forEach(q=>{ const v=b.q[D.qualia.indexOf(q[0])]; h+=bar(q[1],v,q[2],Math.round(v*100)+'%'); });
    h+='<div class="row"><div class="n"><span>気分（不快 ← → 快）</span><span>'+(b.v>=0?'+':'')+b.v.toFixed(2)+'</span></div><div class="t" style="background:linear-gradient(90deg,#f0c9c3,#eee 50%,#c9e6cf)"><span style="position:absolute;left:calc('+((b.v+1)*50)+'% - 2px);top:0;width:4px;height:14px;background:#222"></span></div></div>';
    const cnt={}; b.m.forEach(m=>{ const k=m[1]==='goal'?'ゴール':(m[1]==='charger'?'充電場所':'ボール'); cnt[k]=(cnt[k]||0)+1; });
    h+='<div class="mem">場所を覚えている物：'+(Object.keys(cnt).length?Object.entries(cnt).map(e=>e[0]+(e[1]>1?' '+e[1]:'')).join('、'):'なし')+(b.lf?'<br>探している相手：'+b.lf:'')+'</div></div>';
    html+=h; });
  cards.innerHTML=html;
  document.getElementById('clock').textContent=D.days[day].day+' 日目　'+(t+1)+' / '+frames().length+(f.sig?'　夕方':'');
  const cap=document.getElementById('cap');
  cap.innerHTML = capText ? ((capWho?'<span style="color:'+COL[capWho]+';filter:brightness(1.6)">'+capWho+'</span>':'')+'<span>'+capText+'</span>') : '';
}
function step(){
  if(phase!=='play') return;
  const caps=captionsFor(t); let hold=false;
  if(caps.length){ const pick=caps.find(c=>c[2])||caps[0]; capWho=pick[0]; capText=pick[1]; capLeft=pick[2]?22:12; hold=pick[2]; }
  else if(capLeft>0){ capLeft--; if(capLeft===0){capText='';capWho=null;} }
  draw();
  const delay = hold ? 1500 : base;
  timer=setTimeout(()=>{
    if(t<frames().length-1){ t++; step(); }
    else if(day<D.days.length-1){ day++; t=0; capText=''; dayCard(step); }
    else ending();
  }, delay);
}
function begin(){ clearTimeout(timer); day=0; t=0; capText=''; dayCard(step); }
document.addEventListener('keydown',e=>{
  if(e.key===' '){ e.preventDefault(); if(phase==='intro'||phase==='end') begin(); else if(phase==='play'){ phase='pause'; clearTimeout(timer); } else if(phase==='pause'){ phase='play'; step(); } }
  if(e.key==='1') base=220; if(e.key==='2') base=110; if(e.key==='3') base=45;
  if(e.key==='r'||e.key==='R'){ clearTimeout(timer); intro(); }
});
intro(); day=0; t=0; draw();
</script></body></html>
"""

if __name__ == "__main__":
    main()
