#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yomiyasu-mini の配る一式の上限と、上限を確かめる関数。

generate.py、build_zip.py、tests/test_limits.py が同じ値を使う。標準ライブラリだけで動き、外へ通信しない。
どの関数も、問題を日本語の1行ずつのリストで返す（問題がなければ空のリスト）。
パスは、配る一式のフォルダ（skills/yomiyasu-mini/）の中のパスを / で区切って書く。.zip では、このパスがそのまま
項目の名前になる（SKILL.md を .zip のルートに置き、先頭のフォルダを付けない）。

値の出どころ:
- Microsoft の文書（宣言型エージェントのカスタムスキル）の上限:
  https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/declarative-agent-skills
  SKILL.md の指示は2万字未満、.zip は50MBまで、1ファイルは25MBまで、ファイルはすべてのスキルを合わせて350個まで、
  フォルダの深さは3まで。深さは .zip のルートから、ファイル名を含めて数える（SKILL.md は1段、references/doc-types.md は2段）。
- Copilot Cowork の文書の上限（2.0.0 を作るときに読んだ）:
  https://learn.microsoft.com/en-us/copilot/cowork/use-cowork
  https://learn.microsoft.com/en-us/copilot/cowork/cowork-plugin-development
  SKILL.md は1MBまで。SKILL.md のほかのファイル（文書では companion files）は、1つのスキルで20個まで、1つ5MBまで、
  合わせて10MBまで。ドットで始まる名前と、Windows の予約名（CON、PRN、AUX、NUL、COM1〜COM9、LPT1〜LPT9）は置けない。
  名前に使える字は英数字と - _ . と空白と ! で、mini はこれより狭く、英数字と . _ - だけにする。予約名は、大文字と
  小文字を区別せず、拡張子が付いていても置かない。
  画面からスキルを上げる手順の頁（https://learn.microsoft.com/en-us/copilot/cowork/cowork-customize ）には、
  .zip は圧縮して10MBまで、展開して50MBまで、ファイルは100個まで、とある。ファイルの数は、上の2つの頁にある厳しいほうの
  20個（SKILL.md のほか）に合わせ、.zip の10MBも確かめる。展開した大きさは、ほかのファイルの合計（10MBまで）と
  SKILL.md（1MBまで）で50MBに収まるので、別には確かめない。
- 設計の目安: SKILL.md はファイル全体で18,000字以下、スクリプトは1本90KB以下。
- 設計の決め: front matter は800字以内（2.0.0 で allowed-tools を足すので500字から上げた）、description は280字以内。
- 自前の目安: references/ の参照ファイルは1本100,000バイト以下（Microsoft の上限ではない。v2.2.2 から作り直したときに決めた）。
KB と MB は10進で数える（90KB は 90,000 バイト、25MB は 25,000,000 バイト）。字は Python の len で数える。
"""
import ast
import os
import re
import sys

sys.dont_write_bytecode = True

SKILL_MD_MAX_CHARS = 18000          # SKILL.md のファイル全体（front matter を含む）
SKILL_MD_BODY_LIMIT = 20000         # front matter を除いた本文はこれ未満（Microsoft の上限）
FRONT_MATTER_MAX_CHARS = 800        # --- から --- までを含む（2.0.0 で allowed-tools を足すので 500 から上げた。Microsoft の上限は指示の字数）
DESCRIPTION_MAX_CHARS = 280
DESCRIPTION_SPEC_MAX_CHARS = 1024   # Agent Skills の規約
NAME_MAX_CHARS = 64
SCRIPT_MAX_BYTES = 90000            # .py 1本
REFERENCE_MAX_BYTES = 100000        # references/ の参照ファイル1本
FILE_MAX_BYTES = 25000000           # どのファイルも
ZIP_MAX_BYTES = 50000000            # Agent Builder に上げる .zip
MAX_FILES_TOTAL = 350               # すべてのスキルを合わせた数の上限
MAX_DEPTH = 3                       # パスの段数（.zip のルートから、ファイル名を含める。references/doc-types.md は2段）
# Copilot Cowork の上限（1つのスキルごと）。「ほかのファイル」は SKILL.md のほかのファイル（companion files）。
COWORK_SKILL_MD_MAX_BYTES = 1000000             # SKILL.md
COWORK_MAX_COMPANION_FILES = 20                 # ほかのファイルの数
COWORK_COMPANION_FILE_MAX_BYTES = 5000000       # ほかのファイル1つ
COWORK_COMPANION_TOTAL_MAX_BYTES = 10000000     # ほかのファイルの合計
COWORK_ZIP_MAX_BYTES = 10000000                 # 画面から上げる .zip（圧縮したあとの大きさ）
# Windows の予約名。Copilot Cowork に置けない。名前の最初の . より前を、大文字と小文字を区別せずに比べる。
WINDOWS_RESERVED_NAMES = (("AUX", "CON", "NUL", "PRN") + tuple("COM{}".format(i) for i in range(1, 10))
                          + tuple("LPT{}".format(i) for i in range(1, 10)))
# 配る一式に置いてよい拡張子。拡張子のないファイル（LICENSE など）は Agent Builder に上げられないので入れない。
ALLOWED_EXTENSIONS = (".csv", ".json", ".md", ".py", ".txt", ".yaml")
FILE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# スクリプトで使わないモジュール（ネットワーク、別のプロセス、ファイルを書く道具）。pathlib は、本体 v3.0.0 の取り出す定義が
# ファイルを読むのに使うので通し（Path(…).open("rb")）、書き込みのメソッドを forbidden_calls で止める
FORBIDDEN_IMPORTS = ("asyncio", "ctypes", "ftplib", "http", "multiprocessing", "pty", "shutil", "smtplib",
                     "socket", "ssl", "subprocess", "tempfile", "urllib", "xmlrpc")
# pathlib.Path の、ファイルを書く・消す・名前を変えるメソッド（どの式の属性でも、呼ばずに取り出すだけでも挙げる。型は見ない）。
# copy_into、move、move_into は Python 3.14 で足された。replace と copy は str.replace や dict.copy と同じ名前なので、
# 引数の数で見分ける（Path.replace は位置の引数が1つ、str.replace は2つ以上。Path.copy は1つ以上、dict.copy と list.copy は0）
PATH_WRITE_METHODS = ("chmod", "copy_into", "hardlink_to", "lchmod", "link_to", "mkdir", "move", "move_into", "rename",
                      "rmdir", "symlink_to", "touch", "unlink", "write_bytes", "write_text")
# スクリプトで使わない os の関数（ファイルを書く・消す・名前を変える、別のプロセスを動かす、作業フォルダを変える）。
# exec と spawn で始まる名前も使わない。open() は読むだけのモード（"r"、"rb" など）にする。
FORBIDDEN_OS_NAMES = ("chdir", "chflags", "chmod", "chown", "chroot", "copy_file_range", "fchdir", "fchmod", "fchown",
                      "fdopen", "fork", "forkpty", "ftruncate", "kill", "killpg", "lchflags", "lchmod", "lchown", "link",
                      "makedirs", "mkdir", "mkfifo", "mknod", "open", "popen", "posix_fallocate", "posix_spawn",
                      "posix_spawnp", "putenv", "pwrite", "pwritev", "remove", "removedirs", "removexattr", "rename",
                      "renames", "replace", "rmdir", "sendfile", "setxattr", "splice", "startfile", "symlink", "system",
                      "truncate", "unlink", "unsetenv", "utime", "write", "writev")
FORBIDDEN_OS_PREFIXES = ("exec", "spawn")
# README に書かないこと（README には設計の狙いと測った数字だけを書く）。正規表現と、その理由。
README_FORBIDDEN = (
    (r"claude\.ai", "claude.ai で使えるとは書かない"),
    (r"未確認", "「未確認」と書かない"),
    (r"確かめていません|確認していません|試していません", "確かめていないことを書かない"),
    (r"予定|今後|近いうちに", "今後の予定や約束を書かない"),
    (r"\d{4}\s*年\s*\d{1,2}\s*月|\d{4}-\d{2}-\d{2}|\d{4}/\d{1,2}/\d{1,2}", "日付を書かない"),
    (r"Copilot\s*(で|でも)\s*(動|使え)", "試していない環境で動くとは書かない"),
    (r"Co-Authored-By|Generated with", "AI の署名を書かない"),
)
STATUS_PREFIX = "yomiyasu-mini-check:"


def split_front_matter(text):
    """先頭の --- から --- までと、そのあとの本文に分ける。front matter がなければ (None, text)。"""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 3)
    if end < 0:
        if text.endswith("\n---"):
            return text, ""
        return None, text
    return text[:end + 5], text[end + 5:]


def parse_front_matter(block):
    """front matter の簡単な読み取り。最上位の「キー: 値」と、metadata の下の「  キー: 値」だけを読む。"""
    result = {}
    metadata = None
    for line in block.split("\n")[1:]:
        if line == "---" or not line.strip():
            continue
        if line.startswith("  ") and metadata is not None:
            key, _, value = line.strip().partition(":")
            metadata[key.strip()] = _unquote(value.strip())
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key == "metadata" and value == "":
            metadata = {}
            result["metadata"] = metadata
        else:
            metadata = None
            result[key] = _unquote(value)
    return result


def _unquote(value):
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def skill_md_problems(text, expected_name=None):
    """SKILL.md の字数と front matter の形を確かめる。"""
    problems = []
    if len(text) > SKILL_MD_MAX_CHARS:
        problems.append("SKILL.md が {:,}字あり、上限の {:,}字を超えています。".format(len(text), SKILL_MD_MAX_CHARS))
    block, body = split_front_matter(text)
    if block is None:
        problems.append("SKILL.md の先頭に front matter（--- から ---）がありません。")
        return problems
    if len(body) >= SKILL_MD_BODY_LIMIT:
        problems.append("SKILL.md の本文が {:,}字あり、{:,}字未満になっていません。".format(len(body), SKILL_MD_BODY_LIMIT))
    if len(block) > FRONT_MATTER_MAX_CHARS:
        problems.append("front matter が {}字あり、{}字を超えています。".format(len(block), FRONT_MATTER_MAX_CHARS))
    fm = parse_front_matter(block)
    name = fm.get("name", "")
    if not SKILL_NAME_RE.match(name) or len(name) > NAME_MAX_CHARS:
        problems.append("front matter の name「{}」が小文字の英数字とハイフンの形（64字以内）になっていません。".format(name))
    if expected_name is not None and name != expected_name:
        problems.append("front matter の name「{}」がフォルダの名前「{}」と違います。".format(name, expected_name))
    description = fm.get("description", "")
    if not description:
        problems.append("front matter に description がありません。")
    if len(description) > DESCRIPTION_MAX_CHARS:
        problems.append("description が {}字あり、{}字を超えています。".format(len(description), DESCRIPTION_MAX_CHARS))
    if len(description) > DESCRIPTION_SPEC_MAX_CHARS:
        problems.append("description が {}字を超えています。".format(DESCRIPTION_SPEC_MAX_CHARS))
    if "<" in description or ">" in description:
        problems.append("description に < か > があります。")
    if fm.get("license") != "MIT":
        problems.append("front matter の license が MIT ではありません。")
    metadata = fm.get("metadata")
    if not isinstance(metadata, dict) or not metadata.get("version"):
        problems.append("front matter の metadata に version がありません。")
    else:
        for key in ("source-repository", "source-tag", "source-commit"):
            if not metadata.get(key):
                problems.append("front matter の metadata に {} がありません。".format(key))
    return problems


def script_problems(text, name="script.py"):
    """スクリプト1本の大きさ、import、構文を確かめる。text は str。"""
    problems = []
    size = len(text.encode("utf-8"))
    if size > SCRIPT_MAX_BYTES:
        problems.append("{} が {:,}バイトあり、上限の {:,}バイトを超えています。".format(name, size, SCRIPT_MAX_BYTES))
    try:
        tree = ast.parse(text, name)
    except SyntaxError as error:
        problems.append("{} を Python {}.{} で読めません（{}）。".format(
            name, sys.version_info[0], sys.version_info[1], error.msg))
        return problems
    stdlib = getattr(sys, "stdlib_module_names", None)
    for module in sorted(imported_modules(tree)):
        if module in FORBIDDEN_IMPORTS:
            problems.append("{} が {} を読み込んでいます（ネットワーク、別のプロセス、ファイルを書く道具は使いません）。".format(
                name, module))
        elif stdlib is not None and module not in stdlib:
            problems.append("{} が標準ライブラリにない {} を読み込んでいます。".format(name, module))
    for line, what in forbidden_calls(tree):
        problems.append("{} の {}行目で {} を使っています（mini のスクリプトはファイルを書かず、別のプロセスを動かしません）。".format(
            name, line, what))
    return problems


def _forbidden_os_name(attr):
    return attr in FORBIDDEN_OS_NAMES or attr.startswith(FORBIDDEN_OS_PREFIXES)


def _open_mode(call, first=False):
    """open(...) のモードの文字列。書いていなければ "r"、文字列の定数でないか、* や ** で渡していれば None。
    first なら1つ目の引数がモード（Path.open）、そうでなければ2つ目（open、io.open）。"""
    if any(isinstance(a, ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
        return None
    at = 0 if first else 1
    node = call.args[at] if len(call.args) > at else next((k.value for k in call.keywords if k.arg == "mode"), None)
    if node is None:
        return "r"
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _is_os(node, os_names):
    """os のモジュールそのものを指す式か（os、別名、os.path.os のように最後が .os の属性）。os.sep のような値はたどらない。"""
    return (isinstance(node, ast.Name) and node.id in os_names) or (isinstance(node, ast.Attribute) and node.attr == "os")


def _const_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def forbidden_calls(tree):
    """ファイルを書く・消す、別のプロセスを動かす呼び出しと、名前で指した os の関数の [(行, 説明)]。
    open（io.open、codecs.open、builtins.open、io.FileIO、それらを別の名前で読み込んだものを含む）は、書くモード（w、a、x、+）か、
    モードが定数でないもの（* や ** で渡したものを含む）を挙げる。名前を文字列で渡す読み込み（__import__、import_module）、
    os の使わない関数を文字列で取り出す書き方（getattr(os, "remove")。名前が定数でなければ挙げる）、vars(os)、os.__dict__、
    sys.modules の決まった名前、文字列の定数を渡した exec と eval も、何を呼ぶかを確かめられないので挙げる。"""
    os_names, open_names, found = set(), {"open"}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "os" or (alias.name.startswith("os.") and alias.asname is None):
                    os_names.add(alias.asname or "os")
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            if node.module == "os":
                found.extend((node.lineno, "from os import " + alias.name) for alias in node.names
                             if alias.name == "*" or _forbidden_os_name(alias.name))
            elif node.module in ("io", "codecs", "builtins"):
                open_names.update(alias.asname or alias.name for alias in node.names if alias.name in ("open", "FileIO"))
    modules = {"io", "codecs", "builtins"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.asname for alias in node.names if alias.asname and alias.name in ("io", "codecs", "builtins"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and _is_os(node.value, os_names) \
                and (_forbidden_os_name(node.attr) or node.attr == "__dict__"):
            found.append((node.lineno, "os." + node.attr))
        elif isinstance(node, ast.Attribute) and node.attr in PATH_WRITE_METHODS and not _is_os(node.value, os_names):
            found.append((node.lineno, ".{}".format(node.attr)))
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "modules" \
                and isinstance(node.value.value, ast.Name) and node.value.value.id == "sys":
            key = node.slice  # Python 3.9 からは添字の式そのもの（ast.Index で包まない）
            if _const_str(key) and key.value.split(".")[0] in ("os", "subprocess", "shutil", "socket"):
                found.append((node.lineno, "sys.modules[{!r}]".format(key.value)))
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id == "__import__":
                found.append((node.lineno, "__import__"))
            elif isinstance(func, ast.Attribute) and func.attr == "import_module":
                found.append((node.lineno, "import_module"))
            elif isinstance(func, ast.Name) and func.id in ("exec", "eval") and node.args and _const_str(node.args[0]):
                found.append((node.lineno, "{}（文字列）".format(func.id)))
            elif isinstance(func, ast.Name) and func.id == "vars" and node.args and _is_os(node.args[0], os_names):
                found.append((node.lineno, "vars(os)"))
            elif isinstance(func, ast.Name) and func.id == "getattr" and len(node.args) >= 2 \
                    and _is_os(node.args[0], os_names):
                name = node.args[1]
                if not _const_str(name) or _forbidden_os_name(name.value):
                    found.append((node.lineno, "getattr(os, {})".format(repr(name.value) if _const_str(name) else "…")))
            elif (isinstance(func, ast.Name) and func.id in open_names) or (
                    isinstance(func, ast.Attribute) and func.attr in ("open", "FileIO") and isinstance(func.value, ast.Name)
                    and func.value.id in modules):
                mode = _open_mode(node)
                if mode is None or any(c in mode for c in "wax+"):
                    found.append((node.lineno, "open（モードが定数でない）" if mode is None else "open（モード {}）".format(mode)))
            elif isinstance(func, ast.Attribute) and func.attr == "replace" and len(node.args) == 1 and not node.keywords \
                    and not _is_os(func.value, os_names):
                found.append((node.lineno, ".replace（引数1つ。Path.replace）"))
            elif isinstance(func, ast.Attribute) and func.attr == "copy" and node.args:
                found.append((node.lineno, ".copy（引数あり。Path.copy）"))
            elif isinstance(func, ast.Name) and func.id == "getattr" and len(node.args) >= 2 and _const_str(node.args[1]) \
                    and node.args[1].value in PATH_WRITE_METHODS + ("replace", "copy"):
                found.append((node.lineno, "getattr(…, {!r})".format(node.args[1].value)))
            elif isinstance(func, ast.Attribute) and func.attr == "open" and not _is_os(func.value, os_names):
                # Path(…).open(mode) など、モジュールでないものの open。モードは1つ目の引数か mode=
                mode = _open_mode(node, first=True)
                if mode is None or any(c in mode for c in "wax+"):
                    found.append((node.lineno, ".open（モードが定数でない）" if mode is None else ".open（モード {}）".format(mode)))
    return sorted(found)


def imported_modules(tree):
    """import と from ... import の最上位のモジュールの名前の集合。相対の import は含めない。"""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            out.add(node.module.split(".")[0])
    return out


def files_problems(files, skill_name, file_budget=None, exact_budget=False):
    """配る一式のファイルを確かめる。files は {一式の中のパス（/ 区切り）: バイト列}。

    パスは配る一式のフォルダの中のパスで、.zip ではそのまま項目の名前になる。深さは、このパスの段数をファイル名を
    含めて数える（SKILL.md は1段、references/doc-types.md は2段）。skill_name はスキルの名前（配る一式のフォルダの名前、
    yomiyasu-mini）で、SKILL.md の name がこれと同じかを確かめる。None なら比べない。"""
    problems = []
    count = len(files)
    if count > MAX_FILES_TOTAL:
        problems.append("ファイルが {}個あり、上限の {}個を超えています。".format(count, MAX_FILES_TOTAL))
    if file_budget is not None:
        if exact_budget and count != file_budget:
            problems.append("ファイルが {}個あり、決めた数（file_budget）の {}個と違います。".format(count, file_budget))
        elif count > file_budget:
            problems.append("ファイルが {}個あり、決めた数（file_budget）の {}個を超えています。".format(count, file_budget))
    if "SKILL.md" not in files:
        problems.append("SKILL.md がフォルダの直下（.zip ではルート）にありません。")
    companions = [path for path in files if path != "SKILL.md"]
    if len(companions) > COWORK_MAX_COMPANION_FILES:
        problems.append("SKILL.md のほかのファイルが {}個あり、Copilot Cowork の上限の {}個を超えています。".format(
            len(companions), COWORK_MAX_COMPANION_FILES))
    companion_bytes = sum(len(files[path]) for path in companions)
    if companion_bytes > COWORK_COMPANION_TOTAL_MAX_BYTES:
        problems.append("SKILL.md のほかのファイルが合わせて {:,}バイトあり、Copilot Cowork の上限の {:,}バイトを超えています。".format(
            companion_bytes, COWORK_COMPANION_TOTAL_MAX_BYTES))
    for path in sorted(files):
        data = files[path]
        parts = path.split("/")
        if len(parts) > MAX_DEPTH:
            problems.append("{} の深さが {}段あり、上限の {}段を超えています（一式のルートから、ファイル名を含めて数えます）。".format(
                path, len(parts), MAX_DEPTH))
        for part in parts:
            if not FILE_NAME_RE.match(part) or part.startswith("."):
                problems.append("{} の名前に、英数字と . _ - 以外の字があるか、ドットで始まる部分があります。".format(path))
                break
        reserved = [part for part in parts if part.split(".")[0].upper() in WINDOWS_RESERVED_NAMES]
        if reserved:
            problems.append("{} の {} は Windows の予約名で、Copilot Cowork に置けません。".format(path, reserved[0]))
        ext = os.path.splitext(parts[-1])[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            problems.append("{} の拡張子は配る一式に置けません（置けるのは {}）。".format(path, "、".join(ALLOWED_EXTENSIONS)))
        if len(data) > FILE_MAX_BYTES:
            problems.append("{} が {:,}バイトあり、上限の {:,}バイトを超えています。".format(path, len(data), FILE_MAX_BYTES))
        if path != "SKILL.md" and len(data) > COWORK_COMPANION_FILE_MAX_BYTES:
            problems.append("{} が {:,}バイトあり、Copilot Cowork の SKILL.md のほかのファイル1つの上限の {:,}バイトを超えています。".format(
                path, len(data), COWORK_COMPANION_FILE_MAX_BYTES))
        if parts[0] == "references" and len(data) > REFERENCE_MAX_BYTES:
            problems.append("{} が {:,}バイトあり、参照ファイルの目安の {:,}バイトを超えています。".format(
                path, len(data), REFERENCE_MAX_BYTES))
        if ext == ".py":
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                problems.append("{} が UTF-8 で読めません。".format(path))
                continue
            problems.extend(script_problems(text, path))
        if path == "SKILL.md":
            if len(data) > COWORK_SKILL_MD_MAX_BYTES:
                problems.append("SKILL.md が {:,}バイトあり、Copilot Cowork の上限の {:,}バイトを超えています。".format(
                    len(data), COWORK_SKILL_MD_MAX_BYTES))
            try:
                problems.extend(skill_md_problems(data.decode("utf-8"), skill_name))
            except UnicodeDecodeError:
                problems.append("SKILL.md が UTF-8 で読めません。")
    return problems


def read_bundle(bundle_dir):
    """フォルダの中のファイルを {パス: バイト列} にする。シンボリックリンクとファイルでないものは問題として返す。"""
    files = {}
    problems = []
    for current, dirs, names in os.walk(bundle_dir):
        dirs.sort()
        for d in list(dirs):
            full = os.path.join(current, d)
            if os.path.islink(full):
                problems.append("{} はシンボリックリンクです。".format(os.path.relpath(full, bundle_dir)))
                dirs.remove(d)
        for name in sorted(names):
            full = os.path.join(current, name)
            rel = os.path.relpath(full, bundle_dir).replace(os.sep, "/")
            if os.path.islink(full) or not os.path.isfile(full):
                problems.append("{} はふつうのファイルではありません（シンボリックリンクなど）。".format(rel))
                continue
            with open(full, "rb") as handle:
                files[rel] = handle.read()
    return files, problems


def bundle_problems(bundle_dir, skill_name=None, file_budget=None, exact_budget=False):
    """フォルダの配る一式を確かめる。skill_name を省けば、フォルダの名前をスキルの名前にする。"""
    skill_name = skill_name or os.path.basename(os.path.normpath(bundle_dir))
    files, problems = read_bundle(bundle_dir)
    return problems + files_problems(files, skill_name, file_budget, exact_budget)


def zip_size_problems(size):
    """.zip の大きさ（バイト）を、Agent Builder と Copilot Cowork の上限と比べる。"""
    problems = []
    if size > ZIP_MAX_BYTES:
        problems.append(".zip が {:,}バイトあり、Agent Builder の上限の {:,}バイトを超えています。".format(size, ZIP_MAX_BYTES))
    if size > COWORK_ZIP_MAX_BYTES:
        problems.append(".zip が {:,}バイトあり、Copilot Cowork に上げる .zip の上限の {:,}バイトを超えています。".format(
            size, COWORK_ZIP_MAX_BYTES))
    return problems


def zip_problems(path, skill_name):
    """作った .zip を確かめる。項目の名前は配る一式の中のパスそのもので、SKILL.md は .zip のルートにあるものとする。

    skill_name はスキルの名前（配る一式のフォルダの名前）。.zip にはフォルダの名前がないので、SKILL.md の name と
    比べる値をここで渡す。None なら比べない。"""
    import zipfile
    problems = zip_size_problems(os.path.getsize(path))
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if names != sorted(names, key=lambda name: name.encode("utf-8")):
            problems.append(".zip の項目がパスの順に並んでいません。")
        if len(set(names)) != len(names):
            problems.append(".zip に同じ名前の項目があります。")
        if skill_name and any(name.startswith(skill_name + "/") for name in names):
            problems.append(".zip に先頭のフォルダ {}/ があります。フォルダを付けずに、SKILL.md を .zip のルートに置きます。".format(
                skill_name))
        files = {}
        for info in infos:
            if info.is_dir() or info.filename.endswith("/"):
                problems.append(".zip にフォルダの項目 {} があります。".format(info.filename))
                continue
            if info.file_size > FILE_MAX_BYTES:
                problems.append(".zip の項目 {} が {:,}バイトあり、上限を超えています。".format(info.filename, info.file_size))
            files[info.filename] = archive.read(info)
        problems.extend(files_problems(files, skill_name))
    return problems


def readme_problems(text):
    """README に書かないことが入っていないかを確かめる。"""
    problems = []
    for pattern, reason in README_FORBIDDEN:
        for match in re.finditer(pattern, text):
            line = text.count("\n", 0, match.start()) + 1
            problems.append("README の{}行目「{}」: {}。".format(line, match.group(0), reason))
    return problems


if __name__ == "__main__":
    # 使い方: python3 tools/limits.py <配る一式のフォルダ>
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print("使い方: python3 tools/limits.py <配る一式のフォルダ>")
        sys.exit(0 if len(sys.argv) == 2 else 2)
    found = bundle_problems(sys.argv[1])
    for item in found:
        print(item)
    print("問題 {}件".format(len(found)))
    sys.exit(1 if found else 0)
