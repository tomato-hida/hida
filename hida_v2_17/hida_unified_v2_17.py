"""
hida_unified_v2_17.py
HIDA統合版 v2.17 - 四つの処理層（L1〜L4）と同期状態 + LLM言語化

v2.17 改訂（2026年12月31日）:
知り合いを、いつも見かけているのに見かけなかったら、気づいて探しに行くようにした。
v2.16 の本体（hida_v2_16/hida_unified_v2_16.py）は変更せずに残してある。

[考え方]
  v2.16 までの本体は、倒れている相手を、たまたま視界に入ったときにだけ見つけた。探しには行かない。
  いつもいる相手が姿を見せなくても、気にしなかった。
  人は、いつも見かける相手を見かけなければ、気づいて、見に行く。
  「あそこに物があるはず」（場所の見込み）は v2.8 からあった。「いつもなら見かけるはず」（時間の見込み）を足す。

[知り合い]
  「その相手が倒れていたら、どこへ運ぶか」を教えられている相手（l4.carry_to にいる相手）。v2.9 から変えていない。
  知り合いでない相手が倒れていても、運ばない（どこへ運べばいいか知らないので）。探しにも行かない。

[足したもの]（HIDA.NOTICE_MISSING = True のとき。False にすると v2.16 と同じ）
  見かけ方の記憶（L4）
      l4.seen_today … きょう見かけた相手
      l4.meet       … 相手ごとに、「見かけた日」の割合を、眠るたびに少しずつ直した値（0〜1）。
                       眠るときに、きょう見かけたら 1、見かけなかったら 0 へ、MEET_ALPHA の割合で寄せる。
      l4.seen_last  … 前の日に見かけたかどうか
      置き場の people.json に、眠るときに書く。
  気づく（起きたとき）
      知り合いのうち、meet が MEET_USUAL 以上（いつも見かけている）で、前の日に見かけなかった相手がいれば、
      「見かけなかった」と気づく。驚きが上がり、快・不快が下がり、原因を覚える。
      いちばん meet の高い相手を、探す相手（looking_for）にする。
  探しに行く（教えること。「知り合いを見かけない → 探しに行く」を l4.manners に足す）
      歩き回るか、ボールへ向かうところだったら、それをやめて、
        1. その相手を最後に見た場所へ向かう（覚えていなければ、2 へ）
        2. そこに着いても見かけなければ、その相手の帰る場所へ向かう
        3. そこにもいなければ、きょうは探すのをやめる
      途中で見かけたら、探すのをやめる。倒れていたら、v2.9 の「運ぶ」がそのまま働く。
      物を持っているとき、帰るとき、補給するとき、休むとき、相手を運んでいるときは、そちらが先。

  もう1つ: ゴールをいくつか覚えているときは、近い方へ向かう（think）。1つの世界では、v2.16 と同じ。

--- 以下、v2.16 の記録 ---

v2.16 改訂（2026年12月31日）:
やり方を評価するときに見る「困りごとの強さ」を、その場面の感じだけにした。
v2.15 の本体（hida_v2_15/hida_unified_v2_15.py）は変更せずに残してある。

[きっかけ]
  v2.15 は、困りごとの強さ = 恐怖 + 切迫 + だるさ、で見ていた。
  充電できる場所が日によって移る世界で回すと、休まずに歩き通す日が、また出た（1200 体・日のうち 71）。
  休んでいるあいだに、腹が減って切迫が上がると、「休んだのに悪くなった」と付いていた。
  休むことは、だるさに効く。切迫には効かない。切迫が上がったのは、休んだせいではない。

[変えたもの]
  困りごとの強さを、場面ごとに決めた感じだけで見る（HIDA.SITUATION_FEEL）。
      場面「休みたさ」… だるさ
      場面「用心」    … 恐怖（今は、用心の場面は変わり方で評価していないので、使われていない）
  HIDA.FEEL_BY_SITUATION = False にすると、v2.15 と同じ（恐怖 + 切迫 + だるさ）。

--- 以下、v2.15 の記録 ---

v2.15 改訂（2026年12月31日）:
やり方を、「取ってから、良くなったか」で評価するようにした。評価する時点を、本体が自分で区切るようにした。
v2.14 の本体（hida_v2_14/hida_unified_v2_14.py）は変更せずに残してある。

[考え方]
  人が「休むと楽になる」を覚えるのは、休んだ直後に楽になったから。1日の終わりの気分で覚えているのではない。
  v2.7〜v2.14 は、やり方を、出来事が終わったとき（ゴールに届けたとき、終わりの合図）の気分の高さで評価していた。
      ・だるいときに取ったやり方が、だるさごと悪く付く。
      ・長い1日だと、取った時点と、評価する時点が、遠く離れる。
      ・場面が変わらない限り、やり方を選び直さない（効いていなくても、1日じゅう同じやり方のまま）。

[変えたもの]（HIDA.JUDGE_BY_CHANGE = True のとき。False にすると v2.14 と同じ）
  変わり方で評価するのは、場面「休みたさ」で取ったやり方だけ（HIDA.CHANGE_FOR）。
  場面「用心」（危険）で取ったやり方は、v2.14 までと同じく、出来事が終わったときの気分で評価する。
      危険の場面も変わり方で評価すると、「危険の手前で止まって休む」が覚えられてしまった。
      止まっているだけで恐怖は減るが、危険は残る。だるさは、休めば本当に減る。この違い。
  困りごとの強さ = 恐怖 + 切迫 + だるさ（強さで数えているクオリアの合計）
  やり方を選んだときに、そのときの困りごとの強さを覚えておく。
  区切り（やり方を評価して、手放す時点）は、次のどれか。
      1. 場面が終わった（困っていない）か、場面が変わった。
      2. 選んだときより、困りごとの強さが WORSE_BY 以上増えた（効いていない、と気づく）。
         評価したあと、同じ場面で、やり方を選び直す。
      3. これまでの区切り（ゴールに届けた、終わりの合図、力尽きた）。
  評価 = （選んだときの強さ − いまの強さ）÷ 選んだときの強さ（−1〜+1 に収める）。
         良くなっていれば正、悪くなっていれば負。出来事が終わったときの気分は、使わない。
  値の直し方（WAY_ALPHA で結果へ寄せる）、選び方（いちばん値の高いやり方。どれも低ければ、まだ試していないものを試す）
  は、v2.7 のまま。

--- 以下、v2.14 の記録 ---

v2.14 改訂（2026年12月31日）:
出来事が終わったときの気分に、だるさを入れる切り替えを足した。試して、既定にはしなかった（休まない日が、かえって増えた）。
v2.13 の本体（hida_v2_13/hida_unified_v2_13.py）は変更せずに残してある。

[きっかけ]
  v2.13 の広い世界で長く回すと、1日じゅう休まずに歩き通して、だるさが上限まで上がる日が出た。
  やり方の良し悪しは、出来事が終わったときの気分で付けている（v2.7）。その気分に、だるさが入っていなかった。
  疲れ切っていても、それだけでは「悪かった」にならず、「休まずに進む」の値が下がりにくかった。

[足したもの]
  HIDA.MOOD_DULL（最初の値は False = v2.13 と同じ）
  True のとき、
      気分 = 快・不快 + 喜び − 残っている恐怖 − 残っている切迫 − だるさ（− 目的を果たせなかったときの不快）

[結果]
  広い世界で 10 系統 × 20 日。だるさの最大が 0.9 以上だった日は、
      2体: 入れない 76 / 400 → 入れる 106 / 400
      3体: 入れない 138 / 600 → 入れる 243 / 600
  「休む」は、だるい場面でだけ取るやり方なので、気分にだるさを入れると、「休む」の値そのものが下がった
  （20 日目の夜の平均で +0.18 → −0.03）。CHANGELOG_v2_14.md 参照。

--- 以下、v2.13 の記録 ---

v2.13 改訂（2026年12月31日）:
広い世界と、世界の中の「充電できる場所」を足した。
v2.12 の本体（hida_v2_12/hida_unified_v2_12.py）は変更せずに残してある。

[考え方]
  持っているバッテリー（3回分）は、弁当。1日を長くすると、足りなくなる。
  世界の中に、充電できる場所を置く。本体は、歩き回って見つけ、場所を覚える。
  充電できる場所では、自分も満たされ、持っているバッテリーも満たされる。

[足したもの]
  広い世界（create_wide_world）
      15×15（外側は壁、中は 13×13）。ゴール1つ、ボール6つ（赤2・青2・緑2）、充電できる場所2つ。
      本体を2体、左右の端 (1, 7) と (13, 7) に置く想定。危険ゾーンは置いていない。
  充電できる場所（世界の物。name = 'charger'）
      ボールやゴールと同じく、見えたら L3 の誤差（新しい物）になり、L4 が場所を覚える。眠っても覚えている。
  教えること（l4.manners に足す。TEACH_MANNERS のとき）
      「充電できる場所にいる → 満たす」
          その場所のマスにいて、バッテリーが減っているか、補給したさが境目以上なら、満たす（行動 'charge_here'）。
          エネルギーが 1.0 に、バッテリーが BATTERY_FULL に戻る。切迫は消える。満たされる（v2.12 と同じ）。
      「手持ちが空 → 充電できる場所へ行く」
          バッテリーが 0 で、充電できる場所を覚えていれば、していたことをやめて、いちばん近い所へ向かう
          （行動 'go_to_charger'）。場所を覚えていなければ、何もしない（歩き続けて、力尽きることがある）。
          終わりの合図のあとは、補給したさが境目以上のときだけ向かう（眠ればバッテリーは満たされるので）。
          相手を運んでいるあいだは、向かわない。
  同じ色のボールをいくつか覚えているときは、近い方を比べる（think）。1色1つの世界では、v2.12 と同じ。

--- 以下、v2.12 の記録 ---

v2.12 改訂（2026年12月31日）:
少し前のことを、本体が覚えているようにした。補給すると、満たされるようにした。
v2.11 の本体（hida_v2_11/hida_unified_v2_11.py）は変更せずに残してある。

[考え方]
  人は、腹が減ったから食べた、という一連の流れを覚えている。食べると満たされるが、その前の空腹も覚えている。
  v2.11 までの本体は、補給すると切迫が 0 になるだけで、何も残らなかった。
  いまの状態だけを言葉にする役（LLM）に渡すと、「余裕があるのに補給した自分」しか見えなかった。
  渡す側で前の状態を足すのではなく、本体が覚えているようにする。渡すのは、これまでどおり本体の状態だけ。

[足したもの]
  少し前のこと（L4Memory.recent）
      毎ステップの終わりに、そのステップにしたこと・体に起きたこと・体と感じの値を、1つ書く。
      新しい方から RECENT_KEEP 個だけ覚えている。古いものから忘れる。眠ると、消える（短い記憶）。
      行動を決めるのには、まだ使っていない。
  切迫の原因（L2 の、感じの原因を覚える仕組みを使う）
      エネルギーが少なくて切迫が上がったとき、原因「エネルギーが少ない」を覚える。
      原因は、感じより早く忘れる（前からの仕組み）。補給して切迫が消えても、少しのあいだは残る。
  満たされる（HIDA.CHARGE_SATISFIES = True のとき）
      補給すると、快が CHARGE_VALENCE、喜びが CHARGE_JOY 上がる。喜びの原因「補給して、満たされた」を覚える。
      False にすると、補給したときの動きは v2.11 と同じ。

--- 以下、v2.11 の記録 ---

v2.11 改訂（2026年12月31日）:
エネルギー（腹が減る）と疲労（疲れる）を分けた。
v2.10 の本体（hida_v2_10/hida_unified_v2_10.py）は変更せずに残してある。

[考え方]
  エネルギーが減るのは、人で言えば腹が減ること。休んでも戻らない。補給しないと戻らない。
  疲労は、休めば抜ける。
  v2.10 までは、休むとエネルギーが戻り、疲労も減った。腹が減ったのも疲れたのも、休めば直る作りだった。
  体の値（L1）1つに、感じる口（L2）1つ、直す動作1つ、の形にそろえる。
      エネルギーが減る → 切迫   → 補給する（持っているバッテリーから充電する）
      疲労がたまる     → だるさ → 休む

[変えたもの]（SPLIT_BODY = True のとき。False にすると v2.10 と同じ）
  休む            … 疲労が減るだけ。エネルギーは戻らない（L1Body.REST_ENERGY = 0）
  だるさ          … 行動に効かせる（v2.10 の DULL_MOVES を True に）。L2 がだるさで主導すると、休みたさになる
  切迫            … L2 が切迫で主導すると、休みたさではなく、補給したさ（hunger）になる
  補給する        … 持っているバッテリーから充電する（行動 'charge'）。1回でエネルギー +CHARGE_AMOUNT。
                    補給すると、切迫は消える。バッテリーは1日に BATTERY_FULL 回分。眠ると満たされる。
                    眠らずに終えた回のあとは、満たされない（残りは state.json に書いてある）
  教えること      … 「切迫したら、補給する」を、最初の記憶（l4.manners）に入れる。回り込む・運ぶと同じ扱い
  危険マスの中では、補給しない。出たあとは、用心が残っていても補給する（休むのは、用心が消えるまで待つ）

[変えていないもの]
  疲労の増え方（使ったエネルギー × 0.3）と、休んだときの減り方（1回で 0.03）。
  エネルギーが 30% を切ると切迫が上がること。疲労が 50% を超えると不快になること。
  やり方の記憶（まっすぐ／避ける／休む）の仕組み。「休みたさ」の出どころが、切迫からだるさに変わっただけ。

--- 以下、v2.10 の記録 ---

v2.10 改訂（2026年12月31日）:
L2 に「だるさ」を足した。L1 の疲労を受ける口。
v2.9 の本体（hida_v2_9/hida_unified_v2_9.py）は変更せずに残してある。

[考え方]
  人は「このくらい動くと疲れる」と知っているから疲れるのではない。体に疲労物質がたまり、それを感じて疲れる。
  v2.9 までは、たまった量にあたるもの（L1 の疲労）はあったが、それを感じたもの（L2 の感じ）が無かった。
  疲労は、50% を超えたときに快・不快と覚醒を下げる、という形で混ぜてあるだけだった。
  体から来る感じは、出どころ（L1 の値）1つにつき、受ける口（L2 の感じ）を1つ持たせる。その1つ目。

[足したもの]
  L2 のクオリアに 'dullness'（だるさ）。毎ステップ、L1 の疲労の値をそのまま受ける（L2Qualia.FEEL_DULL）。
  強さで持つ。自分では消えない（疲労が減れば、減る）。
  疲労が 50% を超えたときに快・不快と覚醒を下げる、という v2.9 までの決まりは、そのまま残してある。

[切り替え]
  DULL_MOVES（SyncState と HIDA の両方にある。HIDA.set_dull_moves で揃えて切り替える）
    False（最初の値）… だるさは、感じとして持つだけ。主導の数え方にも、記憶の強さにも入れない。
                        行動は v2.9 と同じになる（好奇心と同じで、今は行動に使われない値）。
    True             … だるさを、体の切迫と同じく強さで数える（BODY_KEYS と同じ扱い）。
                        L2 がだるさで主導すると、休みたさになる。エネルギーが 30% を切る前でも、休むことがある。

--- 以下、v2.9 の記録 ---

v2.9 改訂（2026年12月31日）:
教えることを2つ足した。「相手が前にいたら回り込む」「倒れている相手を見つけたら、運ぶ」。
v2.8 の本体（hida_v2_8/hida_unified_v2_8.py）は変更せずに残してある。

[考え方]
  人間も、最初は「人は避けるんだぞ」「倒れている人は助けるんだぞ」と教えられる。
  v2.4〜v2.6 で決まりを書き、v2.7 で経験の記憶に移したのと同じ順で、まず教える形で入れる。
  経験で値が動くようにするのは、出来事の区切りの仕組みができてから。

[変更1: 教えられたことの記憶（L4）]
  agent.l4.manners。形は {場面: {やり方: [値, 回数]}}（やり方の記憶 l4.ways と同じ形）。
  HIDA.TEACH_MANNERS = True のとき、最初の記憶として次を入れておく。
    '塞がれた'         → 回り込む（+0.5）
    '相手が倒れている' → 運ぶ（+0.5）
  値は、いまは動かない。眠るときに manners.json に書き、起きるときに読む。
  HIDA.TEACH_MANNERS = False で、v2.8 と同じ動き（塞がれたら押し続ける、倒れている相手は運ばない）。

[変更2: 回り込む]
  進もうとする先のマスに、ほかの本体が見えていたら、そのマスを通らない道を、覚えている地図の上で探す。
  見つかれば、その道の1歩目の向きへ進む。同じ長さの道がいくつかあれば、くじで選ぶ。
  目標のマスそのものに相手がいるとき（相手がボールやゴールの上にいるとき）は、道が無いので、
  v2.8 と同じく、そのまま進もうとして塞がれる。

[変更3: 倒れる]
  エネルギーが 0 になった本体は、その場に倒れる（agent.down = True）。動かない。
  ほかの本体からは、倒れていることが見える（'other' の 'down'）。
  倒れたときに、それまでに取ったやり方を振り返る（力尽きた回として覚える）。

[変更4: 運ぶ]
  倒れている相手が見えたら、L3 の誤差（other_down）にする。L2 には驚きと不快が出る。
  「運ぶ」を教えられている本体は、していたことをやめて、相手のところへ行く（go_to_fallen）。
  隣まで行ったら、持っている物をその場に置いて、相手を担ぐ（pick_up）。
  相手の帰る場所へ運び（carry）、隣まで行ったら、そこに下ろす（put_down）。下ろされた本体は、そこで眠る。
  担いでいるあいだは、1歩ごとのエネルギーの消費が増える（CARRY_COST）。
  運ぶ先は、最初に教える（agent.teach_carry_place(相手の名前, マス)。「倒れていたら、ここに運ぶんだよ」）。
  L4 に覚える（agent.l4.carry_to）。眠るときに map.json に書く。世界から読み取ってはいない。
  運ぶ先を教えられていない相手は、倒れているのを見ても、運ばない。
  誰にも見つけられなかった本体は、倒れたまま。眠れないので、その日の経験は残らない。

v2.9 追加の初期DNA（仮の値。決め直す対象）:
- HIDA.TEACH_MANNERS、TAUGHT_VALUE（v2.7 と同じ値を使う）、CARRY_COST
- L3Prediction.OTHER_DOWN_MAGNITUDE
- L2 の、other_down への応じ方

──────── 以下は v2.8 までの記録 ────────

hida_unified_v2_8.py
v2.8 改訂（2026年12月31日）:
本体を、同じ世界に何体か置けるようにした。眠りを足した。
v2.7 の本体（hida_v2_7/hida_unified_v2_7.py）は変更せずに残してある。

[変更1: ほかの本体が見える（行動だけ）]
  L1 の見える範囲にほかの本体がいれば、その位置と、持っている物が見える。言葉は聞こえない。
  L4 は、最後に見た位置と持っている物を覚える（agent.l4.others）。
  L3 は、初めて見たとき（other_seen）と、持っている物が変わっていたとき（other_changed）を誤差にする。
  ほかの本体がいるマスには入れない。入ろうとして塞がれると、ボブに塞がれたときと同じく怒りが出る。

[変更2: あるはずの物が無い]
  覚えている場所を見て、物が無ければ、L3 の誤差（object_gone）にする。L4 はその物の記憶を消す。
  L2 には、驚きと、あてが外れた不快が出る。
  「取られた」という感じ方は入れていない。相手が先に取っても、本体の側では「あるはずの物が無い」だけ。
  L3Prediction.NOTICE_GONE = False で切れる。

[変更3: 帰る場所と眠り]
  本体に帰る場所（agent.home）を持たせる。call_home() が終わりの合図。
  合図のあと、本体は帰る場所へ歩き、着いたら眠る（action は 'go_home' → 'sleep'）。
  やり方の値は、v2.7 と同じく、1回の出来事が終わるたびに、その場で直す。その日のうちに使える。
  眠ると、それが置き場に書かれて、次に起きたときにも残る。眠らなければ、その日に覚えた分は消える。
  出来事の区切り（remember_ways）のあとは、やり方を選び直す（v2.7 では、区切りのたびに本体を作り直していた）。
  試したこと（HIDA.LEARN_AT_SLEEP = True）:
    値を直すのを、全部、眠ってからにする。起きているあいだは、結果（そのときの気分）を覚えておくだけ。
    この形では、良くないやり方を試して動けなくなった本体が、帰れず、眠れず、その失敗を覚えられずに、
    次の日も同じことをくり返した（sleep_probe.py）。既定にはしていない。

[変更4: 記憶は本体ごとの置き場に、眠るときに書く]
  HIDA(name=..., memory_dir=...) で、本体ごとの記憶の置き場を決める。
  眠るときに、やり方の記憶（ways.json）、地図と物の場所（map.json）、長期記憶（ltm.json）、
  変調値（modulation.json）、層ごとの活動量の目盛り（sync.json）を書く。起きるときに読む。
  目盛りは、各層の活動量を揃えるために使う「その層がこれまでに出した最大値」。
  HIDA.KEEP_SCALE = False で、持ち越さない（起きるたびに初めの値に戻る）。
起きているあいだは書かない。眠らずに終わった回の経験は、残らない。
  state.json に、起きているか・眠ったかを書く。起きたときに前の回が「起きている」のままだったら、
  前の回は眠らずに終わったと分かる（agent.slept_last = False）。
  memory_dir を渡さなければ、v2.7 と同じ動き（作業フォルダの hida_ltm.json と hida_modulation.json）。

帰る場所も置き場も渡さず、世界に本体を1体だけ置けば、v2.7 と同じ結果になる。

v2.8 追加の初期DNA（仮の値。決め直す対象）:
- L3Prediction.NOTICE_GONE、GONE_MAGNITUDE、OTHER_SEEN_MAGNITUDE、OTHER_CHANGED_MAGNITUDE
- L2 の、object_gone・other_seen・other_changed への応じ方
- HIDA.LEARN_AT_SLEEP、REVIEW_WAY_HOME、KEEP_SCALE

──────── 以下は v2.7 までの記録 ────────

hida_unified_v2_7.py
v2.7 改訂（2026年12月9日）:
やり方を、経験の記憶として持つようにした。
v2.6 の本体（hida_v2_6/hida_unified_v2_6.py）は変更せずに残してある。

[v2.6 まで]
  「用心があったら危険マスを避ける」「休みたさがあったら休む」「危険マスの中では休まない」
  という決まりを、動くところのコードに直接書いていた。経験しても、増えも変わりもしなかった。

[変更1: やり方の記憶（L4）]
  困った場面ごとに、取ったやり方と、そのあと快・不快がどう動いたかを覚える。
    場面   = （用心と休みたさのどちらが強いか、いま危険マスの中か、この先に危険があるか）
    やり方 = まっすぐ／避ける／休む
    値     = そのやり方を取った回が、どういう気分で終わったか（L2 で測る）。覚えるたびに少しずつ寄せる
  記憶は agent.l4.ways に入る。

[変更2: やり方を記憶から選ぶ]
  用心か休みたさが出ているあいだを「困っているあいだ」とする。
  場面が変わるたびに、その場面で覚えている中でいちばん値の高いやり方を選ぶ。
  覚えているやり方がどれも良くなかった（値が TRY_BELOW 未満）なら、まだ試していないやり方を試す。
  何も覚えていない場面では、まっすぐ進む（v2.3 までの動き）。
  場合分け（危険マスの中では休まない、など）は書いていない。

[変更3: 振り返って覚える]
  1回の出来事が終わったとき（ゴールに着いたとき、力尽きたとき、時間切れのとき）、
  そのあいだに取った（場面、やり方）の全部に、同じ結果を付ける。
    結果 = 終わったときの気分
         = 快・不快（L2 の valence） + 喜び − 残っている恐怖 − 残っている切迫
           − 目的を果たせなかったときの不快（UNMET_VALUE。ゴールに着けなかったとき）
    値 ← 値 + WAY_ALPHA ×（結果 − 値）
  ゴールに着けば上がり、痛みを受けたり、怖いまま・体力が少ないまま終わったり、
  着けなかったりすると下がる。

[教える（TEACH_WAYS）]
  True のとき、最初の記憶として次を入れておく（v2.6 までの決まりにあたる）。
    用心が強い場面                     → 避ける（+0.5）
    休みたさが強く、危険マスの外       → 休む（+0.5）
    休みたさが強く、危険マスの中       → 避ける（+0.5）、休む（−0.5）
  False のとき、記憶は空で始まる。
  どちらの場合も、経験で値が動く。

用心と休みたさがいつ・どれだけ出るかは、これまでどおり層の主導の計算で決まる。
「避ける」「休む」の中身（道の探し方、休み方）は、体の動かし方として書いてある。
どの場面でどのやり方を取るかは、記憶で決まる。

LEARN_WAYS = False にすると、v2.6 と同じ結果になる。

v2.7 追加の初期DNA（仮の値。決め直す対象）:
- WAY_ALPHA、教えるときの値（±0.5）、UNMET_VALUE（目的を果たせなかったときの不快）、
  TRY_BELOW（ここまで良くなければ、ほかのやり方も試す、という境目）

──────── 以下は v2.6 までの記録 ────────

hida_unified_v2_6.py
v2.6 改訂（2026年12月9日）:
体力が少ないときに、休むようにした。
v2.5 の本体（hida_v2_5/hida_unified_v2_5.py）は変更せずに残してある。

[決めたこと（2026年12月9日）]
  怖ければ遠回りする。体力が無いだけなら、危険を突っ切らない。回復を待って遠回りする。
  危険と分かっていて突っ切るのは、別の強い要因があるときだけ。
  危険マスの中や、危険マスを出たあと用心が残っているあいだは休まない。

[v2.5 まで]
  体に「休む」（L1Body.rest）は書いてあったが、どこからも呼ばれていなかった。
  エネルギーが少なくなっても歩き続け、力尽きていた。

[変更1: 体の切迫も、強さで数える（BODY_BY_LEVEL）]
  エネルギーが 0.3 を下回ると出る切迫（urgency）を、恐怖と同じく、変化ではなく
  今の強さで数える。「いつもの水準」に含めず、決まった目盛りで揃える。
  v2.3 でも試したが、そのときは休む動きが無く、L2 が主導を続けて引き込みで
  身体の消費が増え、力尽きたので採用しなかった。v2.6 では休む動きと一緒に入れる。
  恐怖（THREAT_KEYS）と切迫（BODY_KEYS）は、別々に割合を持つ。

[変更2: 休みたさ]
  L2 が体の切迫で主導したら、その主導の強さを「休みたさ」として持つ。
    休みたさ = max（L2 の主導の強さ × L2 の活動量のうち切迫の分の割合、 前の休みたさ × REST_DECAY）
  用心は、これまでどおり恐怖の分の割合で決まる。

[変更3: 休みたさがあると、休む（REST）]
  休みたさが REST_AT 以上のとき、動かずに休む（1回でエネルギー +0.05、疲労 −0.03）。
  ただし、いまいるマスが危険マスのときと、危険マスを出たあと用心が消える
  （CAUTION_MIN 以下になる）までのあいだは、休まない。
  この先に危険を見込んで用心しているだけのとき（まだ入っていないとき）は、休んでよい。
  いまいる場所は安全なので。
  エネルギーが 0.3 以上に戻ると切迫は増えなくなり、少しずつ消える。
  切迫が引いて L2 が主導しなくなると、休みたさも消えて、また動き出す。
  いつまで休むかの決まりは書いていない。

休みたさがいつ・どれだけ出るかは、層の主導の計算で決まる。
休みたさがあったら休む、という動き方は、決まりとして書いてある。

BODY_BY_LEVEL と REST を両方 False にすると、v2.5 と同じ結果になる。

v2.6 追加の初期DNA（仮の値。決め直す対象）:
- BODY_KEYS, REST_AT, REST_DECAY

──────── 以下は v2.5 までの記録 ────────

hida_unified_v2_5.py
v2.5 改訂（2026年12月9日）:
危険ゾーンに入る前に、危険を見込むようにした。
v2.4 の本体（hida_v2_4/hida_unified_v2_4.py）は変更せずに残してある。

[v2.4 で分かったこと]
  用心（L2 が恐怖で主導した強さ）は、危険ゾーンに入ってからしか出なかった。
  地図で危険と知っているだけでは恐怖が出ず、危険ゾーンを見つけたときに主導するのは
  L3（予測誤差）だったためである。入る前に避けることができなかった。

[変更1: 危険の見込み（ANTICIPATE）]
  L3 が、いまの目標に向かってまっすぐ進むと何歩で危険マスに入るかを見込む
  （ANTICIPATE_HORIZON 歩先まで。覚えている地図を使う）。
    迫り具合 = 1 − （危険マスまでの歩数 − 1）÷ ANTICIPATE_HORIZON
  入る見込みがあれば、L2 の恐怖を ANTICIPATE_FEAR × 迫り具合 まで引き上げる。
  遠ければ弱く、近づくほど強くなる。
  フェーズ17（hida_phase17/）の「人にぶつかりそう」と同じ形
  （L3 の見込み → L2 の不快 → L2 の主導 → 用心 → 動き方）。
  そのあとは v2.4 のまま。恐怖で L2 が主導すれば用心になり、用心があれば
  危険マスを避ける道を選ぶ。
  ANTICIPATE = False にすると、見込みは行わない。

[変更2: 危険の分は、決まった目盛りで揃える（DANGER_FIXED_SCALE）]
  v2.2 から、各層の活動量を「その層がこれまでに出した最大値」で割って揃えている。
  L2 では、痛みや発見などの強い出来事で最大値が上がり、そのあとの恐怖が相対的に
  小さく見えて、L2 が主導に届かなくなっていた。
  迂回できる世界で数えると、行きに痛みを受けた回は、帰りに必ずまた危険ゾーンに入っていた。
  v2.5 では、L2 の活動量のうち危険の分は、最大値ではなく決まった目盛り
  （PEAK_INIT['L2']）で割る。L2 の最大値は、危険以外の分だけで追う。
  「危険に関わる不快には慣れない」（v2.3）の3つ目の形にあたる。
  DANGER_FIXED_SCALE = False にすると、v2.4 までの揃え方に戻る。

ANTICIPATE と DANGER_FIXED_SCALE を両方 False にすると、v2.4 と同じ結果になる。

[追加: 迂回できる世界（create_detour_world）]
  危険ゾーンが、出発点とボールのあいだにある。ボールとゴールはゾーンの外。
  ゾーンの上か下を回れば、危険マスに入らずに行ける。

v2.5 追加の初期DNA（仮の値。決め直す対象）:
- ANTICIPATE_HORIZON, ANTICIPATE_FEAR

──────── 以下は v2.4 までの記録 ────────

hida_unified_v2_4.py
v2.4 改訂（2026年12月9日）:
主導の判定を行動に返した。フェーズ17（hida_phase17/）でロボット制御用のコードに
入れたことの本体版。v2.3 の本体（hida_v2_3/hida_unified_v2_3.py）は変更せずに残してある。

[変更1: 用心]
  L2 が危険に関わる不快（恐怖）で主導したら、その主導の強さを「用心」として持つ。
    用心 = max（L2 の主導の強さ × L2 の活動量のうち危険の分の割合、 前の用心 × CAUTION_DECAY）
  主導が終わっても、用心は少しずつ消えながら残る。
  同期スコアと同期ON/OFFは、用心の計算に入っていない。

[変更2: 用心があると、危険マスを避ける道を選ぶ（CAUTION_ROUTE）]
  v2.3 までは、目標に向かって横・縦の順にまっすぐ進むだけだった。
  用心があるとき（CAUTION_MIN より大きいとき）は、覚えている地図の上で道を探す。
  危険マスに入る重みを 1 + ROUTE_DANGER_WEIGHT × 用心 として、合計がいちばん小さい道の
  1歩目に進む。用心が強いほど、遠回りしてでも危険マスを避ける。
  用心が無いときは v2.3 と同じ進み方。

[試作: 用心があると、危険ゾーンの中の物を選びにくくする（CAUTION_CHOICE、既定は切）]
  ボールを選ぶ点数で、危険ゾーンの中のボールから CHOICE_WEIGHT × 用心 を引く。

用心がいつ・どれだけ出るかは、層の主導の計算で決まる。
用心したらどう動くか（道の選び方、物の選び方）は、決まりとして書いてある。

MODE_FROM_LEADER = False にすると、v2.3 と同じ結果になる。

v2.4 追加の初期DNA（仮の値。決め直す対象）:
- CAUTION_DECAY, CAUTION_MIN, ROUTE_DANGER_WEIGHT, CHOICE_WEIGHT

──────── 以下は v2.3 までの記録 ────────

hida_unified_v2_3.py
v2.3 改訂（2026年12月9日）:
フェーズ17（hida_phase17/）で分かったことを本体に入れた改訂。
v2.2 の本体（hida_v2_2/hida_unified_v2_2.py）は変更せずに残してある。

[変更1: 危険に関わる不快は、変化ではなく強さで数える]
  v2.2 は L2 の活動量を「前のステップからの変化」で数え、そこから
  「いつもの水準」を引いて盛り上がりを出していた。差を2回取っているので、
  じわじわ強まる危険は毎ステップ同じだけ増え、盛り上がりにならなかった。
  v2.3 では、危険に関わる不快（THREAT_KEYS。既定は恐怖 fear）だけ、
  今の強さをそのまま L2 の活動量に数える。ほかのクオリアと快・不快、
  覚醒は、これまでどおり変化で数える。
  DANGER_BY_LEVEL = False で v2.2 の数え方に戻る。

[変更2: 危険に関わる不快には慣れない]
  危険が続くと「いつもの水準」が追いつき、盛り上がりが消えて L2 の主導が
  消えていた。危険の分は「いつもの水準」に含めない。危険が続くあいだ、
  その強さがそのまま盛り上がりとして残る。
  DANGER_NO_HABITUATION = False で v2.2 の扱いに戻る。

2つのスイッチを両方 False にすると、v2.2 と同じ結果になる。

[追加: 強さのまま見る版（SyncStateGraded、試作）]
  主導と同期を、あり／なしで切らずに強さのまま見る。盛り上がりが少しでもあれば
  いちばん盛り上がった層を主導層とし、同期スコアを段階（はっきり／弱い／かすか／なし）
  で読む。集中（主導が1つの層に偏る度合い）は別の軸として出す。
  HIDA は既定では SyncState を使う。graded_probe.py で比べる。

v2.3 追加の初期DNA（仮の値。決め直す対象）:
- THREAT_KEYS（危険に関わる不快として扱うクオリア）
- DANGER_BY_LEVEL, DANGER_NO_HABITUATION
- SyncStateGraded.MIN_PROMINENCE、SYNC_LEVELS、FOCUS_WINDOW（強さのまま見る版）

──────── 以下は v2.2 までの記録 ────────

hida_unified_v2_2.py
v2.2 改訂（2026年11月25日）:
v2.1 のあとの測定（hida_v2_1/CHANGELOG_v2_2_work.md）を受けた改訂。
v2.1 の本体（hida_v2_1/hida_unified_v2.py）は変更せずに残してある。

[変更1: L1 を主導層の候補から外した]
  身体は信号を渡す側で、主導するのは L2 以降である。指を切ったとき、
  切れたという信号を出すのが L1、痛みとして前に出るのは L2。
  L1 は追随層としては残る（引き込みゲインを受け、追随整合性にも数える）。

[変更2: 主導層を「いつもの水準からの盛り上がり」で決める]
  v2.1 は「活動量が閾値以上で最大の層」を主導層としていた。活動量は層ごとに
  別の定数で割っているので、どの層が主導するかが目盛りで決まっていた
  （L1 は届かず、地図を与えない条件では L4 が常に主導した）。
  v2.2 では次のようにする。
    1. 各層の活動量を、その層自身がこれまでに出した最大値で割って 0〜1 に揃える。
    2. 揃えた値から、その層の直近の平均を引く。これが盛り上がり。
    3. L2・L3・L4 のうち、盛り上がりが閾値以上で最大の層が主導層。
  ずっと高いだけの層は平均も高くなるので、主導層にならない。

[変更3: 同期ON/OFFの閾値を決め直した]
  揃えた活動量は値が大きいので、0.08/0.05 を 0.30/0.19 にした。
  基準は v2.1 のときと同じ（同じシナリオで同期ONの頻度を前の版と同程度に保つ）。

[変更4: 初期値のずれを直した]
  v2.1 では、同期判定が持つ「前ステップのエネルギー」が 1.0 で始まり、
  低エネルギーで始めた1歩目に L1 の活動量が大きく出ていた。
  開始時点の実際の値で始めるようにした。

[変更5: 名前を変えた]
  SyncState → SyncState、sync_on → sync_on。
  第5層は処理層ではなく、L1〜L4 の同期状態を記述する量である。
  同期状態を意識と呼ぶかどうかは、コードでは決めない
  （docs/theory/HIDA_theoretical_premises_draft.md）。
  HIDA の属性名 l5 と、sync_score / sync_type / sync_level はそのまま。

[変更6: 言語化に使う Claude のモデル名を更新した]
  CLAUDE_MODEL を参照。

v2.2 追加の初期DNA（仮の値。決め直す対象）:
- PEAK_INIT, PEAK_DECAY（活動量を揃えるための最大値の初期値と下がり方）
- BASE_ALPHA（「いつもの水準」の移動平均の係数）
- PROMINENCE_THRESHOLD（盛り上がりの主導判定の閾値。v2.1 の LEADER_THRESHOLD に代わる）
- ON/OFF_THRESHOLD（0.30 / 0.19）

未検証の試作: SyncStateOn（同期ONのあいだ全体として同期しやすくする版）。
HIDA は既定では SyncState を使う。

──────── 以下は v2.1 までの記録 ────────

hida_unified.py
HIDA統合版 v2.0 - 5層意識モデル + LLM言語化

L1: 身体層（プリミティブ、エネルギー）
L2: クオリア層（valence/arousal + 個別感情）
L3: 予測・構造化層（予測誤差）
L4: 記憶層（内部マップ、発見物、ラベル辞書、活性化カウンタ）
L5: 意識層（主導・追随同期、自認、言語化、コミュニケーション）

v2.0 改訂:
- L5を「対称的同期」から「主導・追随モデル」に変更
- 活動量を「状態の絶対値」から「状態の変化量」に変更
- sync_type（主導タイプ）を新規出力（'L1'/'L2'/'L3'/'L4'/None）
- L4にactivation_countを追加（記憶活性化の代理指標）
- 詳細は HIDA_theory_paper_v2_0.md §4.3 を参照

初期DNA設定（2026年5月21日決定）:
- L5の各種閾値（LEADER_THRESHOLD, ON/OFF_THRESHOLD, EMA_ALPHA）
- L4のactivation_count増加ルール
これらは「このコードの生まれながらの値」であり、論文§2.3.2の
「DNA初期値＋学習値」の枠組みに従う。最適値の探索は今後の研究対象。

v2.1 改訂（Fable 5 レビュー反映）:
本改訂は、v2.0実装に対する次の指摘に対応する。

[指摘1: sync_scoreの約分問題]
  v2.0の実装では coherence = clip01(follower_mean / leader_strength) と
  raw_sync = leader_strength × coherence を組み合わせていたが、主導層は
  定義上「全層の最大活動量」であるため常に follower_mean <= leader_strength
  となり、約分により raw_sync = follower_mean に厳密に一致していた。
  すなわち主導強度はスコアに一切寄与せず、「主導強度×追随整合性」は
  実質的に追随層3層の活動量平均だった。
  → 修正: coherenceを主導強度で正規化しない絶対量＋時間遅れ応答の合成とし、
    raw_sync = sqrt(leader_strength × coherence)（幾何平均）に変更。
    主導強度と追随整合性の両方が独立にスコアへ寄与する（予測11と整合）。

[指摘2: 非対称性が測定にしか存在しない問題]
  v2.0では各層が固定順序で更新されるだけで、主導層が追随層を実際に
  「引き込む」力学的機構が存在しなかった。非対称性はsync_typeという
  ラベルとしてのみ存在していた。
  → 修正: 引き込み機構（entrainment）を導入。ステップtの主導層の強度に
    応じて、ステップt+1の追随層の更新ゲインが上昇する:
      gain(追随層) = 1 + ENTRAIN_K × leader_strength
    L1=エネルギー動員、L2=情動応答感度、L3=予測誤差感度、
    L4=記憶活性化感度として各層に適用される。
    これにより「主導→追随」の時間的因果が力学として実在する。

[指摘3: 追随整合性が同時相関しか見ていない問題（Opus 4.8 改訂3に対応）]
  → 修正: 追随整合性に時間遅れ成分を導入。前ステップの主導信号に対する
    追随層の活動上昇（lagged response）を測定し、同時応答成分と
    LAG_WEIGHT で合成する。引き込み機構（指摘2）の導入により、
    この時間遅れ応答には測定すべき実体（因果チャネル）が存在する。
    非対称性の検証は test_entrainment_ablation.py を参照。

v2.1 追加の初期DNA:
- ENTRAIN_K（引き込み強度係数）
- LAG_WEIGHT（追随整合性の時間遅れ成分の重み）
- ON/OFF_THRESHOLD はスコア式変更に伴い再較正（後述の注を参照）
"""

import math
import random
import subprocess
import json
import urllib.request
import urllib.error
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


# 言語化に使う Claude のモデル名（ANTHROPIC_API_KEY があるときだけ使う）
CLAUDE_MODEL = "claude-sonnet-5-5"


# ==========================================
# L1: 身体層
# ==========================================

class L1Body:
    """身体プリミティブとエネルギー管理"""
    
    def __init__(self):
        # 位置・方向
        self.position = [0, 0]
        self.direction = 'N'  # N, E, S, W
        
        # 身体状態
        self.energy = 1.0
        self.fatigue = 0.0
        self.damage = 0.0
        
        # 所持
        self.holding = None
        self.battery = self.BATTERY_FULL   # v2.11: 持っているバッテリー（補給できる回数）
        
        # 引き込みゲイン（v2.1: L5主導層による追随変調）
        # 1.0=非追随。主導層に引き込まれると上昇し、身体動員
        # （エネルギー消費・疲労蓄積の増幅）として現れる
        self.gain = 1.0
        
        # 感覚バッファ（最新の知覚）
        self.sense_buffer = {}
    
    def move_forward(self, world) -> bool:
        """前進"""
        dx, dy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[self.direction]
        new_pos = [self.position[0] + dx, self.position[1] + dy]
        
        # 壁チェック
        if world.get_cell(new_pos[0], new_pos[1]) == 'wall':
            return False
        
        self.position = new_pos
        self._consume_energy(0.02)
        return True
    
    def turn_left(self):
        """左回転"""
        dirs = ['N', 'W', 'S', 'E']
        self.direction = dirs[(dirs.index(self.direction) + 1) % 4]
        self._consume_energy(0.005)
    
    def turn_right(self):
        """右回転"""
        dirs = ['N', 'E', 'S', 'W']
        self.direction = dirs[(dirs.index(self.direction) + 1) % 4]
        self._consume_energy(0.005)
    
    def grab(self, obj):
        """掴む"""
        self.holding = obj
        self._consume_energy(0.01)
    
    def release(self):
        """離す"""
        released = self.holding
        self.holding = None
        self._consume_energy(0.01)
        return released
    
    def look(self, world, me=None) -> Dict:
        """周囲を見る（感覚入力）

        v2.8: 見える範囲にほかの本体がいれば、その名前と持っている物も見える（'other'）。
        """
        visible = {}
        x, y = self.position
        
        # 周囲8方向 + 前方3マス
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                nx, ny = x + dx, y + dy
                cell = world.get_cell(nx, ny)
                obj = world.get_object(nx, ny)
                visible[(nx, ny)] = {'cell': cell, 'object': obj,
                                     'other': world.get_body_at(nx, ny, me)}
        
        # 前方を遠くまで見る
        fdx, fdy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[self.direction]
        for dist in range(1, 5):
            fx, fy = x + fdx * dist, y + fdy * dist
            cell = world.get_cell(fx, fy)
            if cell == 'wall':
                break
            obj = world.get_object(fx, fy)
            visible[(fx, fy)] = {'cell': cell, 'object': obj,
                                 'other': world.get_body_at(fx, fy, me)}
        
        self.sense_buffer = visible
        self._consume_energy(0.005)
        return visible
    
    def _consume_energy(self, amount: float):
        """エネルギー消費
        
        v2.1: 引き込みゲインを適用。主導層に引き込まれた身体は
        動員状態となり、エネルギー消費・疲労蓄積が増幅される。
        これによりL1の活動量（状態変化量）が実際に上昇する。
        """
        amount = amount * self.gain
        self.energy = max(0, self.energy - amount)
        self.fatigue = min(1.0, self.fatigue + amount * 0.3)
    
    # v2.11 追加の初期DNA（仮の値）
    REST_ENERGY = 0.0      # 休んだときに戻るエネルギー（v2.10 までは 0.05。v2.11 では、休んでも戻らない）
    REST_FATIGUE = 0.03    # 休んだときに減る疲労（v2.10 までと同じ）
    BATTERY_FULL = 3       # 持っているバッテリーで補給できる回数（1日分）
    CHARGE_AMOUNT = 0.5    # 1回の補給で戻るエネルギー

    def rest(self):
        """休む。疲労が減る（v2.10 までは、エネルギーも戻った）"""
        self.energy = min(1.0, self.energy + self.REST_ENERGY)
        self.fatigue = max(0, self.fatigue - self.REST_FATIGUE)

    def charge(self) -> bool:
        """v2.11: 持っているバッテリーから補給する。残りが無ければ、何も起きない"""
        if self.battery <= 0:
            return False
        self.battery -= 1
        self.energy = min(1.0, self.energy + self.CHARGE_AMOUNT)
        return True
    
    def get_state(self) -> Dict:
        return {
            'position': self.position.copy(),
            'direction': self.direction,
            'energy': self.energy,
            'fatigue': self.fatigue,
            'damage': self.damage,
            'holding': self.holding
        }


# ==========================================
# L2: クオリア層
# ==========================================

class L2Qualia:
    """クオリア（感情的評価）"""

    # v2.10 追加の初期DNA
    FEEL_DULL = True     # L1 の疲労を、だるさとして受ける（False で v2.9 と同じ。だるさは 0 のまま）
    
    def __init__(self, color_preference=None):
        # 基本2軸（Russell円環モデル）
        self.valence = 0.0   # 快-不快 (-1 to 1)
        self.arousal = 0.0   # 覚醒-沈静 (-1 to 1)
        
        # 個別クオリア（基本軸から派生 or 直接設定）
        self.qualia = {
            'fear': 0.0,       # 恐怖
            'desire': 0.0,     # 欲求
            'surprise': 0.0,   # 驚き
            'curiosity': 0.5,  # 好奇心
            'urgency': 0.0,    # 緊急度
            'anger': 0.0,      # 怒り（新規）
            'sadness': 0.0,    # 悲しみ（新規）
            'joy': 0.0,        # 喜び（新規）
            'disgust': 0.0,    # 嫌悪（新規）
            'dullness': 0.0,   # v2.10: だるさ（L1 の疲労を受ける口）
        }
        
        # 減衰率
        self.decay = {
            'fear': 0.9,
            'desire': 0.95,
            'surprise': 0.7,
            'curiosity': 0.98,
            'urgency': 0.95,
            'anger': 0.85,     # 怒りは比較的早く収まる
            'sadness': 0.92,   # 悲しみはゆっくり消える
            'joy': 0.9,        # 喜びも比較的早く消える
            'disgust': 0.8,    # 嫌悪は早く消える
            'dullness': 1.0,   # v2.10: だるさは自分では消えない（毎ステップ、L1 の疲労から受け直す）
        }
        
        # 感情の原因（言語）- 感情より早く忘れる
        self.causes = {
            'fear': None,
            'anger': None,
            'sadness': None,
            'joy': None,
            'disgust': None,
            'surprise': None,
            'urgency': None,
        }
        
        # 原因の残存強度（1.0=鮮明、0.0=忘れた）
        self.cause_strength = {k: 0.0 for k in self.causes}
        
        # 原因の減衰率（感情より速く忘れる）
        self.cause_decay = {
            'fear': 0.7,
            'anger': 0.5,    # 怒りの原因は特に早く忘れる
            'sadness': 0.75,
            'joy': 0.8,
            'disgust': 0.6,
            'surprise': 0.5,
            'urgency': 0.7,
        }
        
        # 色の好み（DNA由来）
        self.color_preference = color_preference or {
            'red': 0.5, 'blue': 0.5, 'yellow': 0.5, 'green': 0.5
        }
        
        # 変調値（経験から）
        self.modulation = {
            'fear_weight': 1.0,
            'safe_preference': 0.0,
            'energy_caution': 0.0
        }
        
        # 引き込みゲイン（v2.1: L5主導層による追随変調）
        # 主導層に引き込まれると上昇し、情動応答の感度が増幅される
        self.gain = 1.0
    
    def apply_modulation(self, mod: Dict):
        """変調値を適用"""
        self.modulation = mod.copy()
    
    def update_from_body(self, l1_state: Dict):
        """L1身体状態からクオリア更新
        
        v2.1: 引き込みゲインを増分に適用（追随時は情動応答が増幅）
        """
        energy = l1_state['energy']
        fatigue = l1_state['fatigue']
        damage = l1_state['damage']
        g = self.gain
        
        # v2.10: 疲労を、だるさとして受ける（たまった量を、そのまま感じる）
        if self.FEEL_DULL:
            self.qualia['dullness'] = max(0.0, min(1.0, fatigue))

        # エネルギー低下 → 不快 + 沈静 + urgency
        if energy < 0.3:
            self.valence -= 0.1 * g
            self.arousal -= 0.05 * g
            self.qualia['urgency'] = min(1.0, self.qualia['urgency'] + 0.2 * g)
            self.set_cause('urgency', "エネルギーが少ない")     # v2.12: 切迫の原因を覚える
        
        # 疲労 → 不快 + 沈静
        if fatigue > 0.5:
            self.valence -= 0.05 * fatigue * g
            self.arousal -= 0.05 * fatigue * g
        
        # ダメージ → fear + 不快
        if damage > 0:
            self.qualia['fear'] = min(1.0, self.qualia['fear'] + damage * 0.5 * g)
            self.valence -= damage * 0.3 * g
        
        # 範囲制限
        self.valence = max(-1, min(1, self.valence))
        self.arousal = max(-1, min(1, self.arousal))
    
    def update_from_prediction_error(self, errors: List[Dict]):
        """L3予測誤差からクオリア更新
        
        v2.1: 引き込みゲインを誤差強度に適用
        """
        for error in errors:
            error_type = error.get('type', '')
            magnitude = min(1.0, error.get('magnitude', 0.5) * self.gain)
            
            if error_type == 'new_object':
                self.qualia['surprise'] = min(1.0, self.qualia['surprise'] + magnitude * 0.5)
                self.qualia['curiosity'] = min(1.0, self.qualia['curiosity'] + magnitude * 0.3)
                self.arousal += magnitude * 0.2
            
            if error_type == 'danger':
                self.qualia['fear'] = min(1.0, self.qualia['fear'] + magnitude * 0.3)
                self.valence -= magnitude * 0.2
                self.arousal += magnitude * 0.3
            
            if error_type == 'goal_found':
                self.qualia['desire'] = min(1.0, self.qualia['desire'] + magnitude * 0.5)
                self.valence += magnitude * 0.3

            if error_type == 'object_gone':
                # v2.8: あるはずの物が無い。驚きと、あてが外れた不快（仮の値）
                self.qualia['surprise'] = min(1.0, self.qualia['surprise'] + magnitude * 0.5)
                self.valence -= magnitude * 0.2
                self.arousal += magnitude * 0.2
                self.set_cause('surprise', "あるはずの物が無かった")

            if error_type == 'other_down':
                # v2.9: 倒れている相手を見た。驚きと不快（仮の値）
                self.qualia['surprise'] = min(1.0, self.qualia['surprise'] + magnitude * 0.5)
                self.valence -= magnitude * 0.3
                self.arousal += magnitude * 0.3
                self.set_cause('surprise', f"{error.get('other', {}).get('name', '相手')}が倒れていた")

            if error_type in ('other_seen', 'other_changed'):
                # v2.8: ほかの本体を初めて見た／持っている物が変わっていた（新しい物を見つけたときと同じ応じ方）
                self.qualia['surprise'] = min(1.0, self.qualia['surprise'] + magnitude * 0.5)
                self.qualia['curiosity'] = min(1.0, self.qualia['curiosity'] + magnitude * 0.3)
                self.arousal += magnitude * 0.2

        self.valence = max(-1, min(1, self.valence))
        self.arousal = max(-1, min(1, self.arousal))
    
    def update_in_danger_zone(self, in_danger: bool):
        """危険ゾーン内での更新
        
        v2.1: 引き込みゲインを増分に適用
        """
        if in_danger:
            self.qualia['fear'] = min(1.0, self.qualia['fear'] + 0.15 * self.gain)
            self.arousal = min(1.0, self.arousal + 0.1 * self.gain)
        else:
            self.qualia['fear'] = max(0, self.qualia['fear'] - 0.05)
    
    def decay_qualia(self):
        """クオリアの自然減衰"""
        for key in self.qualia:
            self.qualia[key] *= self.decay.get(key, 0.95)
        
        # 基本軸も中央に戻る
        self.valence *= 0.98
        self.arousal *= 0.95
        
        # 原因も減衰（感情より速く忘れる）
        for key in self.cause_strength:
            self.cause_strength[key] *= self.cause_decay.get(key, 0.7)
            if self.cause_strength[key] < 0.1:
                self.causes[key] = None  # 完全に忘れた
                self.cause_strength[key] = 0.0
    
    def set_cause(self, emotion: str, cause: str):
        """感情の原因を記録"""
        if emotion in self.causes:
            self.causes[emotion] = cause
            self.cause_strength[emotion] = 1.0
    
    def get_cause(self, emotion: str):
        """感情の原因を返す（忘れてたらNone）"""
        if self.cause_strength.get(emotion, 0) > 0.1:
            return self.causes.get(emotion)
        return None
    
    def get_color_desire(self, color: str) -> float:
        """色への欲求度"""
        return self.color_preference.get(color, 0.5)
    
    def get_state(self) -> Dict:
        return {
            'valence': self.valence,
            'arousal': self.arousal,
            'qualia': self.qualia.copy(),
            'color_preference': self.color_preference.copy()
        }


# ==========================================
# L3: 予測・構造化層
# ==========================================

class L3Prediction:
    """予測と誤差検出"""

    # v2.8 追加の初期DNA（仮の値）
    NOTICE_GONE = True             # 覚えている場所に物が無ければ、誤差にする
    GONE_MAGNITUDE = 0.8           # その誤差の大きさ（新しい物を見つけたときと同じ）
    OTHER_SEEN_MAGNITUDE = 0.8     # ほかの本体を初めて見たとき
    OTHER_CHANGED_MAGNITUDE = 0.5  # ほかの本体の持っている物が変わっていたとき
    OTHER_DOWN_MAGNITUDE = 1.0     # v2.9: ほかの本体が倒れているのを見たとき

    def __init__(self):
        self.predictions = {}  # 予測した内容
        self.errors = []       # 今ステップの予測誤差
        
        # 引き込みゲイン（v2.1: L5主導層による追随変調）
        # 主導層に引き込まれると上昇し、予測誤差の検出感度が増幅される
        self.gain = 1.0
    
    def predict(self, l4_memory) -> Dict:
        """L4記憶に基づいて予測"""
        # 既知のマップから次に見えるものを予測
        self.predictions = l4_memory.internal_map.copy()
        return self.predictions
    
    def compare_with_reality(self, sense_data: Dict, l4_memory) -> List[Dict]:
        """感覚データと予測を比較、誤差を検出
        
        v2.1: 引き込みゲインを誤差強度に適用（追随時は誤差検出感度が増幅）
        """
        self.errors = []
        g = self.gain
        
        for pos, data in sense_data.items():
            predicted = self.predictions.get(pos, 'unknown')
            actual_cell = data['cell']
            actual_obj = data['object']
            
            # 新しいオブジェクト発見
            if actual_obj and pos not in l4_memory.found_objects:
                error = {
                    'type': 'new_object',
                    'pos': pos,
                    'object': actual_obj,
                    'magnitude': min(1.0, 0.8 * g)
                }
                
                # 危険ゾーン内のオブジェクト
                if actual_cell == 'danger':
                    error['type'] = 'danger'
                    error['magnitude'] = min(1.0, 1.0 * g)
                
                # ゴール発見
                if actual_obj.get('name') == 'goal':
                    error['type'] = 'goal_found'
                
                self.errors.append(error)
            
            # 未知のセルを発見
            if predicted == 'unknown' and actual_cell != 'unknown':
                if actual_cell == 'danger':
                    self.errors.append({
                        'type': 'danger',
                        'pos': pos,
                        'magnitude': min(1.0, 0.6 * g)
                    })

            # v2.8: あるはずの物が無い
            if self.NOTICE_GONE and not actual_obj and pos in l4_memory.found_objects:
                self.errors.append({
                    'type': 'object_gone',
                    'pos': pos,
                    'gone': dict(l4_memory.found_objects[pos]),
                    'magnitude': min(1.0, self.GONE_MAGNITUDE * g)
                })

            # v2.8: ほかの本体
            other = data.get('other')
            if other:
                known = l4_memory.others.get(other['name'])
                if known is None:
                    self.errors.append({
                        'type': 'other_seen', 'pos': pos, 'other': dict(other),
                        'magnitude': min(1.0, self.OTHER_SEEN_MAGNITUDE * g)
                    })
                elif known.get('holding') != other.get('holding'):
                    self.errors.append({
                        'type': 'other_changed', 'pos': pos, 'other': dict(other),
                        'before': known.get('holding'),
                        'magnitude': min(1.0, self.OTHER_CHANGED_MAGNITUDE * g)
                    })
                # v2.9: 倒れているのを、初めて見た
                if other.get('down') and not (known or {}).get('down'):
                    self.errors.append({
                        'type': 'other_down', 'pos': pos, 'other': dict(other),
                        'magnitude': min(1.0, self.OTHER_DOWN_MAGNITUDE * g)
                    })

        return self.errors
    
    def get_state(self) -> Dict:
        return {
            'predictions_count': len(self.predictions),
            'errors': self.errors.copy()
        }


# ==========================================
# L4: 記憶層
# ==========================================

class L4Memory:
    RECENT_KEEP = 6      # v2.12: 少し前のことを、何ステップ分覚えているか（仮の値）

    """記憶（内部マップ、発見物、ラベル辞書、長期記憶）"""
    
    LTM_FILE = "hida_ltm.json"
    MOD_FILE = "hida_modulation.json"

    def __init__(self, memory_dir=None):
        # v2.8: 本体ごとの記憶の置き場。渡されたときは、眠るときにだけ書く
        self.memory_dir = memory_dir
        self.ltm_path = os.path.join(memory_dir, "ltm.json") if memory_dir else self.LTM_FILE
        self.mod_path = os.path.join(memory_dir, "modulation.json") if memory_dir else self.MOD_FILE
        self.sleeping = False       # 眠っているあいだだけ True（置き場があるとき、書くのはこのあいだだけ）
        self.others = {}            # v2.8: ほかの本体。名前 -> {'pos': 最後に見た位置, 'holding': 持っていた物}
        self.day = []               # v2.8: 起きているあいだの出来事 [(結果, [(場面, やり方), ...])]。眠るときに振り返る
        self.manners = {}           # v2.9: 教えられたこと。{場面: {やり方: [値, 回数]}}
        self.carry_to = {}          # v2.9: 教えられた、運ぶ先。{相手の名前: マス}
        self.recent = []            # v2.12: 少し前のこと（新しい方から RECENT_KEEP 個）。古い順に並ぶ
        self.seen_today = set()     # v2.17: きょう見かけた相手
        self.meet = {}              # v2.17: 相手ごとの、見かけた日の割合（眠るたびに直す。0〜1）
        self.seen_last = {}         # v2.17: 前の日に見かけたか

        self.internal_map = {}      # (x,y) -> cell_type
        self.found_objects = {}     # (x,y) -> object_info
        self.visited = set()        # 訪れた場所
        
        # 短期記憶（今回のセッション）
        self.stm = []
        
        # 長期記憶（永続化）
        self.ltm = self._load_ltm()
        
        # 記憶活性化カウンタ（v2.0: L5の主導・追随モデルで使用）
        # 増加トリガー: 新規発見、記憶照合、長期記憶参照、感情原因想起など
        self.activation_count = 0
        
        # 引き込みゲイン（v2.1: L5主導層による追随変調）
        # 主導層に引き込まれると上昇し、記憶活性化の感度が増幅される
        self.gain = 1.0
        
        # 感情ラベル辞書（L2の数値 → 言葉）
        self.emotion_labels = {
            'ワクワク': {'valence': (0.3, 1.0), 'arousal': (0.5, 1.0)},
            'リラックス': {'valence': (0.2, 1.0), 'arousal': (-1.0, -0.3)},
            'イライラ': {'valence': (-1.0, -0.3), 'arousal': (0.3, 1.0)},
            'へとへと': {'valence': (-0.5, 0.0), 'arousal': (-1.0, -0.5)},
            '怖い': {'fear': (0.5, 1.0)},
            '欲しい': {'desire': (0.6, 1.0)},
            '驚いた': {'surprise': (0.5, 1.0)},
            '急がなきゃ': {'urgency': (0.6, 1.0)},
        }
        
        # 経験から学んだ傾向（長期記憶から構築）
        self.learned_tendencies = self._build_tendencies()
        
        # 変調値（数値のみ、テキストなし）
        self.modulation = self._load_modulation()
        self._update_modulation()
    
    def _load_modulation(self) -> Dict:
        """変調値をファイルから読み込む"""
        try:
            with open(self.mod_path, 'r', encoding='utf-8') as f:
                mod = json.load(f)
                print(f"  [Mod] 変調値を読み込み: fear={mod.get('fear_weight', 1.0):.2f}, safe={mod.get('safe_preference', 0.0):.2f}")
                return mod
        except FileNotFoundError:
            return {
                'fear_weight': 1.0,      # 恐怖感度（1.0=標準）
                'safe_preference': 0.0,  # 安全志向（0.0=なし）
                'energy_caution': 0.0,   # エネルギー慎重さ
                'experience_count': 0,   # 経験回数
                'last_danger_count': 0,  # 前回処理済みのdanger回数
                'last_safe_count': 0,    # 前回処理済みのsafe成功回数
                'last_red_count': 0,     # 前回処理済みのred成功回数
            }
        except:
            return {
                'fear_weight': 1.0, 'safe_preference': 0.0, 'energy_caution': 0.0,
                'experience_count': 0, 'last_danger_count': 0, 'last_safe_count': 0, 'last_red_count': 0
            }
    
    def _save_modulation(self):
        """変調値をファイルに保存（置き場があるときは、眠っているあいだだけ）"""
        if self.memory_dir and not self.sleeping:
            return
        try:
            with open(self.mod_path, 'w', encoding='utf-8') as f:
                json.dump(self.modulation, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  [Mod] 保存エラー: {e}")
    
    def _update_modulation(self):
        """経験から変調値を更新（数値のみ）
        
        修正版: 忘却が正しく機能するよう、
        「保存値に忘却適用 → 新規経験分だけ加算」方式に変更。
        旧方式はLTM全件から毎回再計算していたため、
        忘却が打ち消されていた。
        """
        t = self.learned_tendencies
        old_mod = self.modulation.copy()
        
        # 経験回数
        self.modulation['experience_count'] = t['total_sessions']
        
        # --- fear_weight ---
        # 1. まず忘却を適用（保存値に対して）
        if self.modulation['fear_weight'] > 1.0:
            self.modulation['fear_weight'] *= 0.95  # 毎セッション5%減衰
            if self.modulation['fear_weight'] < 1.0:
                self.modulation['fear_weight'] = 1.0
        
        # 2. 新規のdanger経験分だけ加算
        last_count = self.modulation.get('last_danger_count', 0)
        new_dangers = t['danger_encounters'] - last_count
        if new_dangers > 0:
            self.modulation['fear_weight'] += new_dangers * 0.1
            self.modulation['last_danger_count'] = t['danger_encounters']
        
        # --- safe_preference ---
        # 1. まず忘却を適用
        if self.modulation['safe_preference'] > 0.0:
            self.modulation['safe_preference'] *= 0.98  # 毎セッション2%減衰
            if self.modulation['safe_preference'] < 0.01:
                self.modulation['safe_preference'] = 0.0
        
        # 2. 新規のsafe成功分だけ加算
        last_safe = self.modulation.get('last_safe_count', 0)
        last_red = self.modulation.get('last_red_count', 0)
        new_safe = t['success_with_safe'] - last_safe
        new_red = t['success_with_red'] - last_red
        if new_safe > 0:
            self.modulation['safe_preference'] += new_safe * 0.05  # 安全成功1回あたり+0.05
        if new_red > 0:
            self.modulation['safe_preference'] = max(0.0, self.modulation['safe_preference'] - new_red * 0.02)
        self.modulation['safe_preference'] = min(0.5, self.modulation['safe_preference'])  # 上限0.5
        self.modulation['last_safe_count'] = t['success_with_safe']
        self.modulation['last_red_count'] = t['success_with_red']
        
        # --- energy_caution ---
        # 忘却適用
        if self.modulation['energy_caution'] > 0.0:
            self.modulation['energy_caution'] *= 0.95
            if self.modulation['energy_caution'] < 0.01:
                self.modulation['energy_caution'] = 0.0
        
        # エネルギー切れ経験 → 加算
        if t['avg_final_energy'] < 0.3:
            self.modulation['energy_caution'] += (0.3 - t['avg_final_energy']) * 0.3
            self.modulation['energy_caution'] = min(0.6, self.modulation['energy_caution'])
        
        # 変化があれば保存
        if self.modulation != old_mod:
            self._save_modulation()
            fear_before = old_mod.get('fear_weight', 1.0)
            fear_after = self.modulation['fear_weight']
            safe_before = old_mod.get('safe_preference', 0.0)
            safe_after = self.modulation['safe_preference']
            print(f"  [Mod] 変調値更新: fear={fear_before:.2f}→{fear_after:.2f}, safe={safe_before:.2f}→{safe_after:.2f}")
    
    def get_modulation(self) -> Dict:
        """変調値を返す"""
        return self.modulation.copy()
    
    def _load_ltm(self) -> List[Dict]:
        """長期記憶をファイルから読み込む"""
        try:
            with open(self.ltm_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                print(f"  [LTM] {len(data)}件の記憶を読み込み")
                return data
        except FileNotFoundError:
            print(f"  [LTM] 新規（記憶なし）")
            return []
        except Exception as e:
            print(f"  [LTM] 読み込みエラー: {e}")
            return []
    
    def _save_ltm(self):
        """長期記憶をファイルに保存（置き場があるときは、眠っているあいだだけ）"""
        if self.memory_dir and not self.sleeping:
            return
        try:
            with open(self.ltm_path, 'w', encoding='utf-8') as f:
                json.dump(self.ltm, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  [LTM] 保存エラー: {e}")
    
    def _build_tendencies(self) -> Dict:
        """長期記憶から傾向を構築"""
        tendencies = {
            'danger_pain': 0,          # 痛い経験の回数
            'danger_fatigue': 0,       # 疲労経験の回数
            'danger_encounters': 0,    # 危険に遭遇した回数（互換用）
            'danger_fear_total': 0.0,  # 危険時のfear合計
            'success_with_red': 0,     # 赤で成功した回数
            'success_with_safe': 0,    # 安全色で成功した回数
            'total_sessions': 0,       # 総セッション数
            'avg_final_energy': 0.5,   # 平均最終エネルギー
        }
        
        if not self.ltm:
            return tendencies
        
        for memory in self.ltm:
            event = memory.get('event', '')
            qualia = memory.get('qualia', {})
            
            # 痛み経験
            if 'danger_pain' in event:
                tendencies['danger_pain'] += 1
                tendencies['danger_encounters'] += 1
                tendencies['danger_fear_total'] += qualia.get('fear', 0)
            
            # 疲労経験
            if 'danger_fatigue' in event:
                tendencies['danger_fatigue'] += 1
            
            # goal_reached_with_XXX を解析
            if 'goal_reached_with_red' in event:
                tendencies['success_with_red'] += 1
            elif 'goal_reached_with_green' in event or 'goal_reached_with_blue' in event:
                tendencies['success_with_safe'] += 1
            
            if memory.get('is_session_end'):
                tendencies['total_sessions'] += 1
                energy = memory.get('energy', 0.5)
                # 移動平均
                tendencies['avg_final_energy'] = (
                    tendencies['avg_final_energy'] * 0.7 + 
                    energy * 0.3
                )
        
        return tendencies
    
    def remember_consciously(self, event: str, l1_state: Dict, l2_state: Dict, 
                             is_session_end: bool = False):
        """意識的に記憶する（L5がONの時だけ呼ばれる）"""
        memory = {
            'timestamp': self._get_timestamp(),
            'event': event,
            'position': l1_state.get('position'),
            'energy': l1_state.get('energy'),
            'qualia': {
                'fear': l2_state.get('qualia', {}).get('fear', 0),
                'desire': l2_state.get('qualia', {}).get('desire', 0),
                'urgency': l2_state.get('qualia', {}).get('urgency', 0),
                'valence': l2_state.get('valence', 0),
                'arousal': l2_state.get('arousal', 0),
            },
            'emotion_label': self.get_emotion_label(l2_state),
            'is_session_end': is_session_end
        }
        
        # 短期記憶に追加
        self.stm.append(memory)
        
        # 重要なイベントは長期記憶にも
        if self._is_significant(event, memory):
            self.ltm.append(memory)
            self._save_ltm()
            print(f"  [LTM] 記憶保存: {event}")
    
    def _is_significant(self, event: str, memory: Dict) -> bool:
        """重要なイベントかどうか"""
        # 重要イベント
        significant_events = ['grabbed', 'goal_reached', 'danger', 'exhausted', 'timeout']
        if any(e in event for e in significant_events):
            return True
        
        # 強い感情
        qualia = memory.get('qualia', {})
        if qualia.get('fear', 0) > 0.5:
            return True
        if qualia.get('urgency', 0) > 0.7:
            return True
        
        # セッション終了
        if memory.get('is_session_end'):
            return True
        
        return False
    
    def _get_timestamp(self) -> str:
        import datetime
        return datetime.datetime.now().isoformat()
    
    def get_fear_modifier(self) -> float:
        """過去の経験からfear修正値を返す"""
        if self.learned_tendencies['danger_encounters'] == 0:
            return 0.0
        
        # 危険経験が多いほどfearが上がりやすい
        avg_fear = (self.learned_tendencies['danger_fear_total'] / 
                   self.learned_tendencies['danger_encounters'])
        return avg_fear * 0.2  # 20%の影響
    
    def get_personality_description(self) -> str:
        """性格の説明を返す"""
        t = self.learned_tendencies
        
        if t['total_sessions'] == 0:
            return "まだ経験が少ない新人"
        
        descriptions = []
        
        # 危険への態度
        if t['danger_encounters'] > 3 and t['danger_fear_total'] > 2:
            descriptions.append("慎重派")
        elif t['success_with_red'] > t['success_with_safe']:
            descriptions.append("冒険好き")
        
        # エネルギー管理
        if t['avg_final_energy'] > 0.5:
            descriptions.append("余裕を持って行動")
        elif t['avg_final_energy'] < 0.2:
            descriptions.append("限界まで頑張る")
        
        return "、".join(descriptions) if descriptions else "バランス型"
    
    def update_from_sense(self, sense_data: Dict):
        """感覚データから記憶更新
        
        v2.0: activation_count増加ルール（初期DNA）
        - 新規セル発見: +1（新しい記憶形成）
        - 新規オブジェクト発見: +1
        - 既知オブジェクトの再観測: +0.3（パターン照合）
        """
        for pos, data in sense_data.items():
            # 新規発見か既知かでactivation増加（新規の方が強く発火）
            if pos not in self.internal_map:
                self.activation_count += 1 * self.gain  # 新規セル
            self.internal_map[pos] = data['cell']
            if data['object']:
                if pos not in self.found_objects:
                    self.activation_count += 1 * self.gain  # 新規オブジェクト発見
                else:
                    # 既知オブジェクトの再観測も弱く活性化（パターン照合）
                    self.activation_count += 0.3 * self.gain
                self.found_objects[pos] = data['object']
            # v2.8: ほかの本体。最後に見た位置と、持っていた物を覚える
            other = data.get('other')
            if other:
                if other['name'] not in self.others:
                    self.activation_count += 1 * self.gain
                else:
                    self.activation_count += 0.3 * self.gain
                self.seen_today.add(other['name'])          # v2.17
                self.others[other['name']] = {'pos': pos, 'holding': other.get('holding'),
                                              'down': bool(other.get('down')),          # v2.9
                                              'asleep': bool(other.get('asleep'))}      # v2.9

    def update_from_errors(self, errors: List[Dict], qualia_intensity: float):
        """予測誤差から記憶更新（クオリア強度で重み付け）
        
        v2.0: activation_count増加ルール（初期DNA）
        - 予測誤差由来の記憶更新: +1 + qualia_intensity
          （強い感情を伴う記憶ほど活性化が強い、論文§5.5.2と整合）
        """
        for error in errors:
            pos = error.get('pos')
            if error.get('type') == 'object_gone':
                # v2.8: あるはずの物が無かった。その物の記憶を消す
                if pos in self.found_objects:
                    del self.found_objects[pos]
                self.activation_count += (1 + qualia_intensity) * self.gain
                continue
            if pos and error.get('object'):
                # クオリア強度が高いほど記憶に残りやすい
                self.found_objects[pos] = {
                    **error['object'],
                    'memory_strength': qualia_intensity
                }
                # 予測誤差由来の記憶更新は強く活性化
                self.activation_count += (1 + qualia_intensity) * self.gain
    
    def mark_visited(self, pos: Tuple[int, int]):
        """訪問記録
        
        v2.0: activation_count増加ルール（初期DNA）
        - 新規訪問: +0.5（空間記憶の形成）
        """
        # 既訪問か新規訪問かで活性化
        if pos not in self.visited:
            self.activation_count += 0.5 * self.gain
        self.visited.add(pos)
    
    def remove_object(self, pos: Tuple[int, int]):
        """オブジェクト削除（取得時）"""
        if pos in self.found_objects:
            del self.found_objects[pos]
    
    def get_emotion_label(self, l2_state: Dict) -> str:
        """L2状態から最も近い感情ラベルを返す"""
        best_label = None
        best_score = -1
        
        for label, conditions in self.emotion_labels.items():
            score = 0
            match = True
            
            for key, (low, high) in conditions.items():
                if key in ['valence', 'arousal']:
                    value = l2_state.get(key, 0)
                else:
                    value = l2_state.get('qualia', {}).get(key, 0)
                
                if low <= value <= high:
                    score += 1
                else:
                    match = False
                    break
            
            if match and score > best_score:
                best_score = score
                best_label = label
        
        return best_label or '普通'
    
    def get_state(self) -> Dict:
        return {
            'map_size': len(self.internal_map),
            'objects_found': len(self.found_objects),
            'visited_count': len(self.visited),
            'found_objects': dict(self.found_objects)
        }


# ==========================================
# 第5層: 同期状態（L1〜L4 の主導・追随の同期を記述する。処理層ではない）
# ==========================================

class SyncState:
    """同期状態の判定と記述（自認、言語化の入口）

    v2.3: 危険に関わる不快は強さで数え、いつもの水準に含めない（慣れない）。
    v2.2: 主導層を「いつもの水準からの盛り上がり」で決める。L1 は主導しない。
    クラス名は v2.1 まで L5Consciousness だった。
    
    v2.0: 主導・追随モデル
    
    第5層は独立した実体ではなく、L1〜L4の状態が主導・追随関係を通じて
    一定以上に同期したとき、その同期状態を記述するための操作的概念。
    
    同期状態は以下の二軸で記述される:
    - sync_score (強度): leader_strength × follower_coherence
    - sync_type (主導タイプ): {'L2', 'L3', 'L4', None}（v2.2: L1 は主導しない）
    """
    
    # ==========================================
    # 初期DNA設定（2026年5月21日決定）
    # ==========================================
    # 以下の値はHIDA v2.0コードの「生まれながらの値」(初期DNA)である。
    # 論文§2.3.2の「DNA初期値＋学習値」の枠組みに従い、これらは初期値であり、
    # 環境適応や検証実験を通じて更新されることが想定されている。
    #
    # 「DNA初期値はどう更新されるべきか」「値を変えると挙動はどう変わるか」は
    # 今後の研究対象であり、コミュニティ検証に開かれている。
    #
    # 関連: L4活動量の増加ルール（L4Memoryクラスを参照）も同様に初期DNAである。
    # ==========================================
    
    EMA_ALPHA = 0.35         # EMA平滑化係数
    ON_THRESHOLD = 0.30      # 同期ON判定（v2.2で決め直し。v2.1 は 0.08）
    OFF_THRESHOLD = 0.19     # 同期OFF判定（ヒステリシス。ON の 0.625 倍。v2.1 は 0.05）

    # v2.2 追加の初期DNA（仮の値）
    PEAK_INIT = {'L1': 0.05, 'L2': 0.30, 'L3': 0.30, 'L4': 0.30}  # 各層の最大値の初期値
    PEAK_DECAY = 0.995            # 最大値が1ステップごとに下がる割合
    BASE_ALPHA = 0.2              # 「いつもの水準」の移動平均の係数
    PROMINENCE_THRESHOLD = 0.30   # 盛り上がりの主導判定の閾値（v2.1 の LEADER_THRESHOLD = 0.3 に代わる）
    LEADER_CANDIDATES = ('L2', 'L3', 'L4')   # L1 は主導しない

    # v2.3 追加の初期DNA（仮の値）
    THREAT_KEYS = ('fear',)          # 危険に関わる不快として扱うクオリア
    DANGER_BY_LEVEL = True           # 危険に関わる不快は、変化ではなく強さで数える
    DANGER_NO_HABITUATION = True     # 危険に関わる不快は「いつもの水準」に含めない
    # v2.5: 危険の分は、L2 自身の最大値ではなく決まった目盛りで揃える（False で v2.4 までの揃え方）
    DANGER_FIXED_SCALE = True
    # v2.6: 体の切迫も、恐怖と同じく強さで数える（慣れない・決まった目盛り）。False で v2.5 と同じ
    BODY_KEYS = ('urgency',)
    BODY_BY_LEVEL = True
    # v2.10: だるさ。DULL_MOVES が False のあいだは、主導の数え方に入れない（v2.9 と同じ動きになる）。
    # True にすると、体の切迫と同じく、強さで数える
    DULL_KEYS = ('dullness',)
    DULL_MOVES = True      # v2.11: だるさを行動に効かせる（v2.10 では False）
    
    # v2.1 追加の初期DNA
    ENTRAIN_K = 0.5          # 引き込み強度係数: 追随層ゲイン = 1 + K × 主導強度
    LAG_WEIGHT = 0.5         # 追随整合性における時間遅れ成分の重み
    
    # 注意（v2.2）:
    # 揃えた活動量は v2.1 の活動量より値が大きく、0.08/0.05 のままだと
    # ほぼ常時ONになる。v2.1 のときと同じ基準（地図あり・物ありのシナリオで、
    # 引き込みありの同期ON頻度を前の版と同程度＝約15% に保つ）で 0.30/0.19 とした。
    #
    # 注意（v2.1 までの経緯）:
    # v2.1ではsync_scoreの式が幾何平均 sqrt(主導強度 × 追随整合性) に変更された
    # （v2.0の式は約分により追随層平均と恒等だった。モジュールdocstring参照）。
    # 幾何平均はv2.0の値域よりスコアが大きく出るため、ON/OFF閾値を
    # 0.03/0.02 から 0.08/0.05 に再較正している。較正基準は「v2.0と同等の
    # 同期ON頻度を同一シナリオで維持すること」とした。
    # 論文§4.3記述の 0.55/0.50 は、より大きな変化量スケールを前提とした
    # 概念値である。正規化定数と閾値の整合的な調整は、コミュニティ検証に
    # 開かれている。
    
    def __init__(self, threshold=None):
        # threshold は ON_THRESHOLD として扱う（後方互換）
        # Noneの場合はクラス定数を使用
        if threshold is not None:
            self.ON_THRESHOLD = threshold
            self.OFF_THRESHOLD = max(0.0, threshold - 0.05)
        
        # 同期状態
        self.sync_on = False
        self.sync_level = 0.0     # = sync_score（強度の軸）後方互換のため両方の名前を提供
        self.sync_score = 0.0     # 強度の軸（v2.0）
        self.sync_type = None     # 主導タイプ（v2.0新規）: 'L1'/'L2'/'L3'/'L4'/None
        
        # v2.1: 構成要素の独立観測（予測11の検証用）
        self.leader_strength = 0.0   # 主導強度
        self.sync_coherence = 0.0    # 追随整合性（同時＋時間遅れ合成）
        self.last_activities = {}    # 直近の各層活動量（外部観測用）
        
        # v2.1: 引き込みゲイン（次ステップで各層に適用される）
        self.entrain_gain = {'L1': 1.0, 'L2': 1.0, 'L3': 1.0, 'L4': 1.0}
        
        # v2.1: 時間遅れ応答の測定用
        self._prev_activities = {'L1': 0.0, 'L2': 0.0, 'L3': 0.0, 'L4': 0.0}
        self._prev_leader = None
        self._prev_leader_strength = 0.0
        
        # EMA平滑化
        self._ema = 0.0
        
        # 前ステップの状態保持（活動量＝変化量の計算用）
        self._prev = {
            'l1_energy': 1.0,
            'l1_fatigue': 0.0,
            'l2_valence': 0.0,
            'l2_arousal': 0.0,
            'l2_qualia': {},
            'l3_error_count': 0,
            'l4_found_count': 0,
        }
        
        # v2.2: 活動量を揃えるための各層の最大値と、いつもの水準
        self._peak = dict(self.PEAK_INIT)
        self._base = {k: 0.0 for k in self.PEAK_INIT}
        self.last_prominence = {k: 0.0 for k in self.PEAK_INIT}  # 直近の盛り上がり（外部観測用）
        self.last_raw = {}                                       # 揃える前の活動量（外部観測用）
        self._first = True
        # v2.3: L2 の活動量のうち、危険に関わる不快の分
        self.last_danger = 0.0      # 揃える前
        self._danger_norm = 0.0     # 揃えたあと
        # v2.6: 強さで数えた分のうち、恐怖（THREAT_KEYS）が占める割合。残りは体の切迫
        self.last_threat_share = 1.0
        self.last_dull_share = 0.0     # v2.11: 強さで数えた分のうち、だるさの割合
        
        # 状態パッケージ（self_recognizeで使用）
        self.state_package = {}
    
    @staticmethod
    def _clip01(x: float) -> float:
        if x < 0.0: return 0.0
        if x > 1.0: return 1.0
        return float(x)
    
    def _measure_activity(self, l1, l2, l3, l4) -> Dict[str, float]:
        """各層の活動量を「前ステップからの変化量」として測定し、層ごとに 0〜1 に揃える
        
        論文§4.3.2に基づく。活動量は「状態の大きさ」ではなく
        「その層が今、同期信号を出しているか」を表す量。
        
        v2.2: 変化量を求めたあと、その層自身がこれまでに出した最大値で割る。
        層ごとの目盛りの違いを消すためである。揃える前の値は last_raw に残す。
        """
        if self._first:
            # v2.2: 「前ステップ」の身体状態を、開始時点の実際の値で始める
            self._prev['l1_energy'] = l1.energy
            self._prev['l1_fatigue'] = l1.fatigue
            self._first = False
        
        # L1: 身体状態の変化量
        l1_change = abs(l1.energy - self._prev['l1_energy']) + \
                    abs(l1.fatigue - self._prev['l1_fatigue'])
        l1_act = self._clip01(l1_change / 1.0)
        
        # L2: 価値変化量（valence/arousal/qualiaの変動）
        # v2.3: 危険に関わる不快（THREAT_KEYS）は、変化ではなく今の強さを数える
        danger = 0.0
        if self.DANGER_BY_LEVEL:
            l2_change = abs(l2.valence - self._prev['l2_valence']) + \
                        abs(l2.arousal - self._prev['l2_arousal'])
            threat_part = 0.0
            dull_part = 0.0
            for k in l2.qualia:
                if k in self.THREAT_KEYS:
                    level = abs(l2.qualia.get(k, 0))
                    l2_change += level
                    danger += level
                    threat_part += level
                elif self.BODY_BY_LEVEL and k in self.BODY_KEYS:
                    # v2.6: 体の切迫も、今の強さを数える
                    level = abs(l2.qualia.get(k, 0))
                    l2_change += level
                    danger += level
                elif k in self.DULL_KEYS:
                    # v2.10: だるさ。DULL_MOVES のときだけ、体の切迫と同じく強さで数える
                    if self.DULL_MOVES:
                        level = abs(l2.qualia.get(k, 0))
                        l2_change += level
                        danger += level
                        dull_part += level
                else:
                    l2_change += abs(l2.qualia.get(k, 0) - self._prev['l2_qualia'].get(k, 0))
            self.last_threat_share = (threat_part / danger) if danger > 0 else 1.0
            self.last_dull_share = (dull_part / danger) if danger > 0 else 0.0
        else:
            # v2.2 の数え方（すべて変化で数える）
            l2_change = abs(l2.valence - self._prev['l2_valence']) + \
                        abs(l2.arousal - self._prev['l2_arousal']) + \
                        sum(abs(l2.qualia.get(k, 0) - self._prev['l2_qualia'].get(k, 0))
                            for k in l2.qualia if k not in self.DULL_KEYS or self.DULL_MOVES)
        l2_act = self._clip01(l2_change / 3.0)
        self.last_danger = min(self._clip01(danger / 3.0), l2_act)   # 揃える前
        
        # L3: 予測誤差の強度合計
        # 注: l3.errorsは毎ステップ更新されるリストなので、件数差分ではなく
        # 強度合計を使う（GPTの指摘による修正）
        l3_magnitude_sum = sum(e.get('magnitude', 0.0) for e in l3.errors) if l3.errors else 0.0
        l3_act = self._clip01(l3_magnitude_sum / 3.0)
        
        # L4: 記憶活性化の増分（GPT指摘による修正）
        # L4Memoryのactivation_countは、新規発見・記憶照合・再観測などで増加する
        # 注: 理論上のL4活動量はさらに長期記憶参照・自己履歴参照・感情原因想起を含む
        l4_current_count = l4.activation_count if hasattr(l4, 'activation_count') else 0
        l4_change = max(0, l4_current_count - self._prev['l4_found_count'])
        l4_act = self._clip01(l4_change / 3.0)
        
        raw = {'L1': l1_act, 'L2': l2_act, 'L3': l3_act, 'L4': l4_act}
        self.last_raw = dict(raw)
        
        # v2.2: 層ごとに、自分の最大値で割って揃える
        norm = {}
        for k, v in raw.items():
            if k == 'L2' and self.DANGER_FIXED_SCALE:
                # v2.5: 危険の分は、L2 の最大値ではなく決まった目盛り（PEAK_INIT）で揃える。
                # 強い出来事のあとでも、危険が小さく見えないようにする。
                # L2 の最大値は、危険以外の分だけで追う。
                other = max(0.0, v - self.last_danger)
                self._peak[k] = max(self._peak[k] * self.PEAK_DECAY, other, self.PEAK_INIT[k])
                danger_part = self.last_danger / self.PEAK_INIT[k]
                norm[k] = self._clip01(other / self._peak[k] + danger_part)
                self._danger_norm = min(norm[k], danger_part)
                continue
            self._peak[k] = max(self._peak[k] * self.PEAK_DECAY, v, self.PEAK_INIT[k])
            norm[k] = v / self._peak[k]
        if not self.DANGER_FIXED_SCALE:
            self._danger_norm = self.last_danger / self._peak['L2']
        return norm
    
    def _detect_leader(self, activities: Dict[str, float]) -> Tuple[Optional[str], float]:
        """主導層の特定: いつもの水準からの盛り上がりが閾値以上で最大の層（v2.2）
        
        盛り上がり = 揃えた活動量 − その層の直近の平均。
        候補は L2・L3・L4。L1 は主導しない。
        主導強度は、その盛り上がりの大きさ。
        （v2.1 までは「活動量が閾値以上で最大の層」だった。）
        """
        prominence = {k: activities[k] - self._base[k] for k in activities}
        self.last_prominence = dict(prominence)
        for k, v in activities.items():
            self._base[k] = (1 - self.BASE_ALPHA) * self._base[k] + self.BASE_ALPHA * v
        # v2.3: 危険に関わる不快は「いつもの水準」に含めない（慣れない）
        if self.DANGER_NO_HABITUATION:
            self._base['L2'] = max(0.0, self._base['L2'] - self.BASE_ALPHA * self._danger_norm)
        
        candidates = {k: v for k, v in prominence.items()
                      if k in self.LEADER_CANDIDATES and v >= self.PROMINENCE_THRESHOLD}
        
        if not candidates:
            return None, 0.0  # 同期信号なし
        
        leader = max(candidates, key=candidates.get)
        return leader, self._clip01(candidates[leader])
    
    def _measure_follower_coherence(self, activities: Dict[str, float],
                                     leader: str, leader_strength: float) -> float:
        """追随整合性の評価（v2.1: 同時応答＋時間遅れ応答の合成）
        
        論文§4.3.4の「将来拡張」を実装したもの。
        
        v2.0からの変更点:
        
        1. 同時応答成分を主導強度で正規化しない。
           v2.0の clip01(follower_mean / leader_strength) は、主導層が
           常に最大活動量であるため恒等的に follower_mean / leader_strength
           となり、sync_score = leader_strength × coherence の積において
           leader_strength が約分されていた。v2.1では追随層の活動量平均を
           絶対量のまま用いる。
        
        2. 時間遅れ応答（lagged response）を導入。
           前ステップの主導層の信号に対して、その追随層が今ステップで
           どれだけ活動を上昇させたかを測定する。引き込み機構
           （ENTRAIN_K, 各層のgain）の導入により、この応答には
           「主導→追随」の因果チャネルが力学として実在する。
           「たまたま同時に活発」と「主導に引き込まれた」の区別は
           この成分が担う。
        
        coherence = (1 - LAG_WEIGHT) × 同時応答 + LAG_WEIGHT × 時間遅れ応答
        """
        # --- 成分1: 同時応答（絶対量。主導強度で正規化しない） ---
        follower_mean = sum(v for k, v in activities.items() if k != leader) / 3.0
        
        # --- 成分2: 時間遅れ応答 ---
        # 前ステップに主導信号があった場合のみ測定可能
        if self._prev_leader is not None and self._prev_leader_strength > 0:
            prev_followers = [k for k in activities if k != self._prev_leader]
            rise = sum(max(0.0, activities[k] - self._prev_activities.get(k, 0.0))
                       for k in prev_followers) / 3.0
            # 前ステップの主導信号の強さに対する応答比
            lag_response = self._clip01(rise / self._prev_leader_strength)
            coherence = (1.0 - self.LAG_WEIGHT) * follower_mean + \
                        self.LAG_WEIGHT * lag_response
        else:
            # 前ステップに主導信号なし → 同時応答のみで評価
            coherence = follower_mean
        
        return self._clip01(coherence)
    
    def _update_prev(self, l1, l2, l3, l4):
        """次ステップ用の状態保存"""
        self._prev['l1_energy'] = l1.energy
        self._prev['l1_fatigue'] = l1.fatigue
        self._prev['l2_valence'] = l2.valence
        self._prev['l2_arousal'] = l2.arousal
        self._prev['l2_qualia'] = dict(l2.qualia)
        # L3はerrorsをmagnitude合計で評価するため、件数の保存は不要だが互換性のため残す
        self._prev['l3_error_count'] = len(l3.errors) if l3.errors else 0
        # L4はactivation_countで評価
        self._prev['l4_found_count'] = l4.activation_count if hasattr(l4, 'activation_count') else 0
    
    def check_sync(self, l1: L1Body, l2: L2Qualia, l3: L3Prediction, l4: L4Memory) -> bool:
        """第5層の同期判定（v2.1: 主導・追随モデル＋引き込み）
        
        論文§4.3.7の統合関数のv2.1版。
        
        v2.0からの変更点:
        - raw_sync = sqrt(leader_strength × follower_coherence)（幾何平均）
          v2.0の積は約分により追随層平均と恒等だったため、主導強度と
          追随整合性の両方が独立に寄与する形へ変更。幾何平均は
          「どちらか一方だけ高くてもスコアは上がらない」性質を持ち、
          「主導層の暴走だけでは同期にならない」という§4.3.5の意図を保持する。
        - 判定後、次ステップの引き込みゲインを計算する。
          主導層は追随層の更新ゲインを 1 + ENTRAIN_K × 主導強度 に引き上げる。
          これにより非対称性（主導→追随の時間的因果）が力学として実在する。
        """
        # Step 1: 各層の活動量を測定（変化量として）
        activities = self._measure_activity(l1, l2, l3, l4)
        self.last_activities = dict(activities)  # 外部観測用（v2.1）
        
        # Step 2: 主導層の特定
        leader, leader_strength = self._detect_leader(activities)
        
        if leader is None:
            # 同期信号なし → 第5層の同期は成立しない
            raw_sync = 0.0
            self.sync_type = None
            self.leader_strength = 0.0
            self.sync_coherence = 0.0
        else:
            # Step 3: 追随整合性の評価（同時＋時間遅れ）
            follower_coherence = self._measure_follower_coherence(
                activities, leader, leader_strength
            )
            
            # Step 4: 同期スコアの算出（v2.1: 幾何平均）
            raw_sync = math.sqrt(leader_strength * follower_coherence)
            self.sync_type = leader
            self.leader_strength = leader_strength
            self.sync_coherence = follower_coherence
        
        # Step 5: EMA平滑化とヒステリシス
        self._ema = (1 - self.EMA_ALPHA) * self._ema + self.EMA_ALPHA * raw_sync
        self.sync_score = self._ema
        self.sync_level = self._ema  # 後方互換
        
        if not self.sync_on:
            self.sync_on = (self._ema >= self.ON_THRESHOLD)
        else:
            self.sync_on = (self._ema >= self.OFF_THRESHOLD)
        
        # Step 6: 引き込みゲインの計算（v2.1: 次ステップの力学に作用）
        # 主導層が存在するとき、追随層の更新ゲインを引き上げる。
        # 主導層自身のゲインは1.0（自分で自分を引き込まない）。
        self.entrain_gain = {'L1': 1.0, 'L2': 1.0, 'L3': 1.0, 'L4': 1.0}
        if leader is not None:
            boost = 1.0 + self.ENTRAIN_K * leader_strength
            for k in self.entrain_gain:
                if k != leader:
                    self.entrain_gain[k] = boost
        
        # Step 7: 次ステップ用の状態保存
        self._prev_activities = dict(activities)
        self._prev_leader = leader
        self._prev_leader_strength = leader_strength if leader is not None else 0.0
        self._update_prev(l1, l2, l3, l4)
        
        return self.sync_on
    
    def self_recognize(self, l1: L1Body, l2: L2Qualia, l3: L3Prediction, l4: L4Memory) -> Dict:
        """L1〜L4の状態を自認してパッケージ化"""
        l2_state = l2.get_state()
        emotion_label = l4.get_emotion_label(l2_state)
        
        self.state_package = {
            # L1: 身体
            'body': {
                'energy': l1.energy,
                'fatigue': l1.fatigue,
                'position': l1.position,
                'holding': l1.holding
            },
            # L2: クオリア
            'qualia': {
                'valence': l2.valence,
                'arousal': l2.arousal,
                'fear': l2.qualia['fear'],
                'desire': l2.qualia['desire'],
                'urgency': l2.qualia['urgency'],
                'anger': l2.qualia['anger'],
                'sadness': l2.qualia['sadness'],
                'joy': l2.qualia['joy'],
                'disgust': l2.qualia['disgust'],
                # 感情の原因（忘れてたらNone）
                'fear_cause': l2.get_cause('fear'),
                'anger_cause': l2.get_cause('anger'),
                'sadness_cause': l2.get_cause('sadness'),
                'joy_cause': l2.get_cause('joy'),
            },
            # L3: 予測誤差
            'prediction': {
                'errors_count': len(l3.errors),
                'recent_errors': l3.errors[-3:] if l3.errors else []
            },
            # L4: 記憶
            'memory': {
                'objects_found': list(l4.found_objects.keys()),
                'visited_count': len(l4.visited)
            },
            # 第5層: 同期状態（v2.0: sync_typeを追加）
            'sync_state': {
                'sync_on': self.sync_on,
                'sync_level': self.sync_level,    # 後方互換（= sync_score）
                'sync_score': self.sync_score,    # 強度の軸（v2.0）
                'sync_type': self.sync_type,      # 主導タイプの軸（v2.0）
            }
        }
        
        return self.state_package
    
    def format_for_llm(self, action: str, decision_details: Dict = None, modulation: Dict = None) -> str:
        """LLM用のプロンプト生成"""
        pkg = self.state_package
        
        # 変調値から経験レベルを表現
        exp_count = modulation.get('experience_count', 0) if modulation else 0
        fear_weight = modulation.get('fear_weight', 1.0) if modulation else 1.0
        safe_pref = modulation.get('safe_preference', 0.0) if modulation else 0.0
        
        prompt = f"""あなたはHIDAという探索ロボットです。
今の状態を1人称で短く語ってください（2-3文で）。

【経験】
- これまでの探索回数: {exp_count}回
- 恐怖への感度: {fear_weight:.2f}（1.0が標準、高いほど怖がり）
- 安全志向度: {safe_pref:.2f}（0.0が標準、高いほど安全重視）

【身体状態】
- エネルギー: {pkg['body']['energy']:.0%}
- 疲労度: {pkg['body']['fatigue']:.0%}
- 持っているもの: {pkg['body']['holding'] or 'なし'}

【感情状態】
- 快-不快: {pkg['qualia']['valence']:.2f}
- 覚醒度: {pkg['qualia']['arousal']:.2f}
- 恐怖: {pkg['qualia']['fear']:.0%}
- 欲求: {pkg['qualia']['desire']:.0%}
- 緊急度: {pkg['qualia']['urgency']:.0%}
- 怒り: {pkg['qualia']['anger']:.0%}
- 悲しみ: {pkg['qualia']['sadness']:.0%}
- 喜び: {pkg['qualia']['joy']:.0%}
- 嫌悪: {pkg['qualia']['disgust']:.0%}

【感情の原因】（覚えていれば）
- 恐怖の原因: {pkg['qualia'].get('fear_cause') or '不明'}
- 怒りの原因: {pkg['qualia'].get('anger_cause') or '不明'}
- 悲しみの原因: {pkg['qualia'].get('sadness_cause') or '不明'}
- 喜びの原因: {pkg['qualia'].get('joy_cause') or '不明'}

【認識】
- 発見したもの: {len(pkg['memory']['objects_found'])}個
- 探索した場所: {pkg['memory']['visited_count']}箇所

【今の行動】
{action}
"""
        
        if decision_details:
            prompt += f"""
【行動の内部計算】
{json.dumps(decision_details, ensure_ascii=False, indent=2)}
"""
        
        prompt += """
数値をそのまま言うのではなく、感覚として表現してください："""
        
        return prompt
    
    def get_state(self) -> Dict:
        return {
            'sync_on': self.sync_on,
            'sync_level': self.sync_level,   # 後方互換
            'sync_score': self.sync_score,   # v2.0
            'sync_type': self.sync_type,     # v2.0
            'state_package': self.state_package
        }


class SyncStateOn(SyncState):
    """同期ONのあいだ、全体として同期しやすくする版（試作・未検証）
    
    考え方:
      同期ONのときは、その事象について意識的になっている。
      一度ONになると、事象が続いているあいだは全体として同期しやすい。
      主導層が続きやすくなるのではない。主導層は入れ替わってよい。
    
    実装（同期ONのあいだだけ）:
      1. 引き込みを強める（ENTRAIN_K を ON_K_MULT 倍）。
      2. 主導になる敷居を下げる（ON_PROMINENCE_THRESHOLD）。
    何も起きなくなれば活動量が下がり、同期は自然に切れる。
    
    今のグリッド環境では事象が1〜数ステップで終わるので、効果は小さい
    （on_feedback_probe.py）。長く続く事象がある環境で確かめてから扱いを決める。
    使うとき: agent.l5 = SyncStateOn()
    """
    ON_K_MULT = 2.0
    ON_PROMINENCE_THRESHOLD = 0.20
    
    def _detect_leader(self, activities):
        normal = self.PROMINENCE_THRESHOLD
        if self.sync_on:          # 前ステップの判定結果
            self.PROMINENCE_THRESHOLD = self.ON_PROMINENCE_THRESHOLD
        try:
            return super()._detect_leader(activities)
        finally:
            self.PROMINENCE_THRESHOLD = normal
    
    def check_sync(self, l1, l2, l3, l4):
        result = super().check_sync(l1, l2, l3, l4)
        if self.sync_on and self.sync_type is not None:
            boost = 1.0 + self.ENTRAIN_K * self.ON_K_MULT * self.leader_strength
            for k in self.entrain_gain:
                if k != self.sync_type:
                    self.entrain_gain[k] = boost
        return result


class SyncStateGraded(SyncState):
    """主導と同期を、あり／なしで切らずに強さのまま見る版（v2.3 で追加。試作）

    既定の SyncState は、盛り上がりが 0.30 以上の層だけを主導層とし、
    届かなければ「主導なし」とする。ここでは、盛り上がりが少しでもあれば
    （MIN_PROMINENCE より大きければ）、いちばん盛り上がった層を主導層とし、
    盛り上がりの大きさをそのまま主導の強さにする。弱い主導は、同期スコアも小さくなる。

    同期スコアは sync_level_name() で段階の名前にして読む。
    フェーズ17（hida_phase17/）の「強さのまま見る版」と同じ決め方。
    HIDA は既定では SyncState を使う。使うとき: agent.l5 = SyncStateGraded()
    """
    MIN_PROMINENCE = 0.02

    def _detect_leader(self, activities):
        prominence = {k: activities[k] - self._base[k] for k in activities}
        self.last_prominence = dict(prominence)
        for k, v in activities.items():
            self._base[k] = (1 - self.BASE_ALPHA) * self._base[k] + self.BASE_ALPHA * v
        # 危険に関わる不快は「いつもの水準」に含めない（慣れない）
        if self.DANGER_NO_HABITUATION:
            self._base['L2'] = max(0.0, self._base['L2'] - self.BASE_ALPHA * self._danger_norm)
        candidates = {k: v for k, v in prominence.items()
                      if k in self.LEADER_CANDIDATES and v > self.MIN_PROMINENCE}
        if not candidates:
            return None, 0.0
        leader = max(candidates, key=candidates.get)
        return leader, self._clip01(candidates[leader])


# 同期の強さの段階（仮の値。フェーズ17と同じ区切り）
SYNC_LEVELS = ((0.30, "はっきり"), (0.15, "弱い"), (0.05, "かすか"), (0.0, "なし"))
FOCUS_WINDOW = 5   # 集中を見る幅（直近のステップ数。仮の値）


def sync_level_name(score: float, on: bool = False) -> str:
    """同期スコアを段階の名前にする。同期ONのあいだは「はっきり」とする。

    同期ONは、一度入ると OFF の閾値を下回るまで続く。そのあいだは、
    スコアが 0.30 を少し下回っていても「はっきり」と呼ぶ。
    """
    if on:
        return "はっきり"
    for limit, name in SYNC_LEVELS:
        if score >= limit:
            return name
    return "なし"


def focus_of(records: List[Dict], i: int) -> Tuple[Optional[str], float, float]:
    """直近 FOCUS_WINDOW ステップで、主導の強さが1つの層に偏っている度合い（集中）。

    records は、各ステップの {'leader': 主導層または None, 'strength': 主導の強さ} の並び。
    返り値: (いちばん多い層, その層が占める割合, 期間中の主導の強さの平均)
    割合が 1.0 なら1つの層だけが主導していた。3層で等分なら 0.33。
    """
    window = records[max(0, i - FOCUS_WINDOW + 1): i + 1]
    total = {}
    for r in window:
        if r['leader']:
            total[r['leader']] = total.get(r['leader'], 0.0) + r['strength']
    s = sum(total.values())
    if s <= 0:
        return None, 0.0, 0.0
    top = max(total, key=total.get)
    return top, total[top] / s, s / len(window)


# ==========================================
# LLM連携
# ==========================================

class LLMVerbalizer:
    """LLM言語化（ollama / Claude）"""
    
    def __init__(self, prefer_claude=True):
        self.prefer_claude = prefer_claude
    
    def verbalize(self, prompt: str) -> Tuple[str, str]:
        """プロンプトを言語化"""
        if self.prefer_claude:
            result = self._ask_claude(prompt)
            if result:
                return result, "claude"
        
        result = self._ask_ollama(prompt)
        if result:
            return result, "ollama"
        
        return "(LLM未接続)", "none"
    
    def _ask_ollama(self, prompt: str, model="gemma3:4b") -> Optional[str]:
        try:
            result = subprocess.run(
                ["ollama", "run", model, prompt],
                capture_output=True,
                text=True,
                timeout=60,
                encoding='utf-8',
                errors='replace'
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        return None
    
    def _ask_claude(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get('ANTHROPIC_API_KEY', '')
        if not api_key:
            return None
        
        data = json.dumps({
            "model": CLAUDE_MODEL,
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}]
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01"
            }
        )
        
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result['content'][0]['text']
        except:
            return None


# ==========================================
# NPC（他のエージェント）
# ==========================================

class NPC:
    """他のエージェント（邪魔する存在）"""
    
    def __init__(self, name: str, position: List[int]):
        self.name = name
        self.position = position.copy()
        self.holding = None
    
    def step(self, world):
        """ランダムに動く"""
        directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]
        random.shuffle(directions)
        
        for dx, dy in directions:
            nx, ny = self.position[0] + dx, self.position[1] + dy
            cell = world.get_cell(nx, ny)
            if cell not in ['wall', 'danger']:
                self.position = [nx, ny]
                break
    
    def get_position(self) -> tuple:
        return tuple(self.position)


# ==========================================
# World（環境）
# ==========================================

class World:
    """グリッドワールド環境"""
    
    def __init__(self, size=10):
        self.size = size
        self.grid = [['empty' for _ in range(size)] for _ in range(size)]
        self.objects = {}
        self.npcs = []  # 他のエージェント
        self.bodies = []            # v2.8: この世界にいる本体（HIDA）
        self.manual_npcs = False    # v2.8: True なら、ボブを動かすのは外から（本体が何体かいるとき）

    def add_body(self, body):
        """v2.8: 本体を世界に置く"""
        self.bodies.append(body)

    def get_body_at(self, x, y, me=None) -> Optional[Dict]:
        """v2.8: そのマスにいる本体の、名前と持っている物。me（L1）自身は除く。いなければ None

        v2.9: 倒れているか（down）、眠っているか（asleep）も見える。担がれている本体は、マスを占めない。
        """
        for body in self.bodies:
            if body.l1 is me:
                continue
            if getattr(body, 'carried_by', None) is not None:
                continue
            if body.l1.position[0] == x and body.l1.position[1] == y:
                held = body.l1.holding
                return {'name': body.name, 'holding': held.get('color') if held else None,
                        'down': bool(getattr(body, 'down', False)),
                        'asleep': bool(getattr(body, 'asleep', False))}
        return None

    def get_body(self, name):
        """v2.9: 名前から本体を返す"""
        for body in self.bodies:
            if body.name == name:
                return body
        return None
    
    def add_npc(self, npc: NPC):
        self.npcs.append(npc)
    
    def get_npc_at(self, x, y) -> Optional[NPC]:
        """指定位置のNPCを取得"""
        for npc in self.npcs:
            if npc.position[0] == x and npc.position[1] == y:
                return npc
        return None
    
    def step_npcs(self):
        """全NPCを動かす"""
        for npc in self.npcs:
            npc.step(self)
    
    def add_wall(self, x, y):
        if 0 <= x < self.size and 0 <= y < self.size:
            self.grid[y][x] = 'wall'
    
    def add_danger(self, x, y):
        if 0 <= x < self.size and 0 <= y < self.size:
            self.grid[y][x] = 'danger'
    
    def add_object(self, name, x, y, color=None, rotten=False):
        self.objects[(x, y)] = {'name': name, 'color': color, 'rotten': rotten}
    
    def get_cell(self, x, y) -> str:
        if 0 <= x < self.size and 0 <= y < self.size:
            return self.grid[y][x]
        return 'wall'
    
    def get_object(self, x, y) -> Optional[Dict]:
        return self.objects.get((x, y))
    
    def remove_object(self, x, y):
        if (x, y) in self.objects:
            del self.objects[(x, y)]
    
    def display(self, hida_pos=None, hida_dir=None):
        dir_chars = {'N': '^', 'S': 'v', 'E': '>', 'W': '<'}
        print("\n=== World ===")
        for y in range(self.size):
            row = ""
            for x in range(self.size):
                if hida_pos and hida_pos[0] == x and hida_pos[1] == y:
                    row += f"[{dir_chars.get(hida_dir, '?')}]"
                elif self.get_npc_at(x, y):
                    row += "[N]"  # NPC
                elif (x, y) in self.objects:
                    obj = self.objects[(x, y)]
                    if obj['color']:
                        row += f"[{obj['color'][0]}]"
                    else:
                        row += "[G]"
                elif self.grid[y][x] == 'wall':
                    row += "[#]"
                elif self.grid[y][x] == 'danger':
                    row += "[!]"
                else:
                    row += "[ ]"
            print(row)


# ==========================================
# HIDA統合クラス
# ==========================================

class HIDA:
    """5層統合エージェント"""
    
    # v2.4 追加の初期DNA（仮の値）
    MODE_FROM_LEADER = True      # 主導の判定を行動に返す（False で v2.3 と同じ）
    CAUTION_ROUTE = True         # 用心があると、危険マスを避ける道を選ぶ
    CAUTION_CHOICE = False       # 用心があると、危険ゾーンの中の物を選びにくくする（試作）
    CAUTION_DECAY = 0.7          # 用心が次のステップに残る割合
    CAUTION_MIN = 0.05           # 用心がこれ以下なら、動き方は変えない
    ROUTE_DANGER_WEIGHT = 10.0   # 用心 1.0 のとき、危険マス1つを何マス分の遠回りと釣り合わせるか
    CHOICE_WEIGHT = 5.0          # 用心 1.0 のとき、危険ゾーンの中の物から引く点数
    
    # v2.5 追加の初期DNA（仮の値）
    ANTICIPATE = True            # 危険ゾーンに入る前に、危険を見込む
    ANTICIPATE_HORIZON = 4       # 何歩先までの危険を見込むか
    ANTICIPATE_FEAR = 0.6        # すぐ次のマスが危険のときに出る恐怖の強さ
    
    # v2.6 追加の初期DNA（仮の値）
    REST = True                  # 休みたさがあると、休む
    REST_AT = 0.30               # 休みたさがこれ以上なら、休む
    REST_DECAY = 0.7             # 休みたさが次のステップに残る割合
    
    # v2.7 追加の初期DNA（仮の値）
    LEARN_WAYS = True            # やり方を記憶から選び、経験で覚える（False で v2.6 と同じ）
    TEACH_WAYS = True            # 最初の記憶として、v2.6 までの決まりを入れておく
    WAYS = ('まっすぐ', '避ける', '休む')
    WAY_ALPHA = 0.3              # 覚えるときに、値を結果へ寄せる割合
    TAUGHT_VALUE = 0.5           # 教えるときの値
    UNMET_VALUE = 0.5            # 目的を果たせなかったとき（ゴールに着けなかったとき）の不快
    TRY_BELOW = 0.5              # 覚えているやり方の値がどれもこれ未満なら、まだ試していないやり方を試す

    # v2.8 追加の初期DNA
    LEARN_AT_SLEEP = False       # True: 帰る場所を持つ本体は、やり方の値を眠ってから直す（試して、既定にしなかった）
    REVIEW_WAY_HOME = False      # 帰り道を、1回の出来事として振り返るか（試して、やめた。CHANGELOG 参照）
    KEEP_SCALE = True            # 層ごとの活動量の目盛り（その層がこれまでに出した最大値）を、眠っても持ち越す

    # v2.9 追加の初期DNA（仮の値）
    DULL_MOVES = True            # v2.10: だるさを行動に効かせるか（v2.11 では True。set_split_body で揃えて切り替える）

    # v2.11 追加の初期DNA（仮の値）
    SPLIT_BODY = True            # エネルギー（腹が減る）と疲労（疲れる）を分ける。False で v2.10 と同じ
    EAT_AT = 0.30                # 補給したさがこれ以上なら、補給する（休みたさの REST_AT と同じ値）

    # v2.17 追加の初期DNA（仮の値）
    NOTICE_MISSING = True        # いつも見かける知り合いを見かけなかったら、気づいて探しに行く。False で v2.16 と同じ
    MEET_ALPHA = 0.3             # 見かけた日の割合を、眠るたびに寄せる割合
    MEET_USUAL = 0.5             # これ以上なら「いつも見かけている」とする
    MISSING_SURPRISE = 0.3       # 見かけなかったと気づいたときに上がる驚き
    MISSING_VALENCE = 0.2        # そのとき下がる快・不快

    # v2.16 追加の初期DNA
    FEEL_BY_SITUATION = True     # やり方の評価で見る困りごとを、その場面の感じだけにする。False で v2.15 と同じ
    SITUATION_FEEL = {'休みたさ': ('dullness',), '用心': ('fear',)}

    # v2.15 追加の初期DNA（仮の値）
    JUDGE_BY_CHANGE = True       # やり方を、取ってから良くなったかで評価し、本体が自分で区切る。False で v2.14 と同じ
    WORSE_BY = 0.10              # 選んだときより、困りごとの強さがこれ以上増えたら、効いていないとして区切る
    BAD_FLOOR = 0.10             # 評価の割り算で、選んだときの強さがこれより小さければ、この値で割る
    # 変わり方で評価する場面（場面の1つ目の言葉）。ここに無い場面は、v2.14 までと同じく、出来事が終わったときの気分で評価する。
    # ('休みたさ', '用心') にすると、危険の場面も変わり方で評価する（試して、既定にしなかった。CHANGELOG 参照）
    CHANGE_FOR = ('休みたさ',)

    # v2.14 追加の初期DNA
    MOOD_DULL = False            # True: 出来事が終わったときの気分に、だるさを入れる（試して、既定にしなかった）

    # v2.12 追加の初期DNA（仮の値）
    CHARGE_SATISFIES = True      # 補給すると、満たされる（快と喜びが上がる）。False で v2.11 と同じ
    CHARGE_VALENCE = 0.2         # 補給したときに上がる快
    CHARGE_JOY = 0.3             # 補給したときに上がる喜び

    @classmethod
    def set_split_body(cls, on):
        """エネルギーと疲労を分けるかを切り替える（すべての本体に効く）。False で v2.10 と同じ動きになる"""
        cls.SPLIT_BODY = bool(on)
        cls.DULL_MOVES = bool(on)
        SyncState.DULL_MOVES = bool(on)
        L1Body.REST_ENERGY = 0.0 if on else 0.05

    @classmethod
    def set_dull_moves(cls, on):
        """だるさを、主導の数え方・休みたさ・記憶の強さに入れるかを切り替える（すべての本体に効く）"""
        cls.DULL_MOVES = bool(on)
        SyncState.DULL_MOVES = bool(on)

    TEACH_MANNERS = True         # 最初の記憶として「塞がれたら回り込む」「倒れている相手は運ぶ」を入れておく
    CARRY_COST = 0.02            # 担いで1歩進むごとに、余分に使うエネルギー（1歩の消費と同じだけ足す）

    def __init__(self, color_preference=None, name="HIDA", memory_dir=None):
        self.name = name             # v2.8: ほかの本体から見える名前
        self.memory_dir = memory_dir # v2.8: 本体ごとの記憶の置き場（None なら v2.7 と同じ）
        if memory_dir:
            os.makedirs(memory_dir, exist_ok=True)
        self.l1 = L1Body()
        self.l2 = L2Qualia(color_preference)
        self.l3 = L3Prediction()
        self.l4 = L4Memory(memory_dir)
        self.l5 = SyncState()  # v2.0: デフォルト閾値を使用（クラス定数）
        self.llm = LLMVerbalizer(prefer_claude=True)
        
        self.step_count = 0
        self.action_history = []
        
        # v2.4: 用心（L2 が危険に関わる不快で主導した強さ。少しずつ消える）
        self.caution = 0.0
        # 観測用の数（動きには使わない）
        self.danger_landings = 0     # 危険マスに踏み込んだ回数
        self.pain_count = 0          # 危険ゾーンで痛みを受けた回数
        self.fatigue_count = 0       # 危険ゾーンで疲労を受けた回数
        self.cautious_moves = 0      # 用心で、v2.3 と違う向きを選んだ回数
        self.anticipation = 0.0      # v2.5: 直近の危険の迫り具合（0〜1）
        self.weariness = 0.0         # v2.6: 休みたさ（v2.11: L2 がだるさで主導した強さ。少しずつ消える）
        self.hunger = 0.0            # v2.11: 補給したさ（L2 が切迫で主導した強さ。少しずつ消える）
        self.charge_count = 0        # 観測用: 補給した回数
        self.station_count = 0       # v2.13 観測用: 充電できる場所で満たした回数
        self.looking_for = None      # v2.17: 探している知り合いの名前
        self.search_stage = 0        # v2.17: 0 = 最後に見た場所へ、1 = 相手の帰る場所へ
        self.noticed_missing = []    # v2.17 観測用: 起きたときに、見かけなかったと気づいた相手
        self.search_steps = 0        # v2.17 観測用: 探しに行くために動いたステップ数
        self.search_result = None    # v2.17 観測用: 'seen'（見かけた）／'gave_up'（いなかった）
        self.rest_count = 0          # 観測用: 休んだ回数
        self.just_left_danger = False  # v2.6: 危険マスに入ってから、出て用心が消えるまで True
        
        # v2.7: やり方の記憶（L4 に持たせる）。{場面: {やり方: [値, 覚えた回数]}}
        self.l4.ways = self.taught_ways() if (self.LEARN_WAYS and self.TEACH_WAYS) else {}
        self.way = None              # いま取っているやり方
        self.way_key = None          # そのやり方を選んだ場面
        self.ahead = False           # この先に危険があるか（場面の見え方）
        self.ways_used = []          # この回に取った（場面, やり方）
        self.way_log = []            # 観測用: 振り返りの記録 [(結果, [(場面, やり方), ...])]
        self.way_start_bad = 0.0     # v2.15: いまのやり方を選んだときの、困りごとの強さ
        self.judged_count = 0        # v2.15 観測用: 自分で区切って評価した回数
        self.gave_up_count = 0       # v2.15 観測用: そのうち、効いていないと気づいて区切った回数

        # v2.8: 帰る場所と眠り
        self.home = None             # 帰る場所（マス）。None なら眠らない
        self.going_home = False      # 終わりの合図を受けて、帰る途中
        self.asleep = False          # 眠っている
        self.slept_last = True       # 前の回は眠って終わったか（起きたときに分かる）
        self.days = 0                # 眠った回数
        self.blocked_count = 0       # 観測用: ほかの本体に進路を塞がれた回数

        # v2.9: 教えられたこと、倒れる、運ぶ
        self.l4.manners = self.taught_manners() if self.TEACH_MANNERS else {}
        self.down = False            # 倒れている（エネルギーが 0 になった）
        self.carrying = None         # 担いでいる本体
        self.carried_by = None       # 自分を担いでいる本体
        self.around_moves = 0        # 観測用: 回り込む向きを取った回数
        self.carried_count = 0       # 観測用: 相手を運んで下ろした回数
        self.dropped = []            # 観測用: 担ぐときに置いた物
        self.last_errors = []        # 観測用: 直近のステップの L3 の誤差
        if memory_dir:
            self.wake()

    # ---- v2.9: 教えられたこと ----

    @classmethod
    def taught_manners(cls) -> Dict:
        """教えるときの最初の記憶（人は避ける、倒れている人は運ぶ）"""
        v = cls.TAUGHT_VALUE
        manners = {'塞がれた': {'回り込む': [v, 1]},
                   '相手が倒れている': {'運ぶ': [v, 1]}}
        if cls.SPLIT_BODY:
            manners['切迫した'] = {'補給する': [v, 1]}     # v2.11: 腹が減ったら、食べる
            manners['充電できる場所にいる'] = {'満たす': [v, 1]}            # v2.13
            if cls.NOTICE_MISSING:
                manners['知り合いを見かけない'] = {'探しに行く': [v, 1]}    # v2.17
            manners['手持ちが空'] = {'充電できる場所へ行く': [v, 1]}        # v2.13
        return manners

    def teach_carry_place(self, name: str, cell):
        """教える: 「name が倒れていたら、ここ（cell）に運ぶんだよ」"""
        self.l4.carry_to[name] = tuple(cell)
    
    def _knows(self, situation: str, way: str) -> bool:
        """その場面で、そのやり方を（良いものとして）覚えているか"""
        entry = self.l4.manners.get(situation, {}).get(way)
        return bool(entry) and entry[0] > 0

    def _around_direction(self, target, default_dir: str, caution: float):
        """回り込む: 進む先のマスにほかの本体が見えていたら、そのマスを通らない道の1歩目の向きを返す

        見えているほかの本体のマスを、通れないものとして道を探す。
        進む先に相手がいないとき、目標のマスに相手がいるとき、道が無いときは None。
        """
        dx, dy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[default_dir]
        ahead = (self.l1.position[0] + dx, self.l1.position[1] + dy)
        seen = {pos for pos, d in self.l1.sense_buffer.items() if d.get('other')}
        if ahead not in seen or tuple(target) in seen:
            return None
        return self._cautious_direction(target, caution, default_dir, blocked=seen, by_lot=True)

    def _adjacent(self, a, b) -> bool:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1

    def _help(self, world, action: str, details: Dict):
        """運ぶ: 倒れている相手を見つけたら、帰る場所まで運んで下ろす。することが無ければ、もとの行動を返す"""
        me = tuple(self.l1.position)
        if self.carrying is not None:
            home = tuple(self.l4.carry_to[self.carrying.name])    # 教えられた、運ぶ先
            if me == home or self._adjacent(me, home):
                if me != home and world.get_body_at(home[0], home[1], self.l1) is None:
                    return 'put_down', {'target': home}
                if me == home:
                    # 相手の帰る場所の上にいる。1歩どいてから下ろす
                    return 'explore', {}
            return 'carry', {'target': home}
        for name, info in self.l4.others.items():
            if not info.get('down') or info.get('asleep'):
                continue
            if name not in self.l4.carry_to:
                continue                  # どこへ運ぶかを教えられていない。運ばない
            body = world.get_body(name)
            pos = tuple(info['pos'])
            if self._adjacent(me, pos):
                # 隣まで来た。そこに倒れているのを確かめてから、担ぐ
                there = world.get_body_at(pos[0], pos[1], self.l1)
                if there and there['name'] == name and there.get('down') and body is not None:
                    return 'pick_up', {'target': pos, 'who': name}
                info['down'] = False      # もう、そこには倒れていなかった
                continue
            return 'go_to_fallen', {'target': pos, 'who': name}
        return action, details

    # ---- v2.8: 眠りと、記憶の置き場 ----

    @staticmethod
    def _key_to_text(key) -> str:
        stronger, here, ahead = key
        return f"{stronger}|{int(bool(here))}|{int(bool(ahead))}"

    @staticmethod
    def _text_to_key(text):
        stronger, here, ahead = text.split('|')
        return (stronger, here == '1', ahead == '1')

    def _path(self, name: str) -> str:
        return os.path.join(self.memory_dir, name)

    def wake(self):
        """起きる。置き場の記憶を読む。前の回が眠らずに終わっていたら、それが分かる"""
        state = {}
        try:
            with open(self._path("state.json"), 'r', encoding='utf-8') as f:
                state = json.load(f)
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"  [眠り] state.json を読めなかった: {e}")
        self.days = state.get('days', 0)
        if state.get('awake'):
            # v2.11: 眠らずに終わった。バッテリーは満たされていない（残りのまま）
            self.l1.battery = int(state.get('battery', self.l1.BATTERY_FULL))
            self.slept_last = False
            print(f"  [眠り] {self.name}: 前の回は眠らずに終わった（その回の経験は残っていない）")
        try:
            with open(self._path("ways.json"), 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.l4.ways = {self._text_to_key(k): {w: list(v) for w, v in ways.items()}
                            for k, ways in data.items()}
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"  [眠り] ways.json を読めなかった: {e}")
        try:
            with open(self._path("map.json"), 'r', encoding='utf-8') as f:
                data = json.load(f)
            for k, cell in data.get('cells', {}).items():
                x, y = k.split(',')
                self.l4.internal_map[(int(x), int(y))] = cell
            for k, obj in data.get('objects', {}).items():
                x, y = k.split(',')
                self.l4.found_objects[(int(x), int(y))] = obj
            for name, cell in data.get('carry_to', {}).items():     # v2.9: 教えられた、運ぶ先
                self.l4.carry_to[name] = tuple(cell)
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"  [眠り] map.json を読めなかった: {e}")
        # v2.9: 教えられたこと
        try:
            with open(self._path("manners.json"), 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.l4.manners = {k: {w: list(v) for w, v in ways.items()} for k, ways in data.items()}
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"  [眠り] manners.json を読めなかった: {e}")
        # v2.11: 前の版で眠った記憶には「切迫したら補給する」が無い。無ければ、いま教える
        if self.SPLIT_BODY and self.TEACH_MANNERS:
            self.l4.manners.setdefault('切迫した', {'補給する': [self.TAUGHT_VALUE, 1]})
            self.l4.manners.setdefault('充電できる場所にいる', {'満たす': [self.TAUGHT_VALUE, 1]})          # v2.13
            if self.NOTICE_MISSING:
                self.l4.manners.setdefault('知り合いを見かけない', {'探しに行く': [self.TAUGHT_VALUE, 1]})   # v2.17
            self.l4.manners.setdefault('手持ちが空', {'充電できる場所へ行く': [self.TAUGHT_VALUE, 1]})      # v2.13
        # 層ごとの活動量の目盛り（その層がこれまでに出した最大値）
        if self.KEEP_SCALE:
            try:
                with open(self._path("sync.json"), 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for k, v in data.get('peak', {}).items():
                    if k in self.l5._peak:
                        self.l5._peak[k] = max(float(v), self.l5.PEAK_INIT[k])
            except FileNotFoundError:
                pass
            except Exception as e:
                print(f"  [眠り] sync.json を読めなかった: {e}")
        # v2.17: 見かけ方の記憶
        try:
            with open(self._path("people.json"), 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.l4.meet = {k: float(v) for k, v in data.get('meet', {}).items()}
            self.l4.seen_last = {k: bool(v) for k, v in data.get('seen_last', {}).items()}
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"  [眠り] people.json を読めなかった: {e}")
        self._notice_missing()
        self._write_state(awake=True)

    def _notice_missing(self):
        """v2.17: いつも見かけている知り合いを、前の日に見かけなかったら、気づく"""
        if not (self.NOTICE_MISSING and self._knows('知り合いを見かけない', '探しに行く')):
            return
        missing = [n for n in self.l4.carry_to
                   if self.l4.meet.get(n, 0.0) >= self.MEET_USUAL and self.l4.seen_last.get(n) is False]
        if not missing:
            return
        missing.sort(key=lambda n: -self.l4.meet.get(n, 0.0))
        self.noticed_missing = list(missing)
        self.looking_for, self.search_stage = missing[0], 0
        self.l2.qualia['surprise'] = min(1.0, self.l2.qualia['surprise'] + self.MISSING_SURPRISE)
        self.l2.valence = max(-1.0, self.l2.valence - self.MISSING_VALENCE)
        self.l2.set_cause('surprise', f"きのう、{missing[0]}を見かけなかった")

    def _search(self, action: str, details: Dict):
        """v2.17: 探している知り合いがいれば、探しに行く行動を返す。なければ、もとの行動を返す"""
        name = self.looking_for
        if name is None:
            return action, details
        if name in self.l4.seen_today:
            self.looking_for, self.search_result = None, 'seen'      # 見かけた
            return action, details
        if not (action == 'explore' or (action.startswith('go_to_') and action != 'go_to_goal')):
            return action, details                                   # 物を持っている、など。そちらが先
        me = tuple(self.l1.position)
        while self.search_stage <= 1:
            if self.search_stage == 0:
                info = self.l4.others.get(name)
                target = tuple(info['pos']) if info else None
            else:
                target = tuple(self.l4.carry_to[name]) if name in self.l4.carry_to else None
            if target is not None and target != me:
                self.search_steps += 1
                return 'search', {'target': target, 'who': name}
            self.search_stage += 1                                   # そこにはいなかった（か、場所を知らない）
        self.looking_for, self.search_result = None, 'gave_up'
        return action, details
    
    def _write_state(self, awake: bool):
        try:
            with open(self._path("state.json"), 'w', encoding='utf-8') as f:
                json.dump({'name': self.name, 'awake': awake, 'days': self.days,
                           'battery': self.l1.battery},
                          f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  [眠り] state.json を書けなかった: {e}")

    def call_home(self):
        """終わりの合図。帰る場所へ向かい、着いたら眠る"""
        if self.home is not None and not self.asleep:
            self.going_home = True

    def sleep(self):
        """眠る。起きているあいだの出来事を振り返って、やり方の値を直し、記憶を置き場に書く"""
        # 帰り道で取ったやり方。REVIEW_WAY_HOME のときだけ、1回の出来事として覚える（既定では覚えない）
        if self.ways_used and self.REVIEW_WAY_HOME:
            self.remember_ways(goal_reached=True)
        self.ways_used = []
        # 振り返り: 起きているあいだの出来事を、起きた順にたどる
        for outcome, used in self.l4.day:
            self._learn_ways(outcome, used)
        self.l4.day = []
        self.days += 1
        self.going_home = False
        self.asleep = True
        self.down = False            # v2.9: 眠ったら、倒れている扱いではなくなる
        self.l1.battery = self.l1.BATTERY_FULL   # v2.11: 眠ると、持っているバッテリーが満たされる
        self.l4.recent = []                      # v2.12: 少し前のことは、眠ると消える
        if self.memory_dir:
            self.l4.sleeping = True
            try:
                with open(self._path("ways.json"), 'w', encoding='utf-8') as f:
                    json.dump({self._key_to_text(k): v for k, v in self.l4.ways.items()},
                              f, ensure_ascii=False, indent=2)
                with open(self._path("sync.json"), 'w', encoding='utf-8') as f:
                    json.dump({'peak': dict(self.l5._peak)}, f, ensure_ascii=False, indent=2)
                with open(self._path("manners.json"), 'w', encoding='utf-8') as f:
                    json.dump(self.l4.manners, f, ensure_ascii=False, indent=2)
                with open(self._path("map.json"), 'w', encoding='utf-8') as f:
                    json.dump({'cells': {f"{x},{y}": c for (x, y), c in self.l4.internal_map.items()},
                               'objects': {f"{x},{y}": o for (x, y), o in self.l4.found_objects.items()},
                               'carry_to': {n: list(c) for n, c in self.l4.carry_to.items()}},
                              f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"  [眠り] 記憶を書けなかった: {e}")
            # v2.17: 見かけ方の記憶。知り合いごとに、きょう見かけたかで、割合を直す
            for n in self.l4.carry_to:
                seen = 1.0 if n in self.l4.seen_today else 0.0
                old = self.l4.meet.get(n, 0.0)
                self.l4.meet[n] = old + self.MEET_ALPHA * (seen - old)
                self.l4.seen_last[n] = bool(seen)
            try:
                with open(self._path("people.json"), 'w', encoding='utf-8') as f:
                    json.dump({'meet': self.l4.meet, 'seen_last': self.l4.seen_last}, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"  [眠り] people.json を書けなかった: {e}")
            self.l4._save_ltm()
            self.l4._save_modulation()
            self.l4.sleeping = False
            self._write_state(awake=False)

    def _learn_ways(self, outcome: float, used):
        """（場面、やり方）の値を、結果へ寄せる"""
        for key, way in used:
            entry = self.l4.ways.setdefault(key, {}).setdefault(way, [0.0, 0])
            entry[0] += self.WAY_ALPHA * (outcome - entry[0])
            entry[1] += 1

    def _other_ahead(self, world):
        """いまの向きの1マス先に、ほかの本体がいれば返す"""
        dx, dy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[self.l1.direction]
        return world.get_body_at(self.l1.position[0] + dx, self.l1.position[1] + dy, self.l1)

    def _blocked_by(self, other: Dict):
        """ほかの本体に進路を塞がれた（ボブに塞がれたときと同じ応じ方）"""
        self.blocked_count += 1
        self.l2.qualia['anger'] = min(1.0, self.l2.qualia['anger'] + 0.3)
        self.l2.arousal += 0.2
        self.l2.set_cause('anger', f"{other['name']}に進路を塞がれた")
        print(f"    😠 {other['name']}に塞がれた！ anger={self.l2.qualia['anger']:.2f}")
    
    @classmethod
    def taught_ways(cls) -> Dict:
        """教えるときの最初の記憶（v2.6 までの決まりにあたる）
        
        場面 = （どちらが強いか, いま危険マスの中か, この先に危険があるか）
        """
        v = cls.TAUGHT_VALUE
        ways = {}
        for here in (False, True):
            for ahead in (False, True):
                ways[('用心', here, ahead)] = {'避ける': [v, 1]}
                if here:
                    ways[('休みたさ', here, ahead)] = {'避ける': [v, 1], '休む': [-v, 1]}
                else:
                    ways[('休みたさ', here, ahead)] = {'休む': [v, 1]}
        return ways
    
    def _situation(self):
        """いまの場面。困っていなければ None
        
        用心が CAUTION_MIN より大きいか、休みたさが REST_AT 以上のとき、困っているとする。
        場面 = （用心と休みたさのどちらが強いか, いま危険マスの中か, この先に危険があるか）
        """
        cautious = self.caution > self.CAUTION_MIN
        weary = self.weariness >= self.REST_AT
        if not (cautious or weary):
            return None
        if cautious and weary:
            stronger = '用心' if self.caution >= self.weariness else '休みたさ'
        else:
            stronger = '用心' if cautious else '休みたさ'
        here = self.l4.internal_map.get(tuple(self.l1.position)) == 'danger'
        return (stronger, here, self.ahead)
    
    def _pick_way(self, key) -> str:
        """場面 key で取るやり方を、記憶から選ぶ
        
        覚えている中でいちばん値の高いやり方。どれも値が負で、まだ試していない
        やり方があれば、それを試す。何も覚えていなければ、まっすぐ。
        """
        known = self.l4.ways.get(key, {})
        if not known:
            return 'まっすぐ'
        best_value = max(v for v, _ in known.values())
        if best_value < self.TRY_BELOW:
            for way in self.WAYS:
                if way not in known:
                    return way
        best = [w for w in self.WAYS if w in known and known[w][0] >= best_value - 1e-9]
        if self.way in best:
            return self.way
        return best[0]
    
    def _bad(self, kind=None) -> float:
        """困りごとの強さ

        v2.15: 強さで数えているクオリアの合計（恐怖 + 切迫 + だるさ）。
        v2.16: 場面の種類（kind）が分かっていれば、その場面の感じだけ（休みたさ → だるさ）。
        """
        if self.FEEL_BY_SITUATION and kind in self.SITUATION_FEEL:
            keys = self.SITUATION_FEEL[kind]
        else:
            keys = self.l5.THREAT_KEYS + self.l5.BODY_KEYS + self.l5.DULL_KEYS
        return sum(self.l2.qualia.get(k, 0.0) for k in keys)

    def _judge_way(self, gave_up: bool = False):
        """v2.15: いまのやり方を、取ってから良くなったかで評価して、手放す"""
        if self.way is None or self.way_key is None:
            return
        start = self.way_start_bad
        outcome = (start - self._bad(self.way_key[0])) / max(start, self.BAD_FLOOR)
        outcome = max(-1.0, min(1.0, outcome))
        used = [(self.way_key, self.way)]
        if self.LEARN_AT_SLEEP and self.home is not None:
            self.l4.day.append((outcome, used))
        else:
            self._learn_ways(outcome, used)
        self.way_log.append((outcome, used))
        self.judged_count += 1
        self.gave_up_count += bool(gave_up)
        if used[0] in self.ways_used:
            self.ways_used.remove(used[0])
        self.way, self.way_key = None, None

    def _choose_way(self):
        """困っていれば、場面に合わせてやり方を決める"""
        key = self._situation()
        if self.JUDGE_BY_CHANGE and self.way is not None and self.way_key[0] in self.CHANGE_FOR:
            # v2.15: 区切り。場面が終わった・変わったか、選んだときより悪くなっていれば、評価して手放す
            if key != self.way_key:
                self._judge_way()
            elif self._bad(self.way_key[0]) - self.way_start_bad >= self.WORSE_BY:
                self._judge_way(gave_up=True)
        if key is None:
            self.way, self.way_key = None, None
            return
        if key != self.way_key:
            self.way = self._pick_way(key)
            self.way_key = key
            self.way_start_bad = self._bad(key[0])      # v2.15: 選んだときの、困りごとの強さ（v2.16: その場面の感じ）
        if (key, self.way) not in self.ways_used:
            self.ways_used.append((key, self.way))
    
    def remember_ways(self, goal_reached: bool = False):
        """1回の出来事が終わったときに、取ったやり方を振り返って覚える
        
        結果 = 終わったときの気分
             = 快・不快（valence） + 喜び − 残っている恐怖 − 残っている切迫
               − 目的を果たせなかったときの不快（ゴールに着けなかったとき）
        その回に取った（場面、やり方）の全部に、同じ結果を付ける。
        ゴールに着いたときは step の中で呼ぶ。力尽きたとき・時間切れのときは、外から呼ぶ。
        """
        if self.JUDGE_BY_CHANGE:
            # v2.15: 変わり方で評価する場面のやり方は、ここまでの変わり方で評価する。気分の高さは使わない
            if self.way is not None and self.way_key[0] in self.CHANGE_FOR:
                self._judge_way()
            self.ways_used = [u for u in self.ways_used if u[0][0] not in self.CHANGE_FOR]
        if not self.ways_used:
            return
        mood = (self.l2.valence + self.l2.qualia['joy']
                - self.l2.qualia['fear'] - self.l2.qualia['urgency'])
        if self.MOOD_DULL:
            mood -= self.l2.qualia.get('dullness', 0.0)     # v2.14: だるさも、気分を下げる
        if not goal_reached:
            mood -= self.UNMET_VALUE
        outcome = max(-1.0, min(1.0, mood))
        if self.LEARN_AT_SLEEP and self.home is not None:
            # v2.8: 帰る場所を持つ本体は、結果（そのときの気分）だけを覚えておき、値は眠ってから直す
            self.l4.day.append((outcome, list(self.ways_used)))
        else:
            self._learn_ways(outcome, self.ways_used)
        self.way_log.append((outcome, list(self.ways_used)))
        self.ways_used = []
        # v2.8: 出来事の区切りのあとは、やり方を選び直す
        self.way, self.way_key = None, None
    
    def _nearest_safe_cell(self):
        """覚えている地図の上で、いちばん近い危険でないマス（危険マスの中から出るときに使う）"""
        known = self.l4.internal_map
        start = tuple(self.l1.position)
        seen, frontier = {start}, [start]
        while frontier:
            nxt = []
            for cell in frontier:
                for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
                    c = (cell[0] + dx, cell[1] + dy)
                    if c in seen or c not in known or known[c] == 'wall':
                        continue
                    if known[c] != 'danger':
                        return c
                    seen.add(c)
                    nxt.append(c)
            frontier = nxt
        return None
    
    def _wants_rest(self) -> bool:
        """休むかどうか（v2.6）
        
        休みたさが REST_AT 以上のとき、休む。
        ただし、いまいるマスが危険マスのときと、危険マスを出たあと
        用心が消えるまでのあいだ（just_left_danger）は、休まない。
        """
        if not (self.MODE_FROM_LEADER and self.REST):
            return False
        if self.weariness < self.REST_AT:
            return False
        if self.l4.internal_map.get(tuple(self.l1.position)) == 'danger':
            return False
        return not self.just_left_danger
    
    def _wants_charge(self) -> bool:
        """補給するかどうか（v2.11）

        補給したさが EAT_AT 以上で、「切迫したら補給する」を教えられていて、バッテリーが残っているとき。
        危険マスの中では、補給しない。
        休むのと違って、危険マスを出たあと用心が残っているあいだでも、補給する
        （用心が消えるのを待たせると、バッテリーを持ったまま力尽きる回が出た）。
        """
        if not (self.SPLIT_BODY and self.MODE_FROM_LEADER):
            return False
        if self.hunger < self.EAT_AT or self.l1.battery <= 0:
            return False
        if not self._knows('切迫した', '補給する'):
            return False
        return self.l4.internal_map.get(tuple(self.l1.position)) != 'danger'

    def _nearest_charger(self):
        """v2.13: 覚えている充電できる場所のうち、いちばん近いもの。覚えていなければ None"""
        best, best_d = None, None
        for pos, obj in self.l4.found_objects.items():
            if obj.get('name') == 'charger':
                d = abs(pos[0] - self.l1.position[0]) + abs(pos[1] - self.l1.position[1])
                if best is None or d < best_d:
                    best, best_d = pos, d
        return best

    def _charger_action(self, world, helping: bool):
        """v2.13: 充電できる場所まわりの行動。何もしなければ None

        1. その場所のマスにいて、バッテリーが減っているか、補給したさが境目以上なら、満たす。
        2. バッテリーが 0 で、場所を覚えていれば、いちばん近い所へ向かう
           （合図のあとは、補給したさが境目以上のときだけ。相手を運んでいるあいだは向かわない）。
        """
        if not (self.SPLIT_BODY and self.MODE_FROM_LEADER):
            return None
        here = world.get_object(self.l1.position[0], self.l1.position[1])
        hungry = self.hunger >= self.EAT_AT
        if here and here.get('name') == 'charger' and self._knows('充電できる場所にいる', '満たす'):
            if self.l1.battery < self.l1.BATTERY_FULL or hungry:
                return 'charge_here', {}
        if self.l1.battery <= 0 and not helping and self._knows('手持ちが空', '充電できる場所へ行く'):
            if self.going_home and not hungry:
                return None
            place = self._nearest_charger()
            if place is not None and tuple(place) != tuple(self.l1.position):
                return 'go_to_charger', {'target': place}
        return None

    def _danger_ahead(self, target) -> float:
        """L3: いまの目標にまっすぐ進むと、何歩で危険マスに入るかを見込む
        
        v2.3 までの進み方（横にずれていれば横へ、そうでなければ縦へ）で、
        ANTICIPATE_HORIZON 歩先までたどる。覚えている地図で危険と分かっている
        マスに入る見込みがあれば、迫り具合（0〜1）を返す。無ければ 0。
        すでに危険マスの中にいるときは 0（見込みではなく、実際の危険なので）。
        """
        if target is None:
            return 0.0
        known = self.l4.internal_map
        x, y = self.l1.position
        if known.get((x, y)) == 'danger':
            return 0.0
        tx, ty = target
        for step in range(1, self.ANTICIPATE_HORIZON + 1):
            if x == tx and y == ty:
                return 0.0
            if tx != x:
                x += 1 if tx > x else -1
            else:
                y += 1 if ty > y else -1
            if known.get((x, y)) == 'danger':
                return 1.0 - (step - 1) / self.ANTICIPATE_HORIZON
        return 0.0
    
    def _active_caution(self, switch: bool) -> float:
        """動きに返す用心の値。スイッチが切れていれば 0"""
        if self.MODE_FROM_LEADER and switch and self.caution > self.CAUTION_MIN:
            return self.caution
        return 0.0
    
    def _cautious_direction(self, target, caution: float, default_dir: str,
                            blocked=None, by_lot: bool = False):
        """覚えている地図の上で、危険マスを避ける道の1歩目の向きを返す
        
        危険マスに入る重み = 1 + ROUTE_DANGER_WEIGHT × 用心。ほかのマスは 1。
        壁と分かっているマスは通れない。まだ見ていないマスは通れるものとして扱う。
        重みの合計が同じなら、v2.3 の進み方（default_dir）、いまの向き、の順に選ぶ。

        v2.9: blocked のマスは通れない。by_lot のときは、同じ重みの向きから、くじで選ぶ。
        blocked を渡したときに道が無ければ、None を返す。
        """
        blocked = blocked or set()
        known = self.l4.internal_map
        start = tuple(self.l1.position)
        goal = tuple(target)
        xs = [p[0] for p in known] + [start[0], goal[0]]
        ys = [p[1] for p in known] + [start[1], goal[1]]
        lo_x, hi_x, lo_y, hi_y = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
        
        def cost(cell):
            return 1.0 + (self.ROUTE_DANGER_WEIGHT * caution if known.get(cell) == 'danger' else 0.0)
        
        moves = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}
        # 目標から逆向きに、そこまでの重みの合計を求める
        dist = {goal: 0.0}
        frontier = [goal]
        while frontier:
            frontier.sort(key=lambda c: dist[c])
            cur = frontier.pop(0)
            for dx, dy in moves.values():
                prev = (cur[0] - dx, cur[1] - dy)
                if not (lo_x <= prev[0] <= hi_x and lo_y <= prev[1] <= hi_y):
                    continue
                if known.get(prev) == 'wall' or prev in blocked:
                    continue
                d = dist[cur] + cost(cur)
                if d < dist.get(prev, float('inf')) - 1e-9:
                    dist[prev] = d
                    if prev not in frontier:
                        frontier.append(prev)
        
        best, best_dirs = float('inf'), []
        for name, (dx, dy) in moves.items():
            nxt = (start[0] + dx, start[1] + dy)
            if nxt not in dist or known.get(nxt) == 'wall' or nxt in blocked:
                continue
            total = cost(nxt) + dist[nxt]
            if total < best - 1e-9:
                best, best_dirs = total, [name]
            elif abs(total - best) <= 1e-9:
                best_dirs.append(name)
        if not best_dirs:
            return None if blocked else default_dir
        if by_lot:
            return random.choice(best_dirs)
        for name in (default_dir, self.l1.direction):
            if name in best_dirs:
                return name
        return best_dirs[0]
    
    def sense(self, world: World):
        """感覚入力（L1 → L3 → L4）"""
        # L1: 見る（v2.8: ほかの本体も見える。自分は除く）
        sense_data = self.l1.look(world, self.l1)
        
        # L3: 予測と比較
        self.l3.predict(self.l4)
        errors = self.l3.compare_with_reality(sense_data, self.l4)
        
        # L4: 記憶更新
        self.l4.update_from_sense(sense_data)
        # v2.10: だるさは、DULL_MOVES のときだけ、記憶の強さに入れる
        qualia_intensity = sum(v for k, v in self.l2.qualia.items()
                               if self.DULL_MOVES or k not in self.l5.DULL_KEYS)
        self.l4.update_from_errors(errors, qualia_intensity)
        
        # L2: クオリアに予測誤差を反映
        self.l2.update_from_prediction_error(errors)
        
        # 危険ゾーンチェック
        current_cell = world.get_cell(self.l1.position[0], self.l1.position[1])
        self.l2.update_in_danger_zone(current_cell == 'danger')

        self.last_errors = list(errors)   # v2.8: 観測用
        return errors
    
    def think(self, world: World) -> Tuple[str, Dict]:
        """思考・行動決定（L2/L3/L4で決定、L5は関与しない）"""
        # 発見したボール
        balls = {}
        for pos, obj in self.l4.found_objects.items():
            if obj.get('name') == 'ball':
                color = obj.get('color', 'unknown')
                dist = abs(pos[0] - self.l1.position[0]) + abs(pos[1] - self.l1.position[1])
                is_danger = self.l4.internal_map.get(pos) == 'danger'
                is_rotten = obj.get('rotten', False)
                # v2.13: 同じ色をいくつか覚えているときは、近い方を残す
                if color in balls and balls[color]['dist'] <= dist:
                    continue
                balls[color] = {'pos': pos, 'dist': dist, 'is_danger': is_danger, 'is_rotten': is_rotten}
        
        # ゴール
        goal_pos = None
        for pos, obj in self.l4.found_objects.items():
            if obj.get('name') == 'goal':
                # v2.17: いくつか覚えているときは、近い方
                d = abs(pos[0] - self.l1.position[0]) + abs(pos[1] - self.l1.position[1])
                if goal_pos is None or d < goal_d:
                    goal_pos, goal_d = pos, d
        
        # 行動決定
        if self.l1.holding and goal_pos:
            return 'go_to_goal', {'target': goal_pos}
        
        if balls and not self.l1.holding:
            # スコア計算
            scores = {}
            details = {}
            q = self.l2.qualia
            mod = self.l2.modulation
            
            for color, info in balls.items():
                pref = self.l2.get_color_desire(color) * 10
                dist_penalty = -info['dist'] * (0.5 + q['urgency'])
                # 危険ゾーン: fear_weightで基本ペナルティも変わる
                fear_weight = mod.get('fear_weight', 1.0)
                base_danger = -3 * fear_weight  # 基本ペナルティもfear_weightで変化
                fear_penalty = -5 * q['fear'] * fear_weight
                danger_penalty = (base_danger + fear_penalty) if info['is_danger'] else 0
                # v2.4（試作）: 用心があると、危険ゾーンの中の物を選びにくくする
                choice_caution = self._active_caution(self.CAUTION_CHOICE)
                if info['is_danger'] and choice_caution > 0:
                    danger_penalty -= self.CHOICE_WEIGHT * choice_caution
                # 安全志向: 安全なものにボーナス（係数を下げて赤が勝てるように）
                safe_bonus = mod.get('safe_preference', 0.0) * 2 if not info['is_danger'] else 0
                # エネルギー慎重さ
                energy_caution = mod.get('energy_caution', 0.0)
                energy_penalty = -5 * (1 - self.l1.energy) * (1 + energy_caution) if info['dist'] > 3 and self.l1.energy < 0.5 else 0
                # 🤢 腐ったものペナルティ（disgust経験で増加）
                disgust_penalty = -8 * (1 + q['disgust']) if info['is_rotten'] else 0
                
                total = pref + dist_penalty + danger_penalty + safe_bonus + energy_penalty + disgust_penalty
                scores[color] = total
                details[color] = {
                    'preference': pref,
                    'distance_penalty': dist_penalty,
                    'danger_penalty': danger_penalty,
                    'safe_bonus': safe_bonus,
                    'energy_penalty': energy_penalty,
                    'disgust_penalty': disgust_penalty,
                    'total': total
                }
            
            chosen = max(scores, key=scores.get)
            return f'go_to_{chosen}', {'target': balls[chosen]['pos'], 'scores': details, 'chosen': chosen}
        
        return 'explore', {}
    
    def act(self, world: World, action: str, details: Dict) -> Optional[str]:
        """行動実行（L1）
        
        戻り値（v2.0改訂、GPT指摘によるバグ修正）:
        - "goal_reached": ゴール到達（ボールを持ってゴール位置に到着）
        - "grabbed_ball": ボール取得
        - None: 通常の移動・回転・その他
        
        以前は bool を返していたため、ボール取得もゴール到達扱いになるバグがあった。
        """
        if action == 'rest':
            # v2.6: 動かずに休む
            self.l1.rest()
            self.rest_count += 1
            return None

        if action == 'charge_here':
            # v2.13: 充電できる場所で満たす。自分も、持っているバッテリーも満たされる
            self.l1.energy = 1.0
            self.l1.battery = self.l1.BATTERY_FULL
            self.station_count += 1
            self.l2.qualia['urgency'] = 0.0
            self.hunger = 0.0
            if self.CHARGE_SATISFIES:
                self.l2.valence = min(1.0, self.l2.valence + self.CHARGE_VALENCE)
                self.l2.qualia['joy'] = min(1.0, self.l2.qualia['joy'] + self.CHARGE_JOY)
                self.l2.set_cause('joy', "補給して、満たされた")
            if self.memory_dir:
                self._write_state(awake=True)
            return None

        if action == 'charge':
            # v2.11: 持っているバッテリーから補給する。補給すると、切迫と補給したさは消える
            if self.l1.charge():
                self.charge_count += 1
                self.l2.qualia['urgency'] = 0.0
                self.hunger = 0.0
                if self.CHARGE_SATISFIES:
                    # v2.12: 満たされる
                    self.l2.valence = min(1.0, self.l2.valence + self.CHARGE_VALENCE)
                    self.l2.qualia['joy'] = min(1.0, self.l2.qualia['joy'] + self.CHARGE_JOY)
                    self.l2.set_cause('joy', "補給して、満たされた")
                if self.memory_dir:
                    self._write_state(awake=True)     # 残りの回数は、眠らなくても残る（物の話なので）
            return None

        if action == 'sleep':
            # v2.8: 帰る場所に着いた。このステップの終わりに眠る
            return None

        if action == 'pick_up':
            # v2.9: 倒れている相手を担ぐ。持っている物は、その場に置く
            body = world.get_body(details.get('who'))
            if body is not None and body.down and body.carried_by is None:
                if self.l1.holding:
                    x, y = self.l1.position
                    held = self.l1.release()
                    if world.get_object(x, y) is None:
                        world.add_object(held.get('name', 'ball'), x, y, color=held.get('color'),
                                         rotten=held.get('rotten', False))
                        self.l4.found_objects[(x, y)] = dict(world.get_object(x, y))   # 置いた場所を覚える
                    self.dropped.append(held.get('color'))
                self.carrying = body
                body.carried_by = self
                body.l1.position = list(self.l1.position)
                self.l1._consume_energy(0.01)
            return None

        if action == 'put_down':
            # v2.9: 担いでいる相手を、帰る場所に下ろす。下ろされた本体は、そこで眠る
            body = self.carrying
            if body is not None:
                place = self.l4.carry_to[body.name]
                body.l1.position = list(place)
                body.carried_by = None
                self.carrying = None
                self.carried_count += 1
                self.l1._consume_energy(0.01)
                body.sleep()
                if body.name in self.l4.others:
                    self.l4.others[body.name].update({'pos': tuple(place), 'down': False, 'asleep': True})
            return None

        target = details.get('target')
        
        avoiding = self.LEARN_WAYS and self.MODE_FROM_LEADER and self.way == '避ける'
        if avoiding and not target:
            # v2.7: 目標が無いときに「避ける」なら、危険マスの中にいれば、いちばん近い外のマスへ出る
            if self.l4.internal_map.get(tuple(self.l1.position)) == 'danger':
                target = self._nearest_safe_cell()
        
        if target:
            # ターゲットに向かう
            tx, ty = target
            hx, hy = self.l1.position
            
            if hx == tx and hy == ty:
                # 到着
                obj = world.get_object(tx, ty)
                if obj and obj.get('name') == 'ball' and not self.l1.holding:
                    self._last_grabbed_color = obj.get('color', 'unknown')  # 色を保存
                    
                    # 🤢 腐ったボールならdisgust上昇
                    if obj.get('rotten'):
                        self.l2.qualia['disgust'] = min(1.0, self.l2.qualia['disgust'] + 0.6)
                        self.l2.valence -= 0.4
                        print(f"    🤢 腐ってる！ disgust={self.l2.qualia['disgust']:.2f}")
                    
                    self.l1.grab(obj)
                    world.remove_object(tx, ty)
                    self.l4.remove_object((tx, ty))
                    return "grabbed_ball"
                elif obj and obj.get('name') == 'goal' and self.l1.holding:
                    self.l1.release()
                    return "goal_reached"
            else:
                # 移動
                dx = 1 if tx > hx else (-1 if tx < hx else 0)
                dy = 1 if ty > hy else (-1 if ty < hy else 0)
                
                # 方向調整
                if dx > 0:
                    target_dir = 'E'
                elif dx < 0:
                    target_dir = 'W'
                elif dy > 0:
                    target_dir = 'S'
                else:
                    target_dir = 'N'
                
                # v2.4: 用心があると、危険マスを避ける道の向きに変える
                if self.LEARN_WAYS and self.MODE_FROM_LEADER:
                    # v2.7: 「避ける」を取っているときだけ、危険マスを避ける道を探す
                    route_caution = max(self.caution, self.weariness) if avoiding else 0.0
                else:
                    route_caution = self._active_caution(self.CAUTION_ROUTE)
                if route_caution > 0:
                    cautious_dir = self._cautious_direction(target, route_caution, target_dir)
                    if cautious_dir != target_dir:
                        self.cautious_moves += 1
                        target_dir = cautious_dir

                # v2.9: 進む先に相手が見えていて、「回り込む」を教えられていれば、相手を通らない道を取る
                if self._knows('塞がれた', '回り込む'):
                    around_dir = self._around_direction(target, target_dir, route_caution)
                    if around_dir and around_dir != target_dir:
                        self.around_moves += 1
                        target_dir = around_dir
                
                if self.l1.direction != target_dir:
                    # 回転
                    dirs = ['N', 'E', 'S', 'W']
                    ci = dirs.index(self.l1.direction)
                    ti = dirs.index(target_dir)
                    diff = (ti - ci) % 4
                    if diff == 1:
                        self.l1.turn_right()
                    else:
                        self.l1.turn_left()
                else:
                    # NPCブロックチェック
                    dx, dy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[self.l1.direction]
                    next_pos = (self.l1.position[0] + dx, self.l1.position[1] + dy)
                    npc = world.get_npc_at(next_pos[0], next_pos[1])
                    if npc:
                        # 😠 邪魔された！
                        self.l2.qualia['anger'] = min(1.0, self.l2.qualia['anger'] + 0.3)
                        self.l2.arousal += 0.2
                        self.l2.set_cause('anger', f"{npc.name}に進路を塞がれた")
                        print(f"    😠 {npc.name}に邪魔された！ anger={self.l2.qualia['anger']:.2f}")
                    elif self._other_ahead(world):
                        # v2.8: ほかの本体がいるマスには入れない
                        self._blocked_by(self._other_ahead(world))
                    else:
                        moved = self.l1.move_forward(world)
                        if moved and self.carrying is not None:
                            self.l1._consume_energy(self.CARRY_COST)   # v2.9: 担いでいると、余分に使う
                        # 危険ゾーンダメージチェック（33%）
                        self._check_danger_damage(world)
        else:
            # 探索（ランダム）
            action = random.choice(['forward', 'left', 'right'])
            if avoiding and action == 'forward':
                # v2.7: 「避ける」なら、危険と分かっているマスには踏み込まず、向きを変える
                fdx, fdy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[self.l1.direction]
                ahead_cell = (self.l1.position[0] + fdx, self.l1.position[1] + fdy)
                if self.l4.internal_map.get(ahead_cell) == 'danger':
                    action = 'left'
            if action == 'forward' and self._other_ahead(world):
                # v2.8: ほかの本体がいるマスには入れない
                self._blocked_by(self._other_ahead(world))
            elif action == 'forward':
                self.l1.move_forward(world)
                self._check_danger_damage(world)
            elif action == 'left':
                self.l1.turn_left()
            else:
                self.l1.turn_right()
        
        return None
    
    def _check_danger_damage(self, world: World):
        """危険ゾーンで2種類のダメージ判定"""
        x, y = self.l1.position
        if world.get_cell(x, y) == 'danger':
            self.danger_landings += 1
            
            # 痛み（33%）→ 恐怖・怒り上昇
            if random.random() < 0.33:
                self.pain_count += 1
                self.l2.qualia['fear'] = min(1.0, self.l2.qualia['fear'] + 0.4)
                self.l2.qualia['anger'] = min(1.0, self.l2.qualia['anger'] + 0.2)
                self.l2.valence -= 0.3
                self.l2.arousal += 0.3
                self.l2.set_cause('fear', "危険ゾーンで痛みを受けた")
                self.l2.set_cause('anger', "危険ゾーンで痛みを受けた")
                
                self.l4.remember_consciously(
                    "danger_pain",
                    self.l1.get_state(),
                    self.l2.get_state()
                )
                print(f"    ⚡ 痛い！ fear={self.l2.qualia['fear']:.2f} anger={self.l2.qualia['anger']:.2f}")
            
            # 疲労（33%）→ エネルギー減少・悲しみ上昇
            if random.random() < 0.33:
                self.fatigue_count += 1
                damage = 0.15
                self.l1.energy = max(0, self.l1.energy - damage)
                self.l2.qualia['sadness'] = min(1.0, self.l2.qualia['sadness'] + 0.15)  # 疲れると悲しくなる
                
                self.l4.remember_consciously(
                    "danger_fatigue",
                    self.l1.get_state(),
                    self.l2.get_state()
                )
                print(f"    💦 疲れた！ E={self.l1.energy:.2f} sadness={self.l2.qualia['sadness']:.2f}")
    
    def reflect(self, action: str, details: Dict) -> Optional[str]:
        """内省・言語化（L5 → LLM）
        
        v2.0: check_syncはstep()で毎ステップ呼ばれるため、ここでは
        同期ON時の言語化のみを担当する。sync_on 判定済みのこと。
        """
        # L5: 自認（同期判定はstep()で実施済み）
        self.l5.self_recognize(self.l1, self.l2, self.l3, self.l4)
        
        # L4: 意識的に記憶する
        self.l4.remember_consciously(
            action, 
            self.l1.get_state(), 
            self.l2.get_state()
        )
        
        # L5: プロンプト生成（変調値を数値として渡す）
        modulation = self.l4.get_modulation()
        prompt = self.l5.format_for_llm(action, details.get('scores'), modulation)
        
        # LLM: 言語化
        response, llm_type = self.llm.verbalize(prompt)
        
        return f"({llm_type}) {response}"
    
    def step(self, world: World, verbose=True) -> Dict:
        """1ステップ実行
        
        v2.0: 処理順序の重要ポイント
        - ゴール到達時のjoy更新は、check_sync()より前に実施する
          （強い感情イベントが同期判定に反映されるように）
        - クオリア減衰は、感情イベント処理の後、check_syncの直前
        - check_sync()は毎ステップ実行（GPT指摘による修正）
        """
        # v2.9: 倒れている・担がれている・眠っている本体は、動かない
        if self.down or self.asleep or self.carried_by is not None:
            return {'step': self.step_count, 'action': 'none', 'position': self.l1.position.copy(),
                    'energy': self.l1.energy, 'holding': self.l1.holding, 'goal_reached': False,
                    'name': self.name, 'event': None, 'details': {}, 'asleep': self.asleep,
                    'down': self.down, 'reflection': None}

        self.step_count += 1
        # v2.12: このステップに体に起きたことを数えるための、始まりの値
        _before = (self.blocked_count, self.charge_count, self.rest_count, self.carried_count,
                   self.carrying is not None, self.station_count)
        
        # v2.1: 引き込みゲインの伝播
        # 前ステップのcheck_syncで決定された主導層が、今ステップの
        # 追随層の更新ゲインを変調する（主導→追随の時間的因果）
        g = self.l5.entrain_gain
        self.l1.gain = g['L1']
        self.l2.gain = g['L2']
        self.l3.gain = g['L3']
        self.l4.gain = g['L4']
        
        # 変調値をL2に適用
        self.l2.apply_modulation(self.l4.get_modulation())
        
        # L2: 身体状態からクオリア更新
        self.l2.update_from_body(self.l1.get_state())
        
        # 感覚入力
        errors = self.sense(world)
        
        # 思考
        action, details = self.think(world)

        # v2.17: 見かけなかった知り合いを、探しに行く（歩き回るか、ボールへ向かうところだったら）
        if self.NOTICE_MISSING:
            action, details = self._search(action, details)

        # v2.8: 終わりの合図を受けていれば、帰る場所へ向かう
        if self.going_home:
            action, details = 'go_home', {'target': tuple(self.home)}

        # v2.9: 倒れている相手を見つけていて、「運ぶ」を教えられていれば、運ぶ
        helping = False
        if self.carrying is not None or self._knows('相手が倒れている', '運ぶ'):
            before = action
            action, details = self._help(world, action, details)
            helping = action in ('go_to_fallen', 'pick_up', 'carry', 'put_down') or \
                (self.carrying is not None and action != before)

        if self.LEARN_WAYS and self.MODE_FROM_LEADER:
            # v2.7: 場面を見て、やり方を記憶から選ぶ
            self.ahead = self.ANTICIPATE and self._danger_ahead(details.get('target')) > 0
            self._choose_way()
            if self.way == '休む':
                action, details = 'rest', {}
        elif self._wants_rest():
            # v2.6: 休みたさがあり、危険マスの中でなく、用心も残っていなければ、休む
            action, details = 'rest', {}

        # v2.11: 補給したさがあり、教えられていて、バッテリーが残っていれば、補給する（休むより先）
        if self._wants_charge():
            action, details = 'charge', {}

        # v2.13: 充電できる場所にいれば満たす。手持ちが空なら、覚えている場所へ向かう
        at_charger = self._charger_action(world, helping)
        if at_charger is not None:
            action, details = at_charger
        
        # v2.5: 危険の見込み。L3 の見込みが、L2 の恐怖になる
        self.anticipation = 0.0
        if self.ANTICIPATE:
            self.anticipation = self._danger_ahead(details.get('target'))
            if self.anticipation > 0:
                expected = self.ANTICIPATE_FEAR * self.anticipation
                if expected > self.l2.qualia['fear']:
                    self.l2.qualia['fear'] = expected
                    self.l2.set_cause('fear', "この先に危険ゾーンがある")
        
        # v2.8: 帰る場所に着いていれば、眠る（v2.9: 相手を運んでいるあいだは、眠らない）
        if self.going_home and not helping and self.carrying is None \
                and tuple(self.l1.position) == tuple(self.home):
            action, details = 'sleep', {}

        # 行動
        event = self.act(world, action, details)
        goal_reached = (event == "goal_reached")

        # v2.9: 担いでいる相手は、自分と一緒に動く
        if self.carrying is not None:
            self.carrying.l1.position = list(self.l1.position)
        
        # 訪問記録
        self.l4.mark_visited(tuple(self.l1.position))
        
        # ボール取得時の記憶（grabbed_ballイベント）
        if event == "grabbed_ball":
            grabbed_color = getattr(self, '_last_grabbed_color', 'unknown')
            self.l4.remember_consciously(
                f"grabbed_{grabbed_color}",
                self.l1.get_state(),
                self.l2.get_state()
            )
        
        # ゴール到達時の感情イベント処理（check_syncより前に実施）
        # これによりゴール達成時の強いjoy/valence上昇が同期判定に反映される
        if goal_reached:
            grabbed_color = 'unknown'
            # holdingがある場合（actでreleaseする前に保存された）
            if hasattr(self, '_last_grabbed_color'):
                grabbed_color = self._last_grabbed_color
            
            # 🎉 joy上昇（目標達成）
            self.l2.qualia['joy'] = min(1.0, self.l2.qualia['joy'] + 0.5)
            # 好きな色だったらさらにjoy
            color_pref = self.l2.color_preference.get(grabbed_color, 0.5)
            if color_pref > 0.7:
                self.l2.qualia['joy'] = min(1.0, self.l2.qualia['joy'] + 0.3)
            self.l2.valence += 0.3  # 快方向へ
            
            self.l4.remember_consciously(
                f"goal_reached_with_{grabbed_color}",
                self.l1.get_state(),
                self.l2.get_state(),
                is_session_end=True
            )
        
        # v2.7: ゴールに着いたら、この回に取ったやり方を振り返って覚える
        if goal_reached and self.LEARN_WAYS:
            self.remember_ways(goal_reached=True)
        
        # クオリア減衰
        self.l2.decay_qualia()
        
        # L5: 同期判定（v2.0: 毎ステップ更新、感情イベント処理後）
        sync_on = self.l5.check_sync(self.l1, self.l2, self.l3, self.l4)
        
        # v2.4: 用心。L2 が危険に関わる不快で主導したら、その強さが用心になる。
        # 主導が終われば少しずつ消える。次のステップの考える・動くに効く。
        led = 0.0
        l2_activity = self.l5.last_activities.get('L2', 0.0)
        led_body = 0.0
        led_hunger = 0.0
        if self.l5.sync_type == 'L2' and l2_activity > 0:
            danger_share = min(1.0, getattr(self.l5, '_danger_norm', 0.0) / l2_activity)
            # v2.6: 強さで数えた分を、恐怖の分（用心）と体の切迫の分（休みたさ）に分ける
            threat_share = getattr(self.l5, 'last_threat_share', 1.0)
            led = self.l5.leader_strength * danger_share * threat_share
            led_body = self.l5.leader_strength * danger_share * (1.0 - threat_share)
            if self.SPLIT_BODY:
                # v2.11: 体の分を、切迫の分（補給したさ）と、だるさの分（休みたさ）に分ける
                dull_share = getattr(self.l5, 'last_dull_share', 0.0)
                led_hunger = self.l5.leader_strength * danger_share * max(0.0, 1.0 - threat_share - dull_share)
                led_body = self.l5.leader_strength * danger_share * dull_share
        self.caution = max(led, self.caution * self.CAUTION_DECAY)
        # v2.6: 休みたさ。L2 が体の切迫で主導したら、その強さが休みたさになる（v2.11: だるさで主導したら）
        self.weariness = max(led_body, self.weariness * self.REST_DECAY)
        # v2.11: 補給したさ。L2 が切迫で主導したら、その強さが補給したさになる
        self.hunger = max(led_hunger, self.hunger * self.REST_DECAY)
        # v2.6: 危険マスに入ってから、出て用心が消えるまでを覚えておく（そのあいだは休まない）
        if self.l4.internal_map.get(tuple(self.l1.position)) == 'danger':
            self.just_left_danger = True
        elif self.caution <= self.CAUTION_MIN:
            self.just_left_danger = False
        
        # 内省（意識的かつ5ステップごとに言語化）
        reflection = None
        if verbose and sync_on and self.step_count % 5 == 0:
            reflection = self.reflect(action, details)
        
        result = {
            'step': self.step_count,
            'action': action,
            'position': self.l1.position.copy(),
            'energy': self.l1.energy,
            'holding': self.l1.holding,
            'sync_on': self.l5.sync_on,
            'sync_score': self.l5.sync_score,   # v2.0
            'sync_type': self.l5.sync_type,     # v2.0
            'leader_strength': self.l5.leader_strength,   # v2.1
            'sync_coherence': self.l5.sync_coherence,     # v2.1
            'caution': self.caution,                      # v2.4
            'anticipation': self.anticipation,            # v2.5
            'weariness': self.weariness,                  # v2.6
            'goal_reached': goal_reached,
            'reflection': reflection,
            'name': self.name,                            # v2.8
            'event': event,                               # v2.8: 'grabbed_ball' / 'goal_reached' / None
            'details': details,                           # v2.8: 行動を決めた計算（選んだ物と点数など）
        }
        
        if verbose:
            q = self.l2.qualia
            print(f"\n  Step {self.step_count}: {action}")
            print(f"    E={self.l1.energy:.2f} F={q['fear']:.2f} D={q['desire']:.2f} U={q['urgency']:.2f}")
            # v2.0: 同期状態
            sync_t = self.l5.sync_type if self.l5.sync_type else '-'
            sync_mark = '●' if self.l5.sync_on else '○'
            print(f"    {sync_mark} sync_score={self.l5.sync_score:.3f} leader={sync_t} "
                  f"(strength={self.l5.leader_strength:.2f} coherence={self.l5.sync_coherence:.2f})")
            if details.get('scores'):
                print("    Scores: " + str([(c, f"{d['total']:.1f}") for c, d in details['scores'].items()]))
            if reflection:
                print(f"    💭 {reflection}")
        
        # NPCも動かす（v2.8: 本体が何体かいるときは、外から1回だけ動かす）
        if not world.manual_npcs:
            world.step_npcs()

        # v2.8: 帰る場所に着いたステップの終わりに、眠る
        if action == 'sleep':
            self.sleep()
        result['asleep'] = self.asleep

        # v2.9: エネルギーが 0 になったら、その場に倒れる。それまでに取ったやり方を振り返る
        if self.l1.energy <= 0 and not self.asleep and not self.down:
            self.down = True
            if self.carrying is not None:
                # 担いだまま倒れた。相手は、その場に下ろされる（倒れたまま）
                self.carrying.carried_by = None
                self.carrying = None
            if self.LEARN_WAYS:
                self.remember_ways()
        result['down'] = self.down
        result['carrying'] = self.carrying.name if self.carrying is not None else None

        # v2.12: 少し前のこととして覚える（そのステップにしたこと、体に起きたこと、体と感じの値）
        happened = []
        if result.get('event') == 'grabbed_ball':
            happened.append('grabbed')
        if result.get('event') == 'goal_reached':
            happened.append('delivered')
        if self.blocked_count > _before[0]:
            happened.append('blocked')
        if self.charge_count > _before[1]:
            happened.append('charged')
        if self.station_count > _before[5]:
            happened.append('charged_here')
        if self.rest_count > _before[2]:
            happened.append('rested')
        if self.carried_count > _before[3]:
            happened.append('put_down')
        if self.carrying is not None and not _before[4]:
            happened.append('picked_up')
        if self.down:
            happened.append('fell')
        self.l4.recent.append({
            'step': self.step_count, 'action': action, 'happened': happened,
            'energy': self.l1.energy, 'fatigue': self.l1.fatigue,
            'valence': self.l2.valence, 'arousal': self.l2.arousal,
            'qualia': dict(self.l2.qualia)})
        del self.l4.recent[:-self.l4.RECENT_KEEP]

        return result


# ==========================================
# テスト
# ==========================================

def create_detour_world(round_trip=False):
    """迂回できる世界（v2.5 で追加）
    
    危険ゾーン（x 4〜5、y 2〜6）が、出発点とボールのあいだにある。
    出発点は (1, 4) を想定。赤いボールは (7, 4)。
    y = 4 をまっすぐ進むと、危険マスを2つ通る。
    ゾーンの上（y = 1）か下（y = 7）を回れば、危険マスに入らずに行ける（6マス遠回り）。
    
    round_trip = False: ゴールは (8, 7)。ゾーンをまたぐのは行きだけ。
    round_trip = True : ゴールは (1, 6)。行きと帰りの2回、ゾーンをまたぐ。
    ほかの本体（ボブ）と、ほかのボールは置いていない。
    """
    world = World(size=10)
    for i in range(10):
        world.add_wall(i, 0)
        world.add_wall(i, 9)
        world.add_wall(0, i)
        world.add_wall(9, i)
    for x in range(4, 6):
        for y in range(2, 7):
            world.add_danger(x, y)
    world.add_object("ball", 7, 4, color="red")
    if round_trip:
        world.add_object("goal", 1, 6)
    else:
        world.add_object("goal", 8, 7)
    return world


def create_contest_world():
    """取り合いの世界（v2.8 で追加）

    9×9（外側は壁、中は 7×7）。危険ゾーンとボブは置いていない。
    赤いボールが真ん中 (4, 4)。青いボールが (4, 6)。ゴールが (4, 2)。
    本体を2体、左右の端 (1, 4) と (7, 4) に、向かい合わせに置く想定。そこがそれぞれの帰る場所。
    どちらからも、赤いボールまで3歩、青いボールまで5歩。
    """
    world = World(size=9)
    for i in range(9):
        world.add_wall(i, 0)
        world.add_wall(i, 8)
        world.add_wall(0, i)
        world.add_wall(8, i)
    world.add_object("ball", 4, 4, color="red")
    world.add_object("ball", 4, 6, color="blue")
    world.add_object("goal", 4, 2)
    world.manual_npcs = True
    return world


def create_wide_world():
    """広い世界（v2.13 で追加）

    15×15（外側は壁、中は 13×13）。危険ゾーンとボブは置いていない。
    ゴールが真ん中 (7, 7)。ボールが6つ（赤2・青2・緑2）。充電できる場所が2つ。
    本体を2体、左右の端 (1, 7) と (13, 7) に、向かい合わせに置く想定。そこがそれぞれの帰る場所。
    """
    world = World(size=15)
    for i in range(15):
        world.add_wall(i, 0)
        world.add_wall(i, 14)
        world.add_wall(0, i)
        world.add_wall(14, i)
    world.add_object("goal", 7, 7)
    for (x, y), color in WIDE_BALLS.items():
        world.add_object("ball", x, y, color=color)
    for x, y in WIDE_CHARGERS:
        world.add_object("charger", x, y)
    world.manual_npcs = True
    return world


WIDE_BALLS = {(4, 3): 'red', (10, 11): 'red', (10, 3): 'blue', (4, 11): 'blue', (7, 2): 'green', (7, 12): 'green'}
WIDE_CHARGERS = ((5, 9), (9, 5))
WIDE_GOAL = (7, 7)
WIDE_STARTS = (('A', [1, 7], 'E'), ('B', [13, 7], 'W'))


def create_test_world():
    """テスト用ワールド"""
    world = World(size=10)
    
    # 外壁
    for i in range(10):
        world.add_wall(i, 0)
        world.add_wall(i, 9)
        world.add_wall(0, i)
        world.add_wall(9, i)
    
    # 危険ゾーン
    for x in range(5, 8):
        for y in range(2, 5):
            world.add_danger(x, y)
    
    # ボール
    world.add_object("ball", 6, 3, color="red")    # 危険ゾーン
    world.add_object("ball", 2, 4, color="blue")   # 安全
    world.add_object("ball", 2, 7, color="green")  # 安全
    world.add_object("ball", 4, 6, color="yellow", rotten=True)  # 腐ってる（近い）
    
    # ゴール
    world.add_object("goal", 7, 7)
    
    # NPC（邪魔する存在）
    npc = NPC("ボブ", [4, 5])
    world.add_npc(npc)
    
    return world


def run_test(color_pref, initial_energy=1.0, max_steps=50):
    """テスト実行"""
    world = create_test_world()
    hida = HIDA(color_preference=color_pref)
    hida.l1.position = [3, 6]
    hida.l1.direction = 'N'
    hida.l1.energy = initial_energy
    
    # 変調値表示
    mod = hida.l4.get_modulation()
    personality = hida.l4.get_personality_description()
    print(f"  性格: {personality}")
    print(f"  変調: fear_weight={mod['fear_weight']:.2f}, safe_pref={mod['safe_preference']:.2f}, exp={mod['experience_count']}")
    
    # ボールを最初から発見済みにする
    hida.l4.found_objects[(6, 3)] = {'name': 'ball', 'color': 'red'}
    hida.l4.found_objects[(2, 4)] = {'name': 'ball', 'color': 'blue'}
    hida.l4.found_objects[(2, 7)] = {'name': 'ball', 'color': 'green'}
    hida.l4.found_objects[(4, 6)] = {'name': 'ball', 'color': 'yellow', 'rotten': True}
    hida.l4.found_objects[(7, 7)] = {'name': 'goal', 'color': None}
    
    # マップも与える
    for x in range(1, 9):
        for y in range(1, 9):
            if world.get_cell(x, y) == 'danger':
                hida.l4.internal_map[(x, y)] = 'danger'
            else:
                hida.l4.internal_map[(x, y)] = 'empty'
    
    print(f"\n{'='*60}")
    print(f"色好み: {color_pref}")
    print(f"初期エネルギー: {initial_energy}")
    print(f"  赤: 危険ゾーン内")
    print(f"  青: 安全、やや遠い")
    print(f"  緑: 安全、近い")
    world.display(hida.l1.position, hida.l1.direction)
    
    for _ in range(max_steps):
        result = hida.step(world)
        
        if result['goal_reached']:
            print(f"\n🏆 ゴール到達！")
            break
        
        if result['holding'] and 'go_to' in result['action']:
            # ボール取得
            pass
        
        if hida.l1.energy <= 0:
            print(f"\n💀 エネルギー切れ")
            break
    
    # 最終内省
    print(f"\n=== 最終内省 ===")
    final_action = f"結果: {result['holding']}を取得" if result['holding'] else "探索中"
    reflection = hida.reflect(final_action, {})
    if reflection:
        print(f"💭 {reflection}")
    
    return hida


if __name__ == "__main__":
    import sys
    
    # コマンドライン引数でモード選択
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        # ループモード：低エネルギーで5回実行して信念形成を見る
        print("=== 低エネルギー5回（慎重になる）===")
        for i in range(5):
            print(f"\n{'#'*60}")
            print(f"# セッション {i+1}")
            print(f"{'#'*60}")
            run_test({'red': 1.0, 'blue': 0.3, 'green': 0.3}, initial_energy=0.3, max_steps=30)
    
    elif len(sys.argv) > 1 and sys.argv[1] == "loop_high":
        # 高エネルギーループ：冒険的になる
        print("=== 高エネルギー5回（冒険的になる）===")
        for i in range(5):
            print(f"\n{'#'*60}")
            print(f"# セッション {i+1}")
            print(f"{'#'*60}")
            run_test({'red': 1.0, 'blue': 0.3, 'green': 0.3}, initial_energy=1.0, max_steps=30)
    
    elif len(sys.argv) > 1 and sys.argv[1] == "reset":
        # リセットモード
        import os
        for f in ["hida_ltm.json", "hida_modulation.json"]:
            if os.path.exists(f):
                os.remove(f)
                print(f"削除: {f}")
        print("記憶と変調値をリセットしました")
    
    else:
        # 通常モード
        print("=== HIDA統合版テスト ===")
        print("（loop: 低E5回, loop_high: 高E5回, reset: リセット）")
        
        # テスト1: 赤好き、通常エネルギー
        print("\n【テスト1】赤好き、通常エネルギー")
        run_test({'red': 1.0, 'blue': 0.3, 'green': 0.3}, initial_energy=1.0)
        
        # テスト2: 赤好き、低エネルギー
        print("\n【テスト2】赤好き、低エネルギー")
        run_test({'red': 1.0, 'blue': 0.3, 'green': 0.3}, initial_energy=0.3)
