# 抽出表の文書の側の決め

`extract/table.json` の文書の側（front_matter、documents、copies、forbidden_strings、reference_allow、file_budget、include。1.x では measure_keep も）と、`extract/description.txt`、`extract/rewritten/`、`extract/own/` の決めを書く。表の形は tools/generate.py の頭の説明に合わせた。1章から8章は 1.x（本体 v2.1.1 から v2.5.0 までを元にした版）の記録で、2.0.0 からの作り方は9章にある。

## 1. 出力と大きさ（本体 v2.1.1 から作ったとき）

| 出力 | 字数（Python の len） | バイト（UTF-8） | 部品の数 |
|---|---|---|---|
| SKILL.md（front matter を含む） | 16,899 | 46,713 | 38 |
| references/rules.md | 32,131 | 88,665 | 29 |
| references/doc-types.md | 33,005 | 88,161 | 34 |

- SKILL.md の上限は 18,000字、目安は 17,000字。front matter は 481字（予算 500字）、description は 271字（上限 280字）。
- SKILL.md の内訳: A と A* の部品（本体の文をそのまま写したもの）7,478字、測定で外さない書き直しと mini だけの文 4,143字、測定で外せる部品 4,759字（6章の logic の直しで42字増えた）。
- 参照ファイルは、どちらも自前の目安の 90,000 バイトの内側にある。rules.md の余りは約 1.3KB なので、足すときは大きさを測ってから足す。
- `--drop stance` と `--drop step1` を `--measure-variant` で回すと、drop_with の部品も一緒に外れる。`--drop meaning-keep` は measure_keep なので止まる。

## 2. 部品の書き方

- 見出しの決め方、節の範囲、sha256 の取り方、置き換えと削除の当て方は tools/generate.py の頭の説明のとおり（当てる順は drop_lines、substitutions、heading_shift。部品の末尾の空行を落とし、部品どうしは空行1つでつなぐ）。
- 行を消すと空行が2つ続く所は、部品を分けて避けた。本体の h1 の下は、段落1と2（L13、L15）を `paragraphs` で取り、見出しは own の h1 に書いた。rules.md の「段落と文の論理構造（つながり）」は、r-logic（L87、L89）と r-logic-memo（段落3の L93-95）に分けた。
- `drop_lines` の pattern は、消す行の頭の字（12字から、ほかの行と重ならなくなるまで4字ずつ延ばしたもの）を `re.escape` した `^…` の形にした。本体でその行の頭が変われば数が合わなくなり、止まる。
- `class` は A（本体の文をそのまま。行を消すだけのものを含む）、A*（参照先や mini にない欄の名前だけを置き換えたもの）、B（書き直し）、C（参照ファイルへ移したもの）、own（本体に元がないもの）。
- description は `extract/description.txt` の1行（最後に改行）。front matter の metadata は、表の version と source から generate.py が作る。
- reference_allow は1つだけ。rules.md に写した本体 L181 の「原文が「■」「・」などの記号で見出しや項目を示している場合」で、原文の記号を保つ規則なので、本体の出力の節の名前ではない。

## 3. 測定で外す単位

- measure_keep（29個）: A と A* の部品、意味を守る文を書き直した部品（stance-keep、logic-keep、step1-keep、step4、step4-visual、step4-close）、手順と出力の形（step2-head、step2-steps、step3、output）、見出しと前書き（h1、h1-body、intro、steps-head、rules-head、rules-skill-head、dt-head、dt-notation）。
- SKILL.md の B の部品には drop_with を付け、rules.md と doc-types.md の同じ中身の部品が一緒に外れるようにした。測定の群は、次の SKILL.md の部品を `--drop` に並べれば作れる。

| 群 | `--drop` に渡す id | 一緒に外れる部品（drop_with） |
|---|---|---|
| G1（文末） | stance | r-stance、dt-intro-stance、per-6-stance |
| G2（つながり） | logic | r-logic、r-logic-memo |
| G3（主語） | subject | r-subject、r-gemini-head、r-gemini-1 |
| G4（比喩） | hiyu | r-hiyu、r-slop-1、r-slop-7、r-slop-8 |
| G5（決まった言い回し） | selflabel、noadd-residue、noun、copy、promo | r-selflabel、r-slop-2、r-noadd、r-slop-6、r-noun、r-slop-4、r-slop-5、r-copy |
| G6（文の長さ） | length | r-length、r-slop-9 |
| G7（書式） | heading、deco | r-heading、r-deco |
| G8（文書の種類と読者） | step1 | doc-types.md の dt-intro-types と、種類・分野・読者・書き手と読み手の34個（dt-script を含む）、per-6-stance |
| G11（直訳語） | calque | r-calque、step4-calque |

- G1 の言い切りの強さの文（強さを上げない、期限と必須の指示を弱めない、主語を足さない、依頼か説明か決まらない文）は stance-keep に、G2 の数と条件の文（条件・否定・因果・時系列・比重の範囲、見聞きした日時）は logic-keep に、G8 の意味の4点の記録と文の構造の点検は step1-keep に分けたので、群を外しても残る。
- G9（scripts なし）と G10（references なし）は、ファイルごと外す条件。どの SKILL.md の部品にも付いていない参照ファイルの部品（r-rephrase、r-slop-head、r-review-head、r-review-3、r-review-4）は、G10 でだけ外れる。
- 写しに残る指し先の欠け（v2.2.2 から作った写しを、見出しの名前で照らした。どれも外した群の節を、外さない部品が名前で指しているもので、外す群の性質上なくせない。指しているだけで規則は足さない。v2.1.3 の写しにも同じ種類の欠けがあった）:
  - G5: 「コピー調の抑制」4か所、「紹介記事・宣伝文の勢い」3か所、「内容に合わない大げさな名詞の整理」1か所。
  - G6: doc-types.md の「文長と読点の調整」3か所。
  - G7: 「案内用の見出し」4か所、「装飾記号の排除と太字の表示」2か所。
  - G8: rules.md から種類と分野の節へ9か所（「紹介記事・宣伝文（promo）」「エッセイ・小説（essay）」「業務・仕様・実務ドキュメント向け仕様」など）、SKILL.md から「書き手と読み手（ペルソナ）」1か所。
  - G9: SKILL.md と rules.md の mini_check.py と、その --source と --final。
  - G10: SKILL.md から references/ の2本と、その中の見出し（「言い直しテスト」「目で見る点検」など）。
  - G11: 見出しへの欠けはない。SKILL.md「Step 1」の6番目の「flag.txt の語は…直訳語と同じく書き直す」は残る（語の一覧の決まりで、直訳語の段落を指さない）。
  - G1: 見出しへの欠けはない（per-6-stance と dt-intro-stance も一緒に外れる）。
- `step4-words` は、mini_check が出す new_words、lost_words、markers を確かめる段落。外しても、step4-visual の目で見る観点に「元にない語と消えた語」が残る。

## 4. 本体から変えた所

- SKILL.md の見出しの名前は、h1（yomiyasu-mini）、Step 3（「検査」）、Step 4（「（Diff検査）」を外した）の3つだけを変えた。参照ファイルに古い名前を指す文はない。Step 5 は外した（D）。
- 参照ファイルの中の本体の中身への参照（SKILL.md 1章、2章 Step 1 の表、Step 1 の1、Step 2 の5、3章、構造点検、略した節の名前、slop-catalog.md、persona.md、audience.md、domains/、doc-types/、gemini-syntax.md の原則、rephrase-test.md、review-points.md）は、すべて mini の SKILL.md の見出しか、rules.md と doc-types.md の見出しに置き換え、substitutions に記録した。SKILL.md のあとのかぎかっこの名前は、どれも mini の SKILL.md の見出しと同じ文字列にした。
- 本体の道具を指す行と句（lint の規則の名前、diff の文体の硬化と勢い、`--doc-type`、「■ 」の節、references/lists、`yomiyasu-check: not_run`、fact-recovery-details.md、完了報告）は、drop_lines か置き換えで外した。rephrase-test.md の「diff は…意味が変わる恐れとして出す」の2か所は、mini_check が本体 diff の meaning_risks を同じ値で出す前提で `scripts/mini_check.py` に替えた。
- A* の置き換えは5つの部品にある。用途と表記の「資料も検査に渡します」（mini の検査は資料を受けない）、主語と目的語の L100 の persona.md 5章、擬人化の「（gemini-syntax.md 原則3）」、不増補の出力欄の「事実の確かめ」、言い直しテストの rephrase-test.md の2か所。どれも参照先か mini にない欄だけを替え、規則の文は変えていない。
- 本体の domains/tech.md の調査の出典（著者とリンク）は、本体のまま写した。調査の数字を出典なしで残さないため（v2.2.2 からの作り直しの前は外していた）。doc-types と persona の例の中の宛名や引用の印の名前は合成の例なので、そのまま写した。
- 初めの設計では output と step4 は own だったが、本体に元の節があるので rewritten にし、from で本体の節のハッシュを見張るようにした。本体に元のない h1、intro、step3、step4-words などは own にした。

## 5. スクリプトの側との取り決め

- copies は LICENSE.txt だけにした。取り出したコードに Unicode のデータ由来の表は入らないので、UNICODE-LICENSE.txt は入れない（NOTES-scripts.md 3章）。
- forbidden_strings は `yomiyasu-check: executed`、`yomiyasu-check: not_run`、`Co-Authored-By`、`Generated with` の4つ。生成する .md と .py の両方に当たる。
- SKILL.md の Step 3 は mini_check.py の CLI と状態の行（NOTES-scripts.md 5章）をそのまま書いている（`--source`、`--final`、片方だけの `-`、2行目と最後の行、ran、not_run の input と check_error、モデルが書く no_python と not_allowed）。scripts の側でこれが変わったら、own/step3.md と rewritten/output.md を直す。mini_check.py の文に `--source` と `--final` がないと、generate.py の参照の検査で止まる。
- SKILL.md が指すスクリプトは `scripts/mini_check.py` だけで、部品の mini_diff_N.py は名前で指していない。

## 6. 生成物を読み手として読んで直したところ

生成した SKILL.md と参照ファイル2つを通して読み、次の5か所を抽出表で直した（A と A* の部品は、本体の節と1行ずつ比べ、置き換えと削除が記録のとおりであることを確かめた。直したのは C と B の部品だけ）。

1. r-subject: 本体では同じ節の上の段落を指していた「上の『直前から同じ対象の話が続いて読み違えない文』」が、rules.md では指す先のない「上の」になっていた。「SKILL.md『主語と目的語の明確化』の『直前から…』」に置き換えた。
2. r-gemini-head: 「この文書は」は本体の gemini-syntax.md 全体を指していた。rules.md の中では「この節は」にした。
3. r-review-4: Python がないときの状態の行（reason=no_python）だけが書いてあり、SKILL.md Step 3 の「実行を断られたときは reason=not_allowed」と食い違っていた。断られたときの行を添えた。
4. aud-head: 「（『情報の不増補』）」は、doc-types.md の決まりでは doc-types.md の見出しを指すことになるが、その見出しはない。「SKILL.md『情報の不増補（足さない）』」にした。
5. logic（B）: 本体 L84 の「その分野で定着した複合語と、報告書・公用文・論文の正式な語は詰まりとして扱わない」が、SKILL.md にも rules.md にも残っていなかった。正式な語をほどく直しを止める規則なので、項目4に1文で足した（42字）。

## 7. 本体 v2.2.2 から作り直したときの決め

抽出の元を本体 v2.2.2（タグ v2.2.2、488dd37c0baa67ec65bf155aced9fa1a01d261e2）にした。v2.2.0 から作り直しかけた状態を読み直して確かめ、そこから続けた。1章から6章の数は v2.1.1 から作ったときのもので、v2.2.2 から作り直したときの数はこの章の表にある（2.0.0 の数は9章）。

### 7.1 生成の止まりと見直しの一覧

- 止まり（終了コード2）: r-calque の置き換え「印のついた語」→「型に当たった語」が、v2.2.1 の calques.md で4か所になった（4章の2行目に2か所、見出しの行、呼び名がそろわない行）。count を 4 にした。4か所とも、mini では lint の印ではなく型に当たった語として読めばよい文なので、同じ置き換えにした。
- 見直しの一覧（終了コード3）は4件で、どれも読んでから受け入れた。
  - front matter の from: 本体の metadata の version が 2.2.0 から 2.2.2 になっただけ。description は変わっていない。
  - step4-visual の from（本体の Step 5）: v2.2.1 で「残した印の語」を見て尋ねるか残す理由を書く文が足された。7.3 のとおり step4-visual を書き直した。
  - r-calque: v2.2.1 の4章の書き足し（意味の広い語に替えるだけにしない、見出しの印の語、その動作をする人、呼び名がそろわないとき）と、3章の flag.txt の語を広い言い方に替えない文、5章の例（入口の行の書き直しと、「全店舗に響く」の2行）。そのまま受け入れ、置き換えは上の回数の直しと、7.2 の見出しの行の置き換えだけを足した。
  - scripts の `_ExactSequenceMatcher`: v2.2.2 の diff の速さの直し（`_seeded` に `cap` を渡し、上限と同じ長さの段で最初に一致が見つかった所で止める。`_extend_seeds` をメソッドとして足した）。どちらもクラスの中なので、閉包に新しい名前は入らない。本体は出力が1字も変わらないことを確かめており、mini でも parity の試験で同じ値になった（7.5）。
- v2.2.0 で足された名前（`_FINAL_PERIOD_IN_QUOTE`、`_only_final_period_removed`。台詞の最後の「。」だけを外した組を問いの変化に数えない）は、v2.2.0 からの作り直しで閉包に入っていた。`diff` の見張りのハッシュの変化（words の引数と context.words を足しただけ）も受け入れてあり、check-cli が写している type_changes と meaning_risks の作り方は変わっていないことを本体の差分で確かめた。`_rule_candidates` は v2.1.3 から変わっていない。

### 7.2 v2.2.x の新しい材料の扱い

| 本体の材料 | mini での扱い | 理由 |
|---|---|---|
| references/calques.md（直訳語の対応表、v2.2.0、v2.2.1 で書き足し） | rules.md の「直訳語の見方と書き直し方」（r-calque、C）に全文を写し、SKILL.md Step 2 に短く書き直した段落（calque、B）を置く | 型、問い、書き直し方、例は推敲の質と意味の保持に効く本文なので、写す。lint の印を指す文は外し、印のついた語は型に当たった語と読む。mini にない slop-catalog.md 3章を指す句は「この型では見ない」だけを残す |
| calques.md 4章の見出しの行（v2.2.1） | 置き換えで「SKILL.md「案内用の見出し」と、この文書の「本文の節の細部」の同じ名前の節」を指す | 本文の語で項目名を作る決まり（v2.2.0 の見出しの比喩ラベルの行）は、mini の SKILL.md の短い「案内用の見出し」になく、rules.md の同じ名前の節（r-heading）にある |
| references/doc-types/script.md（v2.2.0） | doc-types.md の「台詞・脚本（script）」（dt-script、C）。SKILL.md Step 1 の種類の一覧は13種類で script を含み、種類の一覧の表（dt-table）にも script の行がある | 種類を決めたら読む節なので要る。lint で外す規則の行と、lint の規則の名前の句、fact-recovery-details.md を指す句は外した。dialogue_period の印の条件は、本体の lint と同じ値（台詞が10個以上、「。」で終わる台詞が半分以上）を目で数える条件に書き換えた |
| lists/katakana-terms.txt、lists/thin-evaluation.txt | 入れない | どちらも本体 lint が読む一覧で、mini には lint がない。ファイルの数を8個に保つ。rules.md のカタログ5章の行（評価を言い直すだけの文、意味の薄いカタカナ語）は、例の語を行の中に持っているので、一覧のファイルを指す句だけを外した |
| `.yomiyasu-words/` の allow.txt と flag.txt | SKILL.md Step 1 の6で、あればモデルが自分で読む。flag.txt の語は Step 2 の直訳語と同じ問いで書き直すか尋ね、Step 4 で残っていないかを目で見る | 一覧の扱いは書き手の決めなので、道具がなくても守れる。mini のスクリプトは一覧を読まないので、読んだとも数えたとも書かない |
| lint の info の規則（calque、metaphor_label、say_hedge、thin_evaluation、katakana_term、dialogue_period、narrative_density、copy_comma_noun、bare_verb_chain、project_term） | 規則の名前と「lint は〜の候補として出す」の文は、写した節から外した。直し方の文は残した | mini には lint がない。直し方は文として守れる。SKILL.md に入れたのは、本体 v2.2.0 の推敲の前後の比べ（自作の類例で、規則ごとに直せた件数を 2.1.3 と比べたもの）で直せた件数が増えた copy_comma_noun（4/8 → 8/8、copy に1文）と calque（24/40 → 31/40）。増えなかった metaphor_label（8/10 → 8/10）と bare_verb_chain（4/6 → 4/6）は rules.md の写しだけに置いた。obvious_property（1/3 → 3/3）は型の数が3つと少なく、SKILL.md の字数の目安もあるので、rules.md の「コピー調の抑制」の写しだけに置いた |
| check の kept_marks と「■ 残した印の語」（v2.2.1）、Step 5 の info の印の見直し（v2.2.0） | SKILL.md Step 4 の目で見る点検に1段落（step4-visual）。最終稿に直訳語と flag.txt の語が残っていれば Step 2 の問いで読み直し、書き直せなければ本文を残して尋ね、尋ねずに残すのは直訳語の定着した言い方と文字どおりの意味のときだけで理由を書く。「mini_check はこの語を数えないので、目で探します」と書く | mini には lint も check の記録もないので、数えた語の一覧は出せない。検査が見つけたとは書かず、目で見る観点として書く。review-points.md に足された「■ 残した印の語」の節は本体 check の出力の節の読み方なので写さず、中身は step4-visual と r-calque にある |
| SKILL.md Step 2 の直訳語の段落と v2.2.1 の calques.md 4章 | calque（B）に、意味の広い語（影響する、及ぶ）に替えるだけにしないこと、使う名前と動作に加えて動作をする人、前後の文と呼び名がそろわないときに尋ねることを足した | v2.2.1 で直した穴（H2、H3）は、本体では lint の印と check の「残した印の語」が手がかりになる。mini には印がないので、SKILL.md の本文にも短く置く |

### 7.3 rules.md を 100,000 バイトに収めた方法

- v2.2.2 の calques.md の書き足しで、rules.md は 101,669 バイトになった（v2.2.0 では 99,784 バイト）。
- 「文書の立場と文末」の細部（r-stance、4,242 バイト）を doc-types.md の最後に移し、見出しを1段上げた（heading_shift -1）。文書の立場は行き先と読み手で決めるので、書き手と読み手の節のあとに置いても読み方が変わらない。中身は1字も削っていない。
- あわせて直したもの: SKILL.md「文書の立場と文末」の細部の場所（stance）を doc-types.md にした。doc-types.md の頭（dt-head）に、SKILL.md「文書の立場と文末」の細部も置いていることを書いた。persona の6章の置き換え（per-6）で rules.md の「文書の立場と文末」を指していた所を、doc-types.md の見出し「文書の立場と文末」にした。
- ほかの案を採らなかった理由: カタログやrules.md の例を削ると、写した節の中身が減る。r-calque（8,966 バイト）や「目で見る点検」を移すと、文書の種類と読者の文書の中で話がずれる。書き直した部品を短くしても、rules.md の書き直した部品は r-review-head だけで、足りない。
- tests/test_limits.py の RealBundleTest に、参照ファイルが1本 100,000 バイト以下であることを見る試験を足した。

### 7.4 SKILL.md の字数

- 17,668字（上限 18,000字、目安 17,500字。7.7 の直しのあとの値）。v2.2.0 からの作り直しの途中は 17,479字だった。増えたのは step4-visual の残した語の段落と、calque の v2.2.1 の3点。重なる文を削って（step4-visual から直訳語の観点の句を外し、step4-words を1文にまとめた）増え方を抑えたが、目安を168字超えている。これより削るには意味を守る規則か、本体から写した A の部品を削ることになるので、目安を超えたままにした。
- v2.2.0 からの作り直しで、intro から「（どの版から作ったかは、先頭の metadata の source-tag にあります）」を外した（字数のため）。版は metadata の source-tag と source-commit に残る。
- front matter 471字、description 264字。

### 7.5 大きさ（v2.2.2 から生成し、7.7 の直しを入れたあと。Python 3.9.6 と 3.14.5 で同じバイト）

| ファイル | バイト | 字 | 部品の数 |
|---|---|---|---|
| SKILL.md | 48,710 | 17,668 | 41 |
| references/rules.md | 97,371 | 35,401 | 29 |
| references/doc-types.md | 97,181 | 36,239 | 40 |

ファイルの数は8個（SKILL.md、参照ファイル2つ、スクリプト4本、LICENSE.txt）で、file_budget と同じ。

### 7.6 測定で外す単位への影響

- calque（SKILL.md、B）は drop_with に r-calque を持つ。測定の群では G11（calque だけを外す）にした。直訳語は v2.2.x の主な追加で、G3 や G4 に混ぜると効き目を分けられないため。
- r-stance は doc-types.md に移ったが、id で外すので、G1（stance）の drop_with はそのまま働く。G8（step1）の drop_with は dt-intro-types、dt-script、per-6-stance を含めて36個で、r-stance は含まない（G1 の部品のため）。

### 7.7 見直しのあとに直したところ

- 出力の雛形の「残したAIっぽいところ」の括弧を「残した前置きや結び、直訳語などがあるときだけ」に開いた。Step 4 の目で見る点検が、尋ねずに残した直訳語の理由をこの欄に書くよう求めているのに、雛形が前置きと結びだけに閉じていて食い違っていた（本体の雛形は「など」で開いている）。
- SKILL.md の直訳語の段落で、書き直しに使ってよい根拠を「原文や資料」から「原文、依頼、提供資料、文脈」にした。「情報の不増補」の根拠の4つと、本体の calques.md 4章にそろえた。
- 参照ファイルの1本 100,000 バイトの上限を tools/limits.py の REFERENCE_MAX_BYTES にし、files_problems で確かめるようにした。generate と build_zip が上限を超えた一式を止める。試験もこの値を使う。
- 測定の写しで、外した節を前書きや別の部品が指したまま残らないように、部品を分けた。配る一式の文は、下の言い直しのほかは前と同じ中身。
  - doc-types.md の前書き（dt-head）を、題と1文（dt-head）、種類・分野・読者・書き手と読み手の節の出どころ（dt-intro-types、step1 の drop_with）、最後の「文書の立場と文末」の出どころ（dt-intro-stance、stance の drop_with）、指し方の段落（dt-notation、measure_keep）に分けた。dt-notation の見出しの例と、rules-head の写した節の一覧は、どの写しでも外れない書き方にするため外した。
  - per-6（本体の persona.md 6章）の最後の項目は、本体の本文の「文書の立場と文末」の3つの文を指す（本体 v2.2.2 の SKILL.md の44行目、65行目と、40行目の「誰が、誰に、何のために…」。指し先は本体でも正しい）。mini ではこの節が SKILL.md の stance（書き直し）と doc-types.md の r-stance（44行目と65行目を含む細部）に分かれているので、項目を per-6-stance に書き直して分け、どちらの節かを書いて指した。stance と step1 の drop_with に入れ、G1 と G8 で一緒に外れる。一度、本体の指し先が古いと読み違えて別の節を指したが、本体の SKILL.md にあることを確かめて戻した。
  - Step 4 の目で見る点検（step4-visual）を、観点の段落（step4-visual）、直訳語の段落（step4-calque、calque の drop_with）、最後の「直すのは1回だけ」（step4-close、measure_keep）に分けた。G11 で直訳語の段落が「Step 2 の問い」を指したまま残らないようにするため。
- 本体の domains/tech.md の調査の出典（著者とリンク）を、本体のまま写すようにした（dom-tech の置き換えを1つ外した）。

## 8. 本体から写していないもの

1.2.0 までの記録（2.0.0 では、ここに挙げたものの多くを写した。9章）。部品ごとの扱いは extract/table.json の各部品の class と note にある。写していないもの（D）は次のとおり。

- 本体の道具に関わる手順と欄: SKILL.md Step 3 の check の CLI（run、--stdin、--stance、--fact-gaps、--material、--doc-type、--reader）、Step 5「提出の前の照合」（verify、ハッシュ、記録、--no-record）、出力の雛形の「事実の確かめ」「硬化の検査」「勢いの検査」「見直し候補」と verify の行、lint の規則の名前と「lint は…候補として出す」の文、diff の文体の硬化と勢い。mini には lint も check の記録もない。Step 5 のうち、残った直訳語と flag.txt の語を見直す確かめは、Step 4 の目で見る点検（step4-calque）に書き直した。
- 本体 v2.4.0 と v2.5.0 で diff と check に足された節: 原文にない人や担当を足した文の候補（v2.4.0）と、見出しの形が変わった所と読点が増えた推敲を示す節（v2.5.0）。mini の検査は意味が変わる恐れだけを本体と同じ値で出す。v2.5.0 の2つの節は、入れると検査のスクリプトがもう1本要り、配るファイルが8つを超える。
- 本体 v2.5.0 の SKILL.md の、検査のスクリプトの呼び出し方の決まり（python3、python、py -3 の順に試す）と、front matter の allowed-tools。mini はスクリプトの名前と呼び方が本体と違うため。
- 本体 SKILL.md「情報の不増補（足さない）」の、相対の日付（昨日、先週）に日付を添える段落。本文に足す規則で、本体では check の「資料にない数値・名前」と組んで働くため。
- references/fact-recovery.md と fact-recovery-details.md（資料と会話から事実を補う、直す）。check の --fact-gaps と「事実の確かめ」の欄に頼る仕組みなので、mini は資料から事実を補ったり直したりしない。
- references/lists/ の語のファイル8個（diff が読むのはそのうち5個）。本体の lint と diff が読む一覧で、mini には lint がない。rules.md のカタログの行は例の語を行の中に持っている。
- references/slop-catalog.md の3章（2026年急増語）。lint の語彙と同じ一覧で、大きさの余りを残すため。v2.5.0 で足された10章（2026年に見つかった言い回し）も写していない。lint が `ai_phrase` と `calque` の型3で出す候補の扱いを並べた章で、mini には lint がないため。
- references/gemini-syntax.md の調査の節と原則2〜14。SKILL.md 1章と、rules.md に写した節と重なる。写したのは頭と原則1（SKILL.md が「例は原則1」と指す先）だけ。
- references/persona.md の1章（いつ読むか）と3章（決め方）、references/audience.md の1章、3〜5章、11〜14章。読むときと決め方は SKILL.md の Step 1 にあり、audience.md 13章の表は SKILL.md の種類の表と重なる。ほかは読者像の書き方と例。11章に v2.5.0 で足された初心者向けの口調の項目も、参照ファイルの上限（100KB）に入らないので写していない。
- references/review-points.md の1章と2章（本体の check の出力の読み方）。
- assets/ の画像と .codex-plugin/plugin.json。

## 9. 本体 v3.0.0 から作り直したとき（2.0.0）

抽出の元を本体 v3.0.0（タグ v3.0.0、7b212ff2f037953b8c233ae315e5c08e7fc36da6）にし、mini の版を 2.0.0 にした。本体 v3.0.0 では SKILL.md が作り直され（front matter を含めて15,656字。1章 基本原則、2章 実行手順の Step 1〜5 と「実行するコマンド」、3章 出力フォーマット）、mini の上限の 18,000字に収まる大きさになった。そこで 1.x の作り方（本体の節を短く書き直し、細部を rules.md に移す）をやめ、2.0.0 では次のように決めた。

- SKILL.md は本体の SKILL.md を節ごとに写し、mini にない道具（lint、check の run と verify と記録、フック、--fact-gaps、--material、--doc-type、--reader、--stance、本体の allowed-tools のスクリプト、`yomiyasu-check:` の状態の行）を指す所だけを替える。替えた所は、どれも抽出表の置き換えか削除、書き直しの部品として記録した。
- 参照ファイルも本体のファイルの名前のまま写し、mini にないファイルと道具を指す所だけを替える。種類ごとの13個と分野ごとの3個のファイルは、それぞれ doc-types.md と domains.md の節にまとめた。

1.2.0 の抽出表のまま（source だけを v3.0.0 にして）生成すると118か所で止まった（SKILL.md の見出しが見つからない所が26、段落が足りない所が2、置き換えと削除の回数が合わない所が90）。抽出表の文書の側は作り直し、1.x の書き直しの部品（stance、logic、subject など27個）と自前の部品（rules-head、step3 など9個）のファイルを消した。

### 9.1 SKILL.md

部品は29個（own 2、A 18、A* 6、B 3）。本体の見出しの名前は、h1（yomiyasu-mini）のほかは変えていない。参照ファイルの中の SKILL.md「…」の指し先は本体の見出しのままで、生成の参照の検査で行き先の語句があることを確かめた。

- own: h1 と、すぐ下の前書き（intro。mini が何か、書き替えたのは本体の道具を使う所とまとめた参照ファイルの場所であること、細部が references/ にあること、意味を守る規則を SKILL.md に置いているので参照ファイルを読めなくても推敲できること）。
- A*（本体の文に置き換えか削除だけを当てた部品）:
  - h1-body（名前だけで呼ばれたときの段落）: 呼び名「/yomiyasu」「$yomiyasu」を mini の名前にし、「yomiyasu が作った抜き書き（最終稿の名前.material.txt）」を除く句を外した。mini は抜き書きのファイルを作らない（9.2 の fact-recovery.md）。
  - hiyu-personify（比喩動詞の具体化と擬人化の解消）: 節の最後の「次の直しは、lint に出なくても当てます。」を外した。mini には lint がなく、続く節はどれも目で探して当てるので、この断りが要らない。
  - step1（Step 1: 種類と読み手）: 種類と分野の参照ファイルの場所（`references/doc-types/<種類>.md` を doc-types.md のその種類の節に、`references/domains/` の該当するファイルを domains.md の該当する節に）。
  - commands（実行するコマンド）: 状態の行の名前（yomiyasu-check を yomiyasu-mini-check に）と、目視の点検の観点の場所（review-points.md 4章）。python3、python、py -3 の順に試す決まりと、cd、&&、出力のリダイレクトを付けない決まりは本体のまま。
  - step4（Step 4: 読み手として読み、候補を確かめる）: 検査の名前（diff の候補、Step 3 の run）を mini_check にした。
  - output（3章）: 雛形の確認の記録のうち、mini_check が出さない「硬化の検査」「勢いの検査」「見直し候補」の行を外し、「実行した検査」「実行しなかった検査」を mini_check に、最後の行を最後に実行した mini_check の出力の2行目にした（理由の no_python、not_allowed、check_error は本体のまま。新規作成で mini_check を実行しなかったときは書かないと添えた。9.5）。check の「完了報告」の句と、`mode=compose` の行を外した。本文のあとの欄の見出しを雛形の字のまま書く決まりは残した。「yomiyasu で整えた」は「yomiyasu-mini で整えた」にした。
- B（書き直し。from で本体の節のハッシュを見張る）:
  - step2-lint（Step 2 の見出しと1）: 本体の1は原文に lint をかける手順（CLI、--doc-type、指摘の見方）。mini では、型を拾うスクリプトがないこと、型は2のあとで本文から目で探すこと、型に当たっても直す合図ではないこと、直訳語の2つの問いと slop-catalog.md 10章の問いを書いた。2〜4は本体の行のまま（step2）。step2 に join "tight" を付け、本体と同じく1〜4を空行なしで続けた（9.5）。
  - step3（Step 3: 検査）: mini_check の CLI（--source と --final、ファイルを書けないときと、ファイルが mini_check の読まない場所（作業フォルダの外か、作業フォルダから下の点で始まる名前のファイルやフォルダの中）にあるときだけ使う --stdin の形と例。9.6）、資料・立場・種類・読み手を受け取らずファイルを書かないこと、新規作成では実行せず状態の行も書かないこと、状態の行（ran、meaning_risk=、counted=、not_run の input と check_error）、候補の見方の場所（review-points.md 2章）。最終稿を別のファイルに保存すること、Bash から CLI を直接呼ぶこと、返答の本文を渡した最終稿と同じにすることは本体のまま。
  - step5（Step 5: 提出の前の照合）: 本体は lint の info の指摘と、run と verify の「残した指摘の語」、verify のハッシュの照合、--no-record。mini では、最終稿に残った1章の型に残す理由があるかの確かめ（本体の最初の文から lint を外した形）、残った直訳語と flag.txt、flag-patterns.txt の語を目で探して Step 2 の問いで読み直す確かめ（mini_check は数えない）、地の文の読点の数の比べ（本体の pause_comma の句は外した）、原文のファイルを更新する依頼なら最終稿を写すこと、mini_check のあとに本文を変えたらやり直すことを書いた。
- 本体の文で、1.x では外していたが 2.0.0 で写したもの: 「情報の不増補（足さない）」の相対の日付に日付を添える文、Step 2 の3の事実の確かめ（`references/fact-recovery.md` を読む文）、3章の雛形の「事実の確かめ」の欄、「実行するコマンド」の python3、python、py -3 の順。どれも本体の道具を指していないので、そのまま写した。
- front matter: 本体と同じ位置（license のあと）と形で allowed-tools を足した。mini_check.py を python3、python、py -3 で呼ぶ3つだけ。tools/generate.py の front_matter に allowed_tools を足し、`Bash(<python3|python|py -3> ${CLAUDE_SKILL_DIR}/scripts/<名前>.py *)` の形（引数の語を並べた形と、最後の「 *」のない狭めた形も書ける。9.5）と、指すスクリプトが配る一式にあることを確かめるようにした（front matter の上限は、このために作り直しの前に 500字から 800字に上げてある）。description は 1.2.0 のまま（本体の description は v2.5.0 から変わっていない）。
- 字数（9.6 の直しのあと）: ファイル全体 15,215字（上限 18,000字）、front matter を除いた本文 14,557字（Microsoft の上限は2万字未満）、front matter 658字（上限 800字）、description 265字（上限 280字）。UTF-8 で 40,197バイト。測った一式（9.5 のあと）は 15,204字。

### 9.2 参照ファイル

| 出力 | 本体の元 | 部品 | バイト | 字 |
|---|---|---|---|---|
| references/audience.md | audience.md（13章を除く） | 14 | 16,986 | 6,966 |
| references/calques.md | calques.md | 1 | 13,985 | 5,224 |
| references/doc-types.md | doc-types/ の13個（見出しを1段下げた） | 14 | 40,967 | 15,961 |
| references/domains.md | domains/ の3個（見出しを1段下げた） | 4 | 21,646 | 7,766 |
| references/fact-recovery.md | fact-recovery.md | 1 | 16,716 | 6,160 |
| references/fact-recovery-details.md | fact-recovery-details.md（8章を除く） | 5 | 15,148 | 5,958 |
| references/gemini-syntax.md | gemini-syntax.md | 1 | 58,012 | 21,346 |
| references/persona.md | persona.md（そのまま） | 1 | 23,979 | 8,835 |
| references/rephrase-test.md | rephrase-test.md | 1 | 9,475 | 3,597 |
| references/review-points.md | review-points.md（1章と、2章の mini_check が出さない節を除く） | 6 | 14,741 | 5,363 |
| references/slop-catalog.md | slop-catalog.md | 1 | 49,076 | 18,194 |

- 章の番号は本体のまま（review-points.md は2章から、fact-recovery-details.md は本体と同じく5章から）。ほかのファイルが「〜.md N章」で指す先を変えないため。doc-types.md と domains.md は、自前の題と前書き（dt-head、dom-head）のあとに本体のファイルを見出しを1段下げて並べた。種類の節の見出しは本体の題のまま（「PR説明（pr）」のように種類の値を含む）で、SKILL.md の Step 1 の「その種類の節」はこの見出しで探せる。順は SKILL.md の種類の並びと同じ。
- 写していない章と節:
  - audience.md 13章（種類と外す規則の全体の表）: lint が種類ごとに外す規則と、diff の硬化と勢いの検査の種類ごとの扱いを並べた章。mini には lint もこの2つの検査もない。種類ごとの普通な書き方は doc-types.md の各節の1章にある。
  - fact-recovery-details.md 8章（check への渡し方と出力の見方の細部）: check の資料の区切りの行、run --stdin、照合の節の読み方、--no-record の章。mini_check は資料を受け取らない。
  - review-points.md 1章（check の出力の始めの行）と、2章のうち mini_check が出さない節（直した箇所、残した指摘の語、原文にない人や担当を足した文、見出しの形が変わった、読点が増えた、文体の硬化、勢い、慎重な言い方、動かしてはいけない値、敬語の度合い、文体の切り替え、表現・書式の見直し候補、資料との照合、全文差分）。2章の「■ 差分の見直し候補」は、見出しを mini_check が出す節の名前にし、mini_check が出す3つの項目（言い回しの種類の増減、文の種類を表す語、元にない語と消えた語）だけを残した。
  - doc-types/ の各ファイルの「lint で外す規則」の行と、mail と paper の3章の diff の検査の項目（敬語の度合い、動かしてはいけない値、勢い、慎重な言い方、文体の硬化と勢い）。paper の引用の書き方の項目は、mini_check の「意味が変わる恐れ」にも出るので、項目の段を上げて残した。
  - lists/ の8個: 本体の lint、check、diff が読む語の一覧。mini_check が取り出した diff の定義は、一覧のファイルがなければ定義の中の同じ一覧（BUILTIN_LISTS）を使う。v3.0.0 でも、diff が読む5つの一覧（fact-gaps、feelings、hedges、intensifiers、nominalization）のファイルの中身が BUILTIN_LISTS と同じであることを確かめた（lists/ は v2.5.0 から変わっていない）。カタログの行は例の語を行の中に持っているので、一覧のファイルを指す句だけを外した。
- 主な置き換え（どれも表の substitutions と drop_lines にある）:
  - 種類と分野のファイル（doc-types/<種類>.md、domains/<分野>.md）は、doc-types.md「PR説明（pr）」、domains.md「技術記事・エンジニア発信向け仕様」のように、まとめたファイルの名前と節の見出しの語句で指した。生成の参照の検査が、行き先のファイルにその語句があることを確かめる。
  - lint の規則の名前と「lint は〜の候補として出す」の文、lint の指摘を前提にした句は外した。calques.md の「指摘の出た語」は「型に当たった語」と読み替えた（4か所）。slop-catalog.md 10章の言い回しの表は、mini では目で探す言い回しとその問いとして残し、規則の名前を外した（calque の型3は「直訳語の型3」と書いた）。script の台詞の句点は、lint の dialogue_period の条件（台詞が10個以上、「。」で終わる台詞が半分以上）を目で数える条件にした（1.2.0 と同じ）。slop-catalog.md 6章の「lint はこの文に指摘を出さないので、指摘の出ない「と言えるでしょう」は直さない。」は、lint の指摘で直す範囲を決める文なので外した（残す文は前の文にある）。
  - diff の候補を指す文は、mini_check が同じ恐れを出すもの（否定対比の逆転、約束、因果、引用の書き方、補足と訂正）は mini_check にし、mini_check が出さない検査（文体の硬化、勢い、慎重な言い方、敬語の度合い、動かしてはいけない値、読点の増加）の文は外した。
  - 「`--fail-on=meaning-risk` に数える／数えない」は「状態の行の `counted=` に数える／数えない」にした。mini_check の状態の行の counted= は、本体の fail_on_count と同じ数（SKILL.md の Step 3 には「数える種類の件数」と書き、どの種類を数えるかは review-points.md 2章に任せた）。文書の種類で数え方が変わる文は外した（mini_check の CLI は種類を受け取らないので、その数え方にならない）。
  - fact-recovery.md 2章: 抜き書きは内部メモにし、ファイル（最終稿の名前.material.txt）に書かないことにした。check に抜き書きを渡す手順（5. run --material）と区切りの行の例を外した。check の照合の出力を読む手順（6）は、自分で補った値と名前が mini_check の「意味が変わる恐れ」か「元の文にない語」に出たら抜き書きと読み比べ、mini_check は資料と照らさないので候補に出ない値と名前も読み比べる手順にした。手順の番号は1〜7に詰めた。4章の、抜き書きを check に渡したときの確認の記録の行を外した。fact-recovery-details.md 9章の「照合の見張りがない」は「検査の見張りがない」に、verify は最後の mini_check に、check の --new-run は mini_check の --source に、区切りの行つきの抜き書きは出典を書いた抜き書きにした。
  - review-points.md の「資料にない数値や名前」（check の照合）は外した。2章の「見直し候補にとどめる」（2か所）は「候補に出るが、状態の行の `counted=` には数えない」にした（mini には見直し候補の行がない）。4章の確認の記録は「実行しなかった検査: mini_check（…）」と mini_check の状態の行にし、実行を断られたときの `reason=not_allowed` を添えた（SKILL.md の雛形の理由と合わせる。1.2.0 と同じ）。新規作成では mini_check を実行しないので、状態の行を書かないと添えた。
  - スキル自身を指す「yomiyasu」は yomiyasu-mini にした（promo の「yomiyasu は事実を確かめられない」、fact-recovery-details.md 9章の2か所）。fact-recovery.md 2章の「前の回の yomiyasu の最終稿と抜き書き（.material.txt）」は「前の回の yomiyasu と yomiyasu-mini の最終稿と、yomiyasu の抜き書き」に、fact-recovery-details.md 5章の「yomiyasu の語（事実の穴、check、材料）」には mini_check を足した（どちらも使わないもの、書かないものを挙げた文で、本体の出力と mini 自身の出力の両方に当てはまる。9.5）。
  - gemini-syntax.md 原則14 の、本体の静的検査（lint の太字の検査）の断りを外した。残る文は検査を主語にしていたので、「区切り記号の分類を比べるだけでは、表示が一致するとは限らない」と主語のない形に直した。domains/tech.md の「lint の `bold_not_rendered` の指摘と」も外した。
  - essay と promo の「完了報告の最後（確認の記録の下）」は「確認の記録の下」にした（完了報告は本体の check の呼び名）。
- reference_allow は20個（理由は表にある）。SKILL.md の章と Step を番号で指す本体の句（「SKILL.md 2章 Step 1」「SKILL.md 1章の」など。mini の SKILL.md も同じ章と Step を持つ）、SKILL.md の場所を指す句（「SKILL.md のあるフォルダ」）、本体の句で SKILL.md の文の言い方を少し変えて指すもの（「SKILL.md の「説明に活かす」」）、指示のファイルの例（AGENTS.md、CLAUDE.md）、合成の例のファイル名（harune/retry.py）、CommonMark の用語（delimiter run）、原文の記号を保つ規則の「■」。

### 9.3 1.x から変えた決め

- 参照ファイルは rules.md と doc-types.md の2個から、本体の名前のまま11個にした。配るファイルは8個から17個（SKILL.md のほかに16個。Copilot Cowork の上限は SKILL.md のほかに20個）。file_budget は17。
- 1.x で写していなかった本体の材料のうち、2.0.0 で写したもの: fact-recovery.md と fact-recovery-details.md（Step 2 の3が指す。1.x では check の --fact-gaps と照合に頼る仕組みとして外していた）、相対の日付の文、slop-catalog.md の3章と10章、gemini-syntax.md の調査の節と原則2〜14、persona.md の全章、audience.md の13章のほかの章、review-points.md の2章の「意味が変わる恐れ」。どれも参照ファイルの目安（1本 100,000バイト）に収まる。
- 事実を補う決まりは、本体では check の資料との照合が見張り、Python を実行できないときは補わない（fact-recovery-details.md 9章）。mini_check は資料と照らさないので、2.0.0 では mini_check の出力（意味が変わる恐れと元の文にない語）と抜き書きを読み比べることを見張りにした（9.2）。Python を実行できないときに補わない決まりは本体のまま。
- 測定で外す単位（measure_keep と drop_with）は使わない。2.0.0 では群を外す測定をしないので、抽出表から外した。tools/generate.py の --drop と --measure-variant は、試験用の見本が使うのでそのまま残る。
- 3章の雛形の「事実の確かめ」の欄は写した（1.x では外していた）。確認の記録の「硬化の検査」「勢いの検査」「見直し候補」の行は、1.x と同じく写していない。

### 9.4 大きさ（本体 v3.0.0 から生成し、9.5、9.6、9.7 の直しを入れ、型注釈に合わせたあと。Python 3.9.6 と 3.14.5 で同じバイト）

| ファイル | バイト | 字 |
|---|---|---|
| SKILL.md | 40,197 | 15,215 |
| references/（11個） | 280,731 | 105,370 |
| scripts/mini_check.py | 88,021 | 74,206 |
| scripts/mini_diff_1.py | 87,268 | 85,028 |
| scripts/mini_diff_2.py | 89,922 | 82,964 |
| scripts/mini_diff_3.py | 89,372 | 73,518 |
| LICENSE.txt | 1,064 | 1,064 |

合わせて17個、676,575バイト（SKILL.md のほかは16個、636,378バイト）。参照ファイルの1本ずつのバイトは 9.2 の表にある。スクリプトの詰め方を変えた理由と、本体 v3.0.0 の型注釈に合わせて作り直したこと、文字コードの宣言を足したこと（スクリプトの大きさが変わった）は NOTES-scripts.md 8章、8.3、8.4。

### 9.5 見直しのあとに直したところ

作り直したあとの反証（中身が本体のとおりか、一式と上限とスクリプト）と、自動のセキュリティの見直しで出た指摘を直した。

- 原文も最終稿もファイルにできないとき（貼られた原文で、ファイルに保存しないよう頼まれたときなど）の扱いが SKILL.md になかった（1.x の「片方だけを `-` に」では両方を標準入力にできない）。mini_check に、本体の run --stdin と同じ区切りの行（`<<<yomiyasu:original>>>` と `<<<yomiyasu:final>>>`）で原文と最終稿を1つの標準入力にまとめる --stdin を足し（資料は受け取らない）、Step 3 を本体と同じく「ファイルを書けないときだけ --stdin」の形にした。片方だけを `-` にする形は CLI に残したが、SKILL.md には書いていない。
- allowed-tools で mini_check.py を引数を問わず事前に許しているので、確認なしに、どのパスのファイルでも mini_check に読ませられた（中身は「元の文にない語」などとして出力に出る）。mini_check は、realpath で作業フォルダの外になるパスと、作業フォルダからの相対で点で始まる部分（.env、.git/ など）を含むパスを読まないようにした（reason=input。案内に --stdin で渡すことを書く）。外のファイルを検査するときは、モデルがファイルを読んで（そこで利用者の確認がある）--stdin で渡す。Step 3 にもこの2つと --stdin を使う場面を書いた。allowed-tools は残した。
- mini_check の人向けの出力の「--fail-on には数えません。」（本体の diff の文。--fail-on は本体の CLI の名前）を「状態の行の counted= には数えません。」に替えた（NOTES-scripts.md 8章）。
- 新規作成で mini_check を実行しなかったときに状態の行を書かない決まりが、Step 3 にしかなく、雛形と review-points.md 4章と食い違っていた。雛形の最後の行と 4章に添えた。
- Step 5 が、本体の最初の文（最終稿に残った指摘に残す理由があるか）を落としていた。lint を外した形「最終稿に残った1章の型に、残す理由があるかを確かめます。」を頭に置いた。
- 前書きの「本体にしかない道具を使う所だけを書き替えた」は、参照ファイルの場所の置き換え（Step 1、doc-types.md と domains.md の節）と合わないので、「書き替えたのは、道具を使う所と、まとめた参照ファイルの場所」にした。「実行するコマンド」の目視の点検の観点の場所（review-points.md 4章）は、道具を使えないときの手順の一部として足したもので、表の commands の置き換えにある。description の「エージェントの指示で」（本体は「CLAUDE.md、AGENTS.md、カスタム指示などで」）は、mini の名前にすると 280字を超えるための 1.x からの書き替え。
- Step 2 の1（mini の文の部品）と2〜4（本体のままの部品）の間に、部品の継ぎ目の空行が入っていた。tools/generate.py に part の `join: "tight"`（前の part との間に空行を入れない）を足し、step2 に付けた。
- review-points.md の「見直し候補にとどめる」、fact-recovery.md と fact-recovery-details.md の mini 自身の出力、gemini-syntax.md 原則14 の主語の落ちた文（9.2）。
- tools/limits.py: スクリプトの検査が import の名前しか見ていなかったので、ファイルを書くモードの open、os の書き込みと別のプロセスの関数（system、popen、exec と spawn で始まるもの、remove、rename、replace、mkdir など）、名前を文字列で渡す読み込み（__import__、import_module）を AST で探すようにし、使わないモジュールに shutil、tempfile、pathlib などを足した。取り出す定義は本体の版が上がるたびに名前の閉包で選び直すので、書き込みが入れば生成が止まる。tools/generate.py の allowed-tools の形は、引数の語（英数字と . _ = -）を並べた形と、最後の「 *」のない狭めた形も書けるようにした（今の SKILL.md は「 *」の形のまま）。

### 9.6 測ったあとの見直しで直したところ

51本×3回の測り（measurement/README.md）は 9.5 の直しのあとの一式で行った。測ったあと、公開する文書の確かめ（記録との突き合わせ、本体 v3.0.0 の yomiyasu での推敲と check の run と verify、文書どうしの食い違い）と、9.5 のコードの見直しで出た指摘を直した。

- SKILL.md の Step 3: --stdin を使う場面が「ファイルを書けないときと、ファイルが作業フォルダの外にあるとき」だけで、点で始まる名前のファイルやフォルダの中（.github/ の PR のひな形など）が抜けていた（mini_check はそこも読まず、案内で --stdin に回す）。「mini_check の読まない場所（作業フォルダの外か、作業フォルダから下の点で始まる名前のファイルやフォルダの中）」にし、あとの段落の同じ断りを外した。「作業フォルダから下の」は、作業フォルダそのものが点で始まる名前のフォルダの下にあるとき（.claude/worktrees/… など）に、自分のファイルまで読まれないと取らないため。
- mini_check: 空の最終稿（空白と改行だけを含む）と、原文と最終稿が同じファイル（ハードリンクを含む）を、本体の run と同じく検査しない（reason=input）。中か外かを綴りでなくフォルダそのもの（stat）で決める（macOS の NFC と NFD、大文字と小文字の違いで中のファイルを外と取り違えていた）。たどれないほど長いシンボリックリンクの鎖を入力の誤りにする（Python 3.9 で RecursionError のまま終わっていた）。通常のファイルでないもの（FIFO や装置のファイル）は、開くと止まるので開かずに入力の誤りにする。ファイルの番号（st_ino）が 0 の環境では、stat で同じフォルダかを決められないので綴りで比べ、同じファイルかも同じとは言わない。人向けの出力の「--fail-on には数えません。」の替えを、候補の行の決まった文だけにした（引いた本文の同じ字まで替えていた）。NOTES-scripts.md 8.2。
- 測った153回のそれぞれの最後の mini_check の呼び出しを、その回の作業フォルダの原文と最終稿の写しで同じ引数のまま動かし、出力を記録と比べた。測った一式は153回とも記録と同じ出力に、直したあとの一式は、状態の行の base= の値のほかは153回とも記録と同じ出力になった（公開のときに抽出の元のコミットを付け直すまでは base= も同じ）。直した入力の確かめに当たる場面は、測った153回にはなかった。
- tools/generate.py: allowed-tools の形を fullmatch で確かめる（末尾の改行を通していた）。狭めた allowed-tools の引数の語を mini_check の引数の形で確かめる（--json=1、値でない語、英小文字で始まらないオプション、空の値、最後の「 *」もない --source と --final を止める）。join "tight" の part の前の part だけを外す測定用の写しを止め（別の節の続きになる）、最初の part の join と、外す part の join の値も確かめる。
- tools/limits.py: 書き込みと別のプロセスの呼び出しの検査に、getattr(os, …)（名前が定数で、使ってよい関数のときは除く）、vars(os)、os.__dict__、os.path.os、* や ** で渡した open、builtins.open と io.FileIO と別の名前で読み込んだ open、import os.path、sys.modules の決まった名前、文字列を渡した exec と eval を足し、使わない os の関数に utime、fdopen、fchmod、fchown、pwrite、writev、sendfile、chflags、setxattr などを足した。os.sep のような値の属性はたどらない（os.sep.replace を os.replace と取り違えない）。docstring の日付を外した。
- 文書: README の「なぜ作ったか」の最後の段落（本体を削らなかった理由は、v3.0.0 で SKILL.md が作り直されたので当たらない）、allowed-tools の断り（引数のパスを確かめるだけで、標準入力は読む）、語の一覧の allow.txt の扱い、SKILL.md で替えた所に前書きと description を足した。.zip の「根」を「ルート」に、ソフトウェアの「版」を「バージョン」にした（本体 v3.0.0 の calques.md の型4。.zip の「ルート」は、ツールの説明と試験の文もそろえた）。前の測定の記録の extract/ への参照を、その版のタグの中のファイルに向けた（今の table.json には 1.x の部品の note がない）。

### 9.7 本体の flag.txt の使う語に合わせたとき

本体 v3.0.0 に、外部の PR #56 が入った。語の一覧の flag.txt の1行に `使わない語<TAB>使う語` と書けるようになり、lint が TAB の左だけを語として読んで、project_term の指摘の末尾に「使う語: 語 → 使う語」を添える。本体の SKILL.md は変わらず、references の calques.md（3章の1文と、4章の2つの項目）と review-points.md（2か所）に、使う語の扱いの文が入った。この本体から作り直すと、生成は参照の検査で1か所止まった（calques.md の4章に、本体 lint の規則の名前 project_term）。そこを直したあとの見直しの一覧は、calques の部品の1件だった。

- calques.md 3章の「替える名前が flag.txt の使う語、原文、依頼、提供資料、文脈のどれにもなければ」と、4章の「flag.txt の語を使う語に替えるときも同じ。」「直訳語を呼び名に替えるときと、flag.txt の語を使う語に替えるときには当てない。」は、lint を指していないので、本体の文のまま写した。
- calques.md 4章の「project_term の指摘の末尾に「使う語: 語 → 使う語」が出たときは、その使う語も名前に使える。その行の語が使う語と同じものを指すときは」は、lint の出力を前提にしている。mini には lint がなく、モデルが flag.txt をそのまま読む（SKILL.md の Step 1）。そこで「flag.txt の行が `使わない語<TAB>使う語` の形（`<TAB>` は実際のタブ文字。見直す語は TAB の左だけ）のときは、その使う語も名前に使える。本文の行で、見直す語が使う語と同じものを指すときは」に置き換えた。本体では lint が TAB の左だけを探すので、行の形をモデルに説明する文がない。mini ではモデルが行を読むので、行の形と、見直す語が TAB の左だけであることを書いた。本体の「その行」は lint の指摘が出た本文の行のことなので、「本文の行で」にした。続く「語を使う語に替えるだけでよい。別のものを指す行では使わない。」は本体のまま。「指摘の出た語」を「型に当たった語」と読み替えたとき（9.2）と同じく、決まりは残し、lint の出力を指す所だけを mini の読み方に替えている。
- review-points.md の2か所は、どちらも mini が写していない節（「■ 残した指摘の語」と「■ 表現・書式の見直し候補」。9.2）の中にあるので、mini の review-points.md は変わらない。後の節の「使う語に替えた所は、diff の「元の文にない語」や資料との照合の候補に出ても戻さない。」は、lint の指摘の見方を並べた項目の中の文で、mini には写していない。mini では、使う語に替えた所が mini_check の「元の文にない語」に出たら、SKILL.md の Step 4 のとおり、書き直す前の記録と比べて同じ働きと確かめられたときに残す。
- SKILL.md は変えていない（15,215字のまま）。Step 1 の flag.txt の文は本体の文のままで、本体もこの文を変えていない。
- 本体の lint、diff、check は、linked worktree に `.yomiyasu-words/` がなければ元の checkout の一覧を探すようになった。mini には語の一覧を読む道具がなく、SKILL.md の Step 1 は、本体と同じ文で、作業フォルダの git の最上位を見ると書いている。
- 大きさ: calques.md は 13,500バイト（5,023字）から 13,985バイト（5,224字）になった。配る一式のほかのファイルは、抽出の元のコミットの値のほかは変わらない。
- 51本×3回の測定（measurement/README.md）は、この置き換えの前の一式で行った。測った153回の作業フォルダに語の一覧はなく、Claude Code の記録では、calques.md を開いた回は0回だった（1回だけ、参照ファイルをまとめて grep した出力に、変わっていない行が1行出ている）。
