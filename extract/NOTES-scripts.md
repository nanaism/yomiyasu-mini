# スクリプトの抽出の記録（extract/scripts.json と extract/py/）

mini のスクリプトは、本体（初めは v2.1.1（fbe02c9）、今は v3.0.0（7b212ff））の `skills/yomiyasu/scripts/yomiyasu_diff.py` と `markdown_visibility.py` から、意味が変わる恐れ（meaning_risks）の検出に要る定義だけを取り出したものです。取り出した定義は元の字のままで、docstring とコメントを落とし、続く空行を1行にまとめています。生成は `tools/generate.py` が `extract/scripts.json` を読んで行います。

## 1. 抽出表 extract/scripts.json

- 書き方は `format "yomiyasu-mini-extract-scripts"`（1つの抽出をファイルの最上位に書く形）。`version` と `source` は table.json と同じ値にする（違えば生成が止まる）。
- `modules`: `vis`（markdown_visibility.py）と `diff`（yomiyasu_diff.py）。`from_modules` は、diff が vis から読み込む8つの名前（本体の try の中の from … import と同じ）。
- `roots`: 閉包の根の名前16個。meaning_risks のための12個（full_diff、_sentence_pairs、_Sides、normalize、decode_source、normalize_doc_type、_type_changes、_ExactSequenceMatcher、_meaning_risks、meaning_risks、FAIL_ON_KINDS、fail_on_count）と、下の2章で足した4個（_MARKER_REGEXES、CONTENT、_risk_section、_rule_lines）。
- `limits`: 部品1本の取り出した文は 80,000 バイトまで（`part_body_bytes`。2.0.0 で 84,000 に、さらに 87,000 に上げた。8.1、8.3）。頭の自前の文と CLI を足したファイルは 90,000 バイトまで（`file_bytes`）。どの部品に入れるかは、閉包を強連結成分の順に並べて前から詰めて決める（`packing "scc"`）。結果は MANIFEST.json に出る。
- `allowed_imports`: __future__、array、bisect、collections、difflib、hashlib、json、os、pathlib、re、sys、types、typing、unicodedata（__future__、pathlib、typing は 8.3 で足した）。
- `own`: 自前の文4つ（extract/py/）。`outputs` で、部品3本の頭に part-head と loader、mini_check.py の頭に check-head と loader、末尾に check-cli を置く。
- `names`: 閉包の名前の組618個と、それぞれの文の数と sha256。
- `watch`: 取り出さないが、変わったら見直しに出す名前2つ（diff と _rule_candidates）。check-cli がこの2つの手順を写しているため。

## 2. 「元の文にない語」「消えた語」「言い回しの種類の増減」を出すかの決め

決め: 出す。mini_check.py は、本体の diff() の meaning_risks に加えて、markers、new_words、lost_words、type_changes を、本体と同じ値で出す。

測った大きさ（docstring・コメント・空行を落としたバイト。設計の試作の数え方）:

| 足すもの | 足す大きさ | 入る名前 |
|---|---|---|
| meaning_risks だけ（もとの閉包） | 294,901 | 618定義 |
| markers、new_words、lost_words に要る名前 | 1,444 | MARKERS、_MARKER_REGEXES、CONTENT |
| 人向けの行（_risk_section） | 12,858 | _risk_line、_where、_modality_side ほか |
| 人向けの行（_rule_lines） | 2,987 | _rule_lines、bold_head、bold_lines |
| _rule_candidates をまるごと取り出す場合 | 43,375 | stance_flags、logic_points、bold_problems など78定義 |
| _hedges（出さない。下の注） | 2,001 | _hedges、_list_info |

部品への詰め方で比べた結果（1本の取り出した文を 80,000 バイトまで）:

| 案 | 取り出す文の合計 | 部品 |
|---|---|---|
| 採った案（markers、new_words、lost_words は check-cli で作る） | 312,015 | 4本（79,637 / 79,970 / 76,001 / 76,407） |
| _rule_candidates をまるごと取り出す | 353,962 | 5本。上限を 87,000 にしても5本 |

- markers、new_words、lost_words は、本体の `_rule_candidates` の「1. 種類ごとの数の増減」と「2. 元にない語・消えた語」の手順を check-cli に写して作る（約1 KB）。_rule_candidates をまるごと取り出すと、文末の立場、つながり、太字、構造の検査まで入り、4本に収まらない。
- 写した手順が本体とずれないように、`watch` に _rule_candidates と diff の sha256 を記録している。本体の版が変わってこの2つの中身が変わると、生成が見直しの一覧を出して止まる。
- 生成した4本の大きさ（v2.1.1 から生成、Python 3.9.6 と 3.14.5 で同じバイト）: mini_diff_1.py 82,175、mini_diff_2.py 82,354、mini_diff_3.py 81,272、mini_check.py 85,757（取り出した文は 79,611 / 79,618 / 78,429 / 74,360）。どれも 90,000 以下で、mini_check.py の余りは 4,243 バイト。
- 人向けの出力は、本体の `_risk_section` と `_rule_lines` をそのまま使うので、本体の diff のレポートと同じ文になる（例: 「数値が変わった（2行目）: 5日 → 10日」「■ 元の文にない語: 必須、火曜」）。`_rule_lines` は書き直した文だけを見る候補（つながり、文末の立場、太字）を出さない形（rewritten_only=False）で呼び、構造の候補は空にする。

注（_hedges を出さない理由）: 足す大きさは 2,001 バイトで入るが、次の3つの理由で出さない。
1. 本体の diff()["hedges"] には一覧の出どころ（`"list": "references/lists/hedges.txt"`）が入る。mini は references/lists/ を持たないので、同じ値にならない。
2. _hedges は _meaning_risks が途中で作る `sides.quiet_marks` を読むので、check() を meaning_risks() の呼び出しから diff() の中の手順の写しに変える必要がある。
3. SKILL.md の Step 4 はこの候補を使っていない。慎重な言い方は doc-types.md の paper の節で、目で見る観点として書いている。

## 3. Unicode のデータ由来のコード

取り出したコードに、Unicode のデータから作った表は入っていない。UNICODE-LICENSE.txt は要らない。

- 本体で Unicode のデータ由来の表は、yomiyasu_lint.py の絵文字の表（_EMOJI_DATA_VERSION とその下の表。「Derived from Unicode, Inc. data」の通知がある）だけで、lint は mini に入れていない。
- 取り出した yomiyasu_diff.py と markdown_visibility.py の定義には、この通知も、コードポイントの表を写したものもない。文字の分類は実行時に標準ライブラリの unicodedata（category、normalize）で取る。漢字の範囲の正規表現（`_K` など）と全角を半角にする対応（`_HALF_WIDTH`、0xFF01〜0xFF5E と 0x3000）は、ブロックの範囲を書いた式で、データのファイルから作った表ではない。
- そのため scripts.json の `unicode_notice` は null。

## 4. 自前の文（extract/py/）

- `part_head.py`: 部品の docstring と import。部品を読めないときは ImportError にする（_mini_on_error）。
- `loader.py`: 同じフォルダの部品を読む `_mini_load` と、名前を付け替える `_mini_bind`。
  - 場所は `__file__` の realpath から決める。スキルのフォルダをどこに写しても、作業フォルダがどこでも動く。sys.path は変えない。
  - 読み込みは compile と exec で行い、__pycache__ を作らない。
  - sys.modules の鍵は `yomiyasu_mini_<版>_<部品の名前>_<フォルダの場所と中身の sha256 の頭16桁>`。版の違う写し、中身の違う写し、別のフォルダの写しを、同じプロセスで混ぜない。同じフォルダの同じ中身は1回だけ読む（部品どうしが同じ _LAST_TYPE_RANGES を使うため）。
  - `__file__` がない実行（exec など）では「部品の場所が分かりません」の ImportError にする。
- `check_head.py`: mini_check.py の docstring、import、使い方の文、状態の行の作り方。部品を読めないときは、スクリプトとして実行していれば状態の行 `not_run reason=check_error` を出して終了コード3、モジュールとして読んでいれば ImportError。
- `check_cli.py`: `check(orig, rw, doc_type=None)` と CLI（2.0.0 で --stdin と読むファイルの場所の決まり（8.1）、空の最終稿と同じファイルと通常でないファイルを断る決まり（8.2）を足した）。

## 5. mini_check.py の使い方と状態の行

- `python3 scripts/mini_check.py --source 原文.md --final 最終稿.md [--json]`。`--source=…` の形も読む。
- `--source -` か `--final -` で、片方を標準入力から読む。両方を `-` にすると入力の誤り。
- `--stdin`（2.0.0）: 本体の run --stdin と同じ区切りの行で、原文と最終稿を1つの標準入力にまとめて読む。--source、--final とは一緒に使えない。
- 作業フォルダの外のファイルと、作業フォルダから下の点で始まる名前のファイルやフォルダの中と、通常のファイルでないもの（FIFO など）は読まない（2.0.0。reason=input）。
- `--help`（`-h`）は使い方だけを出し、状態の行を出さずに終了コード0。
- 状態の行は、出力の2行目と最後の行に同じものを出す。
  - 実行できた（1.0.0 の例）: `yomiyasu-mini-check: ran version=1.0.0 base=v2.1.1@fbe02c9 meaning_risk=<件数> counted=<本体の --fail-on meaning-risk に当たる件数>`。終了コード0（恐れの件数によらない）。
  - 入力の誤り（ファイルがない、UTF-8 でない、引数が足りない、使えない引数、両方が標準入力。2.0.0 から、--stdin の区切りの誤り、読まない場所のファイル、通常でないファイル、空の最終稿、原文と最終稿が同じファイルも）: `yomiyasu-mini-check: not_run reason=input`、終了コード2。
  - 部品の欠けや壊れ、検査の途中の誤り: `yomiyasu-mini-check: not_run reason=check_error`、終了コード3。
- `--json` では JSON だけを出す。`status`（ran か not_run）、`status_line`（上と同じ状態の行）、`version`、`source`（tag と commit）、`meaning_risk_count`、`counted`、`meaning_risks`、`markers`、`new_words`、`lost_words`、`type_changes`。
- 入力は本体と同じ decode_source で読む（BOM を外し、改行を LF にそろえる）。標準入力がバイト列を読めないときは文字列で読む（本体の _read_input と同じ）。
- 本体の `yomiyasu-check:` で始まる行は出さない。`--fail-on` は持たない（2.0.0 から、人向けの出力の本体の文「--fail-on には数えません。」も「状態の行の counted= には数えません。」に替えて出す）。

## 6. 本体と同じ値かの確かめ

tests/test_parity.py が、生成した mini_check.py の `check()` と本体の `diff()` を、同じ Python で比べる。比べる値は meaning_risks、markers、new_words、lost_words、type_changes と、--fail-on に当たる件数。JSON にして（sort_keys）完全に一致することを見る。CLI（`--final -` と `--json`）の値と、状態の行と終了コードも見る。

結果（v2.1.1 から生成した4本。Python 3.9.6 と 3.14.5 の両方で同じ結果）:

| 入力 | 文書の種類 | 比べた数 | 本体の恐れ | 数える恐れ | 食い違い |
|---|---|---|---|---|---|
| 本体の tests/corpus の組 | なし | 48組 | 20 | 13 | 0 |
| 本体の tests/corpus の組 | pr | 48組 | 20 | 13 | 0 |
| 本体の試験が diff() に渡した入力（36ファイル、1,312件の試験から集めた） | 試験のとおり | 3,885件 | 2,297（20種類すべて） | — | 0 |

- 48組のうち、markers が出た組は41、new_words は46、lost_words は47、type_changes は5。
- 3,885件の種類ごとの件数: number 663、sentence_type 280、contrast_reversal 262、number_qualifier 241、protected 138、certainty_review 100、promise_review 79、claim 69、quote 62、negation 59、feeling 58、choice 49、promise 48、modality 39、causality 33、certainty 33、modality_review 31、state 26、swap 18、citation 9。
- test_parity.py の6件は、3.9.6 と 3.14.5 のどちらでも通った（1回 約200秒。ほとんどが本体の試験を走らせて入力を集める時間）。

試験の回し方: `YOMIYASU_MAIN=<本体 v2.1.1 の木> python3 -B -m unittest discover -s tests -p test_parity.py`。本体の木がなければ `_main/` を見て、どちらもなければ飛ばす（YOMIYASU_REQUIRE_MAIN=1 なら失敗）。生成物がまだなければ飛ばす。本体の試験の入力を集める段は、`YOMIYASU_PARITY_HARVEST=0` で飛ばせる。集めた入力はどこにも保存しない。

## 7. 本体 v2.2.2 から作り直したとき

抽出の元を本体 v2.2.2（488dd37）にした。上の1〜6章の数は v2.1.1 から作ったときのもので、v2.2.2 から作り直したときの数はこの章にある（2.0.0 の数は8章）。

- 閉包の名前は623個（v2.1.3 から作ったときは621個）。v2.2.0 で `_FINAL_PERIOD_IN_QUOTE` と `_only_final_period_removed`（台詞の最後の「。」だけを外した組を、問いと平叙の変化に数えない）が `_question_risks` から入った。`DOC_TYPES` は script が足されて変わった。
- v2.2.2 で変わったのは `_ExactSequenceMatcher` だけ（`_seeded` に上限 `cap` を渡し、上限と同じ長さの段で最初に一致が見つかった所で止める。種を伸ばす手順は `_extend_seeds` メソッドに分けた）。クラスの中の変化なので、閉包に新しい名前は入らない。本体は出力が1字も変わらない直しとしていて、mini でも下の parity で同じ値になった。
- 見張りの2つ: `diff` は v2.2.0 で words の引数と `context["words"]` を足しただけで、check-cli が写している type_changes と meaning_risks の作り方は変わっていない（本体の差分で確かめて受け入れた）。`_rule_candidates` は v2.1.3 から変わっていない。
- mini_check は語の一覧（`.yomiyasu-words/`）を読まない。本体の diff でも、語の一覧は context に残すだけで差分と候補を変えない。
- 大きさ（Python 3.9.6 と 3.14.5 で同じバイト。上限は1本 90,000 バイト）:

| ファイル | バイト | 取り出した文 | 名前の数 |
|---|---|---|---|
| mini_diff_1.py | 82,556 | 79,994 | 181 |
| mini_diff_2.py | 79,801 | 77,039 | 167 |
| mini_diff_3.py | 82,778 | 79,862 | 170 |
| mini_check.py | 88,132 | 76,734 | 105 |

- parity（tests/test_parity.py と同じ比べ方。Python 3.9.6 と 3.14.5 のどちらでも同じ結果）: 本体の tests/corpus の48組は、文書の種類なしと pr のどちらも恐れ20件、数える恐れ13件、食い違い0。本体の試験89本のうち本文に「diff(」がある41本（1,416件の試験）から集めた3,919件の入力で、食い違い0、恐れ2,311件、20種類すべてが出た。

## 8. 本体 v3.0.0 から作り直したとき（2.0.0）

抽出の元を本体 v3.0.0（7b212ff）にし、mini の版を 2.0.0 にした。scripts.json は source と version を書き換えた（modules、roots、outputs、names、watch は 1.2.0 のまま。limits の part_body_bytes は 8.1 で、own の check-head と check-cli は 8.1 と 8.2 で変えた）。

- 本体 v2.5.0 から v3.0.0 で、yomiyasu_diff.py の最上位の定義で変わったのは `__version__` と、CLI の `_EXIT_CODES`（終了コードの2の説明）と `_build_parser`（--words の help）だけ。どちらも flag-patterns.txt を説明に足した。markdown_visibility.py は、語の一覧に flag-patterns.txt（名前と正規表現の一覧）を読む部分（`PATTERNS_FILE` などの定数7個、`_words_text_rows`、`_PatternError`、`_PATTERN_META` などの4個、`_pattern_escape`、`_pattern_class`、`_pattern_sequence`、`check_pattern`、`_patterns_lines`）が足され、`__version__`、`_words_lines`、`load_words`、`words_context`、`words_label` が変わった。`__version__` のほかは、どれも閉包の外にある（`__version__` は生成の道具が書く名前で、取り出さない）。
- 閉包の名前の組623個（vis 35、diff 588）は、名前も文の数も sha256 も v2.5.0 と同じだった。見張りの2つ（`diff` と `_rule_candidates`）も変わっていない。check-cli が写している markers、new_words、lost_words の作り方（`_rule_candidates` の1と2）と、type_changes と meaning_risks の作り方（`diff`）は v2.5.0 と同じ。生成は見直しの一覧を出さずに通った。
- 最初に生成した4本は、頭の版と出どころの行（`# yomiyasu-mini 2.0.0。…`、`__version__`、`SOURCE_TAG`、`SOURCE_COMMIT`）のほかは 1.2.0 と同じバイトだった。8.1 と 8.2 で mini_check の CLI（--stdin、読むファイルの場所、入力の確かめ）と人向けの出力の文を変え、part_body_bytes を上げたので、今の4本は 1.2.0 とバイトも部品の分け方も違う（取り出した定義は 1.2.0 と同じ623個）。状態の行の形は 1.2.0 と同じで、version と base の値だけが変わる。
- mini_check は語の一覧（`.yomiyasu-words/`。v3.0.0 で足された flag-patterns.txt を含む）を読まない。本体の diff でも、語の一覧は context に残すだけで差分と候補を変えない。SKILL.md では、モデルが Step 1 で flag.txt と flag-patterns.txt を読み、Step 5 で残っていないかを目で探す。
- 取り出した diff の定義（`_load_list`）は、`scripts/` の1つ上の `references/lists/` に一覧のファイルがなければ、定義の中の `BUILTIN_LISTS` を使う。mini は lists/ を配らない。v3.0.0 の lists/ は v2.5.0 と同じで、diff が読む5つの一覧（fact-gaps、feelings、hedges、intensifiers、nominalization）のファイルの中身が `BUILTIN_LISTS` と同じであることを、本体の `_load_list` と `BUILTIN_LISTS` を比べて確かめた。本体の diff はファイルを、mini は `BUILTIN_LISTS` を読むが、値は同じになる。
- mini_check の CLI は check() に文書の種類を渡さない（1.x と同じ）。状態の行の counted= は、本体の diff を --doc-type なしで実行したときの --fail-on=meaning-risk の数と同じ。文書の種類で数え方が変わる確度の候補は、mini_check では候補に出るが、状態の行の counted= には数えない（NOTES-content.md 9.2）。
- SKILL.md の front matter の allowed-tools に、mini_check.py を python3、python、py -3 で呼ぶ3つを書いた（NOTES-content.md 9.1）。部品の mini_diff_N.py は mini_check.py が読み込むので、allowed-tools には書かない。
- 大きさ（Python 3.9.6 と 3.14.5 で同じバイト。上限は1本 90,000 バイト、取り出した文は1本 84,000 バイト。8.1 と 8.2 の直しを入れたあと。8.3 のあとの大きさは 8.3 にある）:

| ファイル | バイト | 字 |
|---|---|---|
| mini_diff_1.py | 82,711 | 80,471 |
| mini_diff_2.py | 86,751 | 79,619 |
| mini_diff_3.py | 86,283 | 70,603 |
| mini_check.py | 86,307 | 72,492 |

  取り出した名前は 1.2.0 と同じ623個。詰め方の上限を上げたので、どの名前がどの部品に入るかは 1.2.0 から変わった（MANIFEST.json）。

- parity（tests/test_parity.py と同じ比べ方。Python 3.9.6 と 3.14.5 のどちらでも同じ結果）: 本体の tests/corpus の48組は、文書の種類なしと pr のどちらも恐れ20件、数える恐れ13件、食い違い0（markers が出た組は41、new_words は46、lost_words は47、type_changes は5）。本体の試験108本のうち本文に「diff(」がある45本（1,472件の試験）から集めた4,166件の入力で、食い違い0、恐れ2,702件、20種類すべてが出た。test_parity.py は、8.1 の前の6件が 3.9.6 では約210秒、3.14.5 では約150秒で通った（8.1 と 8.2 で足して20件）。
- 種類ごとの件数（4,166件の入力）: number 678、sentence_type 469、contrast_reversal 263、number_qualifier 248、promise_review 201、protected 143、certainty_review 101、negation 76、claim 72、quote 64、state 60、feeling 58、promise 49、choice 49、certainty 41、modality 39、causality 33、modality_review 31、swap 18、citation 9。

### 8.1 見直しのあとに直したところ（2.0.0）

作り直したあとの反証と自動のセキュリティの見直しの指摘で、自前の文（check_head.py、check_cli.py）を直した。取り出した定義は変えていない。

- `--stdin`: 原文も最終稿もファイルにできないとき（ファイルに保存しないよう頼まれたときなど）に、片方だけを `-` にする形では検査できなかった。本体の run --stdin の区切りの行（`<<<yomiyasu:original>>>`、`<<<yomiyasu:final>>>`）で分ける。区切りは行全体が一字一句同じときだけ認め、行末の改行は LF、CRLF、CR のどれでもよく、先頭の BOM を1つ外す。各部分は区切りの行の次のバイトから次の区切りの行の前まで（行末の改行を含む）で、本体の _split_stdin と同じ。`<<<yomiyasu:` で始まるがどれとも同じでない行（資料の区切り `<<<yomiyasu:material>>>` を含む）、区切りより前の空白でない行、区切りの欠けと重なりは入力の誤り（reason=input）にし、正しい形を案内に出す。本体の corpus の48組で、--stdin で渡した値が本体の diff と同じになることを試験で確かめる（test_parity.CorpusParity.test_corpus_pairs_stdin）。
- 読むファイルの場所: SKILL.md の allowed-tools が mini_check.py を引数を問わず事前に許すので、どのパスでも確認なしに読めた。realpath で作業フォルダの外になるパス（シンボリックリンクの先を含む）と、作業フォルダからの相対で点で始まる部分を含むパスは開く前に断る（reason=input、終了コード2。案内に「--stdin で渡してください」）。標準入力は今までどおり読む。試験は test_parity.CliInput。
- 人向けの出力: 本体の `_risk_section` が出す「--fail-on には数えません。」（能力の言い方が消えた候補と、原文にない「〜します」の候補）は本体の CLI の名前なので、CLI で「状態の行の counted= には数えません。」に替えて出す。JSON の値は変えない。
- 大きさ: 上の3つで mini_check.py が 92,847 バイトになり、1本の上限 90,000 を超えた。取り出した文の上限（part_body_bytes）を 80,000 から 84,000 に上げ、前の3本に多く詰めるようにした（どの部品もファイルで 86,751 バイト以下）。
- tools/limits.py のスクリプトの検査に、書き込みと別のプロセスの呼び出しを AST で探す検査を足した（NOTES-content.md 9.5）。今の4本には当たらない。

### 8.2 測ったあとの見直しで直したところ（2.0.0）

8.1 のあとの一式で51本×3回を測り、そのあとのコードの見直しの指摘で、自前の文（check_cli.py）を直した。取り出した定義は変えていない。

- 空の最終稿と同じファイル: 最終稿が空（空白と改行だけを含む）のときと、原文と最終稿が同じファイル（os.path.samefile。ハードリンクを含む）のときは、本体の run と同じく検査せず reason=input にする。--stdin で最終稿の区切りの行のあとを書き忘れたときに、恐れ0件の ran と読める結果を出していた。文は本体の _EMPTY_FINAL_ERROR と _SAME_FILE_ERROR（「完了報告」を「確認の記録」に、diff を mini_check にした）。
- 中か外か: realpath の親を上へたどり、作業フォルダと同じ stat（os.path.samestat）の所があれば中とし、そこから下の名前で点を見る。前は relpath の綴りで比べていたので、macOS で NFC と NFD、大文字と小文字だけが違う絶対パスを外と取り違えた。stat だけを使い、書き込みはしない。
- RecursionError: Python 3.9 の realpath は、1,000段ほどのシンボリックリンクの鎖で RecursionError を出す。前は捕まえずに終了コード1と traceback で終わっていた。入力の誤り（reason=input、終了コード2）にした。
- 人向けの出力: 「--fail-on には数えません。」の替えを、出力全体の str.replace から、「能力の言い方が消えた」と「原文にない「〜します」」の候補の行の最後の1つだけにした（決まった文は引いた語のあとにある）。原文や最終稿に同じ字があると、引いた本文まで替えていた。
- 通常でないファイル: FIFO や装置のファイルは、開くと書き手を待って止まる（/dev/zero なら読み続ける）。stat だけで見て（os.path.exists、isfile、isdir）、通常のファイルとフォルダのほかは開かずに入力の誤りにする。
- ファイルの番号が 0: Python の st_ino は 0 でなければ一つに決まる値で、0 を返す環境では samestat がどれも同じと答える。作業フォルダの st_ino が 0 なら綴りで比べ（前の relpath の形）、たどる途中では st_ino が 0 でないフォルダだけを作業フォルダと比べる。_mini_same も st_ino が 0 なら同じファイルとは言わない。
- 測った153回のそれぞれの最後の mini_check の呼び出しを、その回の作業フォルダの原文と最終稿の写しで同じ引数のまま動かし、出力を記録と比べると、状態の行の base= の値のほかは153回とも記録と同じ出力になった（公開のときに抽出の元のコミットを付け直すまでは base= も同じ）。
- 試験: --stdin の分け方を本体の _split_stdin と表の入力で比べる試験（StdinSplitParity）、CR だけの改行、点で始まるファイルとフォルダを指すシンボリックリンク、空の最終稿と同じファイル、綴りの違う中のパス（macOS）、長いシンボリックリンクの鎖、引いた本文を替えないこと、点で始まる名前のフォルダの下の作業フォルダ、FIFO、ファイルの番号が 0 の環境を足した。測った一式（8.1 のあと）のスクリプトでは、このうち6つ（空の最終稿と同じファイル、綴りの違うパス、長い鎖、引いた本文、FIFO、番号が 0）が落ちる。--stdin の分け方と、点で始まる名前のフォルダの下の作業フォルダの試験は、測った一式でも通る（8.2 で変えていない振る舞いを留める試験）。

### 8.3 本体 v3.0.0 に入った型注釈と pathlib に合わせたとき（2.0.0）

51本×3回の測りのあと、本体 v3.0.0 に外部の PR #54（配布するスクリプトに型注釈を付け、パスの扱いを pathlib に移す）が入った（本体の SKILL.md と references は変わらない）。本体の markdown_visibility.py と yomiyasu_diff.py は、`from __future__ import annotations` と collections.abc・pathlib・typing の import を持つようになった。

- 取り出す定義は、これまでどおり本体の字のまま（型注釈つき）にした。注釈を外して写すと、本体の文と字が違ってくるため。そのかわり、mini の自前の頭の文（part_head.py、check_head.py）の docstring のすぐあとに `from __future__ import annotations` を置き、本体と同じ collections.abc・pathlib・typing の import を足した。future import がないと、Python 3.9 では `str | None` のような注釈が定義の時に読まれて TypeError になる。tools/generate.py は、future import のある本体のファイルから文を取り出すスクリプトにこの import がなければ止まる（FUTURE。試験は test_stop の test_missing_future_import_stops）。試験用の見本の頭の文にも同じ future import を足した。
- allowed_imports に __future__、pathlib、typing を足した。tools/limits.py の使わないモジュールから pathlib を外した（取り出す _load_list が、一覧のファイルを Path(…).open("rb") で読む）。そのかわり、pathlib の書き込みのメソッド（write_text、write_bytes、touch、mkdir、unlink、rmdir、rename、symlink_to、hardlink_to、chmod、Python 3.14 の copy_into、move、move_into など）を、呼んでも取り出すだけでも止め、getattr で名前を渡す形と、モジュールでないものの .open の書くモードも止めるようにした。replace と copy は str.replace や dict.copy と同じ名前なので、引数の数で見分けて止める（Path.replace は位置の引数が1つ、Path.copy は1つ以上）。型は見ないので、ほかの書き方（別の名前を付けた関数を呼ぶ、など）までは止めきれない。
- 閉包の名前は625個（vis 37、diff 588）。足されたのは型の注釈に使う TypedDict の MarkdownLine と MarkdownBlock。見直しの一覧は253件（中身の変わった名前247、足された名前2、見張り2、自前の文2）。見張りの diff と _rule_candidates は、注釈と docstring を除くと前と同じで、check-cli が写している手順は変えなくてよかった。625個のうち、注釈と docstring のほかに中身が変わったのは18個。うち6個（_ExactSequenceMatcher、_present、_qualifier_risks、_addition_cancel、_addition_claim_risks、_risk_line）は assert を足しただけで、assert も除くと12個。12個はどれも同じ働きの書き替え（match の結果を一時の変数に入れてから使う、:= の式、組の代入を分ける、_load_list のパスを Path で組む、_Sides の immutable を __init__ で作り、返す値を一時の変数に入れる、analyze_markdown の条件に current is not None を足す）。analyze_markdown の current is not None は、すぐ前の continue_block の式が current is not None を含むので働きを変えない。前と違いうるのは、前なら例外になった場合だけ（足した assert で AttributeError や KeyError が AssertionError になる。_Sides の immutable を _meaning_risks の前に読むと、AttributeError でなく {} になる。mini は immutable を読まない）。
- 大きさ: 注釈の字で取り出した文が増え、part_body_bytes を 84,000 から 87,000 に上げた（87,200 では mini_diff_2.py が 90,000 を超える）。4本は mini_check.py 87,997、mini_diff_1.py 87,244、mini_diff_2.py 89,898、mini_diff_3.py 89,348 バイトで、どれも 90,000 以下（mini_diff_2.py の残りは102バイト）。配るファイルは17個のまま。
- parity: 本体の木（PR #54 のあと）で tests/test_parity.py の20件が Python 3.9.6 と 3.14.5 で通った。本体の試験は110本で、本文に「diff(」がある46本（1,506件の試験）から4,167件の入力が集まり、食い違い0、恐れ2,702件、20種類すべてが出た。本体の tests/corpus は48組のまま。
- 測った153回のそれぞれの最後の mini_check の呼び出しを、作り直したスクリプトで同じ引数のまま動かすと、状態の行の base= の値のほかは153回とも記録と同じ出力になった。
- Python の版による閉包の違い: Python 3.14 の symtable は、`from __future__ import annotations` のある注釈の名前を参照に数えない（3.9 は数える）。そのままでは、注釈にだけ出る MarkdownLine と MarkdownBlock が 3.9 では閉包に入り、3.14 では入らず、生成したものが Python の版で違った（3.14 の --check が見直しの一覧を出した）。tools/generate.py が注釈の式の名前を ast で拾って参照に足し（annotation_names）、名前の確かめ（undefined_globals）と、自前の文が取り出した名前を読む所にも足すようにした。注釈が読まれる所で束縛された名前（囲む関数の引数と局所の名前、クラスの本文の名前）は大域の名前に数えない（関数の本文からは囲むクラスの本文の名前が見えない、という Python の決まりのとおり）。自前の文の future import がファイルの頭にないときは、Python 3.14 の symtable が SyntaxError を出すので、SYNTAX で止めるようにした（3.9 では生成したファイルを読むところで SYNTAX になる）。3.9 で作ったものは変わらず、3.14 でも同じバイトになった。試験は test_generate.AnnotationNamesTest。

### 8.4 文字コードの宣言（2.0.0）

本体の会話から、Python 3.9 の読み方の知らせがあった（本体の PR #53 の CI で、Windows の Python 3.9 の試験が落ちた）。Python 3.9 は、文字コードの宣言（PEP 263）のないソースの長い行を BUFSIZ ずつ読み、区切りごとに UTF-8 かを確かめる。区切りで日本語の字が割れると「SyntaxError: Non-UTF-8 code starting with …」で止まる。BUFSIZ は Windows で512、macOS で1,024、Linux で8,192 バイトなので、Windows の 3.9 でだけ出やすい。3.12 からは読み方が変わって出ない。

- mini の4本のスクリプト、道具3本、試験のどの行も511バイト以下で、今のままでは当たらなかった。手元の macOS の Python 3.9.6 で、1,023バイト目で「あ」が割れる行のファイルを作ると、宣言なしでは同じ SyntaxError になり、1行目に宣言を足すと動いた（3.14.5 はどちらも動く）。
- 本体の版が上がって長い行を取り出しても止まらないように、tools/generate.py が生成するスクリプトの1行目（#! の行があれば2行目）に `# -*- coding: utf-8 -*-` を置くようにした。道具3本の2行目にも置いた。試験は test_limits の test_scripts_declare_utf8（本番と見本の一式）と ToolCodingTest。部品の mini_diff_N.py は mini_check.py が compile で読むので、この読み方には当たらない（宣言は同じく置く）。
- 4本は24バイトずつ増え、mini_check.py 88,021、mini_diff_1.py 87,268、mini_diff_2.py 89,922、mini_diff_3.py 89,372 バイトになった（mini_diff_2.py の残りは78バイト）。

### 8.5 本体の flag.txt の使う語と linked worktree の変更（2.0.0）

本体 v3.0.0 に外部の PR #56 が入った。markdown_visibility.py には、語の一覧の flag.txt の `使わない語<TAB>使う語` の行を読む部分（`FLAG_REPLACEMENT_MAX`、`_flag_entries`、`load_words` の flag_replacements）と、linked worktree から元の checkout の語の一覧を探す部分（`_worktree_words_folder`、`_shared_checkout`。`find_words_folder` が呼ぶ）が足された。yomiyasu_lint.py と yomiyasu_check.py は使う語を出力に添えるようになり、yomiyasu_diff.py は --help の文（`_EXIT_CODES` と `_build_parser`）だけが変わった。

- 変わった定義は、どれも閉包の外にある。閉包の名前625個（vis 37、diff 588）は、名前も文の数も sha256 も前と同じで、見張りの diff と _rule_candidates も変わっていない。スクリプトの側の見直しの一覧は出ず、生成した4本の違いは、抽出の元のコミットの値だけだった（大きさは 8.4 と同じ）。
- mini_check は語の一覧を読まないので、flag.txt の使う語は mini_check の出力に関わらない。使う語の扱いは、参照ファイルの calques.md に書いた（NOTES-content.md 9.7）。
- parity: tests/test_parity.py の20件が Python 3.9.6 と 3.14.5 で通った。本体の試験は111本になった（flag.txt の使う語の試験が1本増えた。本文に「diff(」はない）。本文に「diff(」がある46本（1,506件の試験）から集まる入力は4,167件のままで、食い違い0、恐れ2,702件、20種類すべてが出た。本体の tests/corpus は48組のまま。
- 測った153回のそれぞれの最後の mini_check の呼び出しを、作り直したスクリプトで同じ引数のまま動かすと、状態の行の base= の値のほかは153回とも記録と同じ出力になった。
