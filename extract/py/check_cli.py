def check(orig, rw, doc_type=None):
    """本体の diff() と同じ値の meaning_risks、markers、new_words、lost_words、type_changes。
    markers 以下の3つは本体の _rule_candidates の1と2と同じ手順で作る。"""
    o, r = normalize(orig), normalize(rw)
    opcodes = _ExactSequenceMatcher(None, o, r, autojunk=False).get_opcodes() if o != r else []
    try:
        type_changes = _type_changes(o, r, opcodes)
    finally:
        _LAST_TYPE_RANGES[0] = None
    try:
        risks = meaning_risks(orig, rw, type_changes=type_changes, doc_type=doc_type)
    finally:
        _LAST_TYPE_RANGES[0] = None
    markers = []
    for name, pat in _MARKER_REGEXES:
        a, b = len(pat.findall(o)), len(pat.findall(r))
        if a != b:
            markers.append({"kind": name, "orig": a, "rewrite": b, "orig_hits": [m.group(0) for m in pat.finditer(o)],
                            "rewrite_hits": [m.group(0) for m in pat.finditer(r)]})
    o_words, r_words = set(CONTENT.findall(o)), set(CONTENT.findall(r))
    return {"meaning_risks": risks, "markers": markers,
            "new_words": sorted(w for w in r_words if w not in o_words and w not in o),
            "lost_words": sorted(w for w in o_words if w not in r_words and w not in r),
            "type_changes": type_changes}


def _mini_args(argv):
    """(原文, 最終稿, --json, --help) を返す。--stdin なら原文と最終稿は None。"""
    values, as_json, use_stdin, i = {}, False, False, 0
    if "-h" in argv or "--help" in argv:
        return None, None, False, True
    while i < len(argv):
        arg = argv[i]
        name, eq, value = arg.partition("=")
        if arg == "--json":
            as_json = True
        elif arg == "--stdin":
            use_stdin = True
        elif name in ("--source", "--final"):
            if not eq:
                if i + 1 >= len(argv):
                    raise ValueError("{} のあとにファイルを指定してください。".format(name))
                i += 1
                value = argv[i]
            if name in values:
                raise ValueError("{} を2回指定しています。".format(name))
            if value == "":
                raise ValueError("{} の値が空です。".format(name))
            values[name] = value
        else:
            raise ValueError("使えない引数です: {}".format(arg))
        i += 1
    if use_stdin:
        if values:
            raise ValueError("--stdin と --source、--final は一緒に使えません。")
        return None, None, as_json, False
    if "--source" not in values or "--final" not in values:
        raise ValueError("--source と --final の両方を指定してください（または --stdin）。")
    if values["--source"] == "-" and values["--final"] == "-":
        raise ValueError("--source と --final の両方を標準入力（-）にはできません。片方はファイルで渡してください。")
    return values["--source"], values["--final"], as_json, False


def _mini_outside(path):
    """作業フォルダの外のファイルと、点で始まる名前のファイルやフォルダの中は読まない。読まないなら理由を返す。"""
    try:
        rel = _mini_os.path.relpath(_mini_os.path.realpath(path), _mini_os.path.realpath(_mini_os.getcwd()))
    except (OSError, ValueError):
        rel = _mini_os.pardir
    parts = rel.split(_mini_os.sep)
    if parts[0] == _mini_os.pardir or _mini_os.path.isabs(rel):
        return "{} は作業フォルダの外にあるので読みません。--stdin で渡してください。".format(path)
    if rel != _mini_os.curdir and any(part.startswith(".") for part in parts):
        return "{} は点で始まる名前のファイルかフォルダの中にあるので読みません。--stdin で渡してください。".format(path)
    return None


def _mini_bytes(path):
    try:
        if path == "-":
            stream = _mini_sys.stdin
            if stream is None:
                raise ValueError("標準入力を読めません（標準入力がありません）。")
            buffer = getattr(stream, "buffer", None)
            return buffer.read() if buffer is not None else stream.read()
        problem = _mini_outside(path)
        if problem:
            raise ValueError(problem)
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as error:
        raise ValueError("{} を開けません（{}）。".format(path, getattr(error, "strerror", None) or error)) from None


def _mini_text(path, data):
    try:
        return decode_source(data)[0]
    except UnicodeDecodeError:
        raise ValueError("{} を UTF-8 として読めません。".format("標準入力" if path == "-" else path)) from None


_MINI_MARKS = {b"<<<yomiyasu:original>>>": "original", b"<<<yomiyasu:final>>>": "final"}
_MINI_EOL = re.compile(b"\r\n|\r|\n")


def _mini_split(data):
    """--stdin の本文を、本体の run --stdin と同じ区切りの行で原文と最終稿に分ける（資料は受け取らない）。
    各部分は区切りの行の次のバイトから、次の区切りの行の前まで（行末の改行を含む）。先頭の BOM は1つ外す。"""
    if isinstance(data, str):
        data = data.encode("utf-8")
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    parts, role, position, number, problem = {}, None, 0, 0, None
    while position < len(data) and problem is None:
        match = _MINI_EOL.search(data, position)
        end = len(data) if match is None else match.end()
        bare = data[position:len(data) if match is None else match.start()]
        number += 1
        name = _MINI_MARKS.get(bare)
        text = bare.decode("utf-8", "replace")
        if name is not None:
            if name in parts:
                problem = "{} の行が2つ以上あります".format(text)
            parts[name], role = [end, end], name
        elif text.strip().lower().startswith("<<<yomiyasu:"):
            problem = ("{}行目の「{}」が区切りの行と一字一句同じではありません。区切りは原文と最終稿の2つだけで、資料は渡せません。"
                       "本文にこの形の行があるときは、ファイルにして --source と --final で渡してください").format(number, text[:60])
        elif role is None:
            if bare.strip():
                problem = "空白以外の最初の行が区切りの行ではありません"
        else:
            parts[role][1] = end
        position = end
    if problem is None:
        missing = [mark.decode("ascii") for mark, name in _MINI_MARKS.items() if name not in parts]
        if missing:
            problem = "{} の行がありません".format("と".join(missing))
    if problem:
        raise ValueError("--stdin の本文の区切りが正しくありません（{}）。行全体が区切りになるように、次の形で渡してください。\n"
                         "<<<yomiyasu:original>>>\n（書き直す前の原文）\n<<<yomiyasu:final>>>\n（最終稿）".format(problem))
    return tuple(_mini_text("-", data[parts[name][0]:parts[name][1]]) for name in ("original", "final"))


def main(argv=None):
    argv = list(_mini_sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    try:
        source, final, as_json, wants_help = _mini_args(argv)
        if wants_help:
            _mini_print(_MINI_USAGE)
            return 0
        if source is None:
            orig, rw = _mini_split(_mini_bytes("-"))
        else:
            orig, rw = _mini_text(source, _mini_bytes(source)), _mini_text(final, _mini_bytes(final))
    except ValueError as error:
        return _mini_not_run("input", str(error), as_json)
    try:
        result = check(orig, rw)
        counted = fail_on_count(result["meaning_risks"])
        status = _mini_status("ran", version=__version__, base="{}@{}".format(SOURCE_TAG, SOURCE_COMMIT[:7]),
                              meaning_risk=len(result["meaning_risks"]), counted=counted)
        if as_json:
            text = _mini_json.dumps(dict({"format": "yomiyasu-mini-check", "format_version": 1, "status": "ran",
                                          "status_line": status, "version": __version__,
                                          "source": {"tag": SOURCE_TAG, "commit": SOURCE_COMMIT},
                                          "meaning_risk_count": len(result["meaning_risks"]), "counted": counted},
                                         **result), ensure_ascii=False, indent=1)
        else:
            lines = ["意味が変わる恐れの検査を実行しました。", status,
                     "確かめる場所の一覧で、意味が変わったという判定でも、同じだという証明でもありません。"]
            lines.append(_risk_section(result) or "■ 意味が変わる恐れ: なし")
            lines.extend(_rule_lines(dict(result, structure=[]), rewritten_only=False))
            # 本体の文の「--fail-on」は本体の CLI の名前。mini では同じ数を状態の行の counted= に出す
            text = "\n".join(lines + [status]).replace("--fail-on には数えません。", "状態の行の counted= には数えません。")
    except Exception as error:
        return _mini_not_run("check_error", "検査を最後まで実行できませんでした（{}: {}）。".format(
            type(error).__name__, error), as_json)
    _mini_print(text)
    return 0


if __name__ == "__main__":
    _mini_sys.exit(main())
