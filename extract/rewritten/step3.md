### Step 3: 検査
最終稿を原文とは別のファイルに保存し、`mini_check.py` の CLI（「実行するコマンド」の節）で、意味が変わる恐れを検査します。原文か最終稿をファイルにできないとき（ファイルに保存しないよう頼まれたときを含みます）だけ、その側を `-` にして標準入力から渡します（両方を `-` にはできません）。スクリプトを import したりせず、Bash から CLI を直接呼びます。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/mini_check.py --source 元の文.md --final 書き直した文.md
```

mini_check は資料、立場、種類、読み手を受け取らず、ファイルを書きません。新規作成で原文がないときは実行せず、確認の記録の「実行しなかった検査」に「mini_check（原文がないため）」と書き、状態の行は書きません。標準入力では次のように渡します。返答の本文は、渡した最終稿と同じにします。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/mini_check.py --source 元の文.md --final - <<'YOMIYASU_EOF'
（最終稿）
YOMIYASU_EOF
```

出力の2行目と最後の行が状態の行です。`yomiyasu-mini-check: ran` は最後まで実行できたことを示し、`meaning_risk=` が意味が変わる恐れの件数、`counted=` はそのうち数える種類の件数です（0件でも、意味が保たれた証明ではありません）。候補は Step 4 で確かめます（見方と数える種類は `references/review-points.md` 2章）。`not_run reason=input` は入力の誤りなので、引数を直して1回だけやり直します。`not_run reason=check_error` は部品の欠けか壊れで、実行しなかった検査として扱います。
