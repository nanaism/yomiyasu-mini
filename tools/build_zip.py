#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Agent Builder に上げる .zip を、配る一式（skills/yomiyasu-mini/）から作る。

使い方:
  python3 -B tools/build_zip.py [--root <リポジトリ>] --out dist/yomiyasu-mini-<版>.zip

- 入れるのは MANIFEST.json の files のうち、output_dir（skills/yomiyasu-mini/）の下にあるものだけ。
  フォルダにほかのファイル（__pycache__、.DS_Store を含む）があるか、中身が MANIFEST.json の sha256 と違えば止める。
- 項目の名前はフォルダの中のパスそのもの（SKILL.md、LICENSE.txt、references/doc-types.md、scripts/mini_check.py など）で、
  先頭のフォルダを付けない。SKILL.md は .zip のルートに来る。Microsoft の文書の Agent Builder の例
  （https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-add-skills ）が SKILL.md を
  .zip のルートに置いているのに合わせた。Copilot Cowork の画面から上げる .zip の説明も、ルートに SKILL.md を置く形である。
  項目はパスの順（UTF-8 のバイトの順）に並べ、フォルダの項目は入れない。
- 圧縮しない（ZIP_STORED）。時刻は 1980-01-01 00:00:00、create_system は 3、属性は 0644 に固める。
  同じ中身からは、いつ作っても同じバイトになる。
- zip のコメントに、スキルの名前と版、本体のリポジトリとタグとコミットを入れる
  （「yomiyasu-mini <版>; nanaism/yomiyasu <タグ> <40桁のコミット>」の形）。
- 作る前と作ったあとに、tools/limits.py の上限（Microsoft の宣言型エージェントと Copilot Cowork の上限、mini の目安）を
  確かめる。SKILL.md の name が output_dir のフォルダの名前と違うときも止める。
終了コード: 0 作った、2 止めた（何も書いていない）。
"""
import argparse
import hashlib
import io
import json
import os
import sys
import zipfile

sys.dont_write_bytecode = True

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TOOLS_DIR)
PROG = "yomiyasu-mini build_zip"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def _load_limits():
    name = "yomiyasu_mini_limits"
    if name in sys.modules:
        return sys.modules[name]
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS_DIR, "limits.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


limits = _load_limits()


def collect(root):
    """MANIFEST.json と配る一式を照らし、(スキルの名前, [(フォルダの中のパス, バイト列)], コメント, 問題) を返す。

    スキルの名前は output_dir のフォルダの名前（yomiyasu-mini）。.zip の項目の名前には付けず、コメントと、
    SKILL.md の name との照合に使う。"""
    problems = []
    manifest_path = os.path.join(root, "MANIFEST.json")
    try:
        with open(manifest_path, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, ValueError) as error:
        return None, [], "", ["MANIFEST.json を読めません（{}）。先に tools/generate.py で生成してください。".format(error)]
    if manifest.get("format") != "yomiyasu-mini-manifest":
        return None, [], "", ["MANIFEST.json の format が yomiyasu-mini-manifest ではありません。"]
    if manifest.get("measure_variant"):
        return None, [], "", ["測定用の写し（measure_variant）からは .zip を作りません。"]
    output_dir = manifest.get("output_dir", "")
    prefix = output_dir.rstrip("/") + "/"
    skill_name = output_dir.rstrip("/").split("/")[-1]
    listed = {}
    for item in manifest.get("files", []):
        path = item.get("path", "")
        if path.startswith(prefix):
            listed[path[len(prefix):]] = item
    bundle_dir = os.path.join(root, output_dir)
    files, read_problems = limits.read_bundle(bundle_dir)
    problems += read_problems
    for rel in sorted(set(files) - set(listed)):
        problems.append("{}{} は MANIFEST.json にありません（__pycache__ や .DS_Store も入れません）。".format(prefix, rel))
    for rel in sorted(set(listed) - set(files)):
        problems.append("{}{} がありません。".format(prefix, rel))
    for rel in sorted(set(files) & set(listed)):
        if hashlib.sha256(files[rel]).hexdigest() != listed[rel].get("sha256"):
            problems.append("{}{} の中身が MANIFEST.json の sha256 と違います。生成し直してください。".format(prefix, rel))
    source = manifest.get("source", {})
    comment = "{} {}; {} {} {}".format(skill_name, manifest.get("version"), source.get("repository"),
                                       source.get("tag"), source.get("commit"))
    entries = sorted(((rel, files[rel]) for rel in files if rel in listed), key=lambda x: x[0].encode("utf-8"))
    return skill_name, entries, comment, problems


def build(entries, comment):
    """決まった形の .zip のバイト列を作る。項目の名前はフォルダの中のパスそのもの（SKILL.md は .zip のルート）。"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.comment = comment.encode("utf-8")
        for rel, data in entries:
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="build_zip.py", description="Agent Builder に上げる .zip を作ります。")
    parser.add_argument("--root", default=REPO_DIR, metavar="リポジトリ",
                        help="MANIFEST.json と skills/yomiyasu-mini/ があるフォルダ。既定はこのリポジトリ。")
    parser.add_argument("--out", required=True, metavar="出力の .zip")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    skill_name, entries, comment, problems = collect(os.path.realpath(args.root))
    if skill_name is not None:
        problems += limits.files_problems(dict(entries), skill_name)
    if problems:
        print("{}: 止めました。何も書いていません。".format(PROG), file=sys.stderr)
        for line in problems:
            print(line, file=sys.stderr)
        return 2
    data = build(entries, comment)
    size_problems = limits.zip_size_problems(len(data))
    if size_problems:
        print("{}: .zip が上限に合わないので止めました。何も書いていません。".format(PROG), file=sys.stderr)
        for line in size_problems:
            print(line, file=sys.stderr)
        return 2
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    temp = out + ".tmp-build-zip"
    with open(temp, "wb") as handle:
        handle.write(data)
    after = limits.zip_problems(temp, skill_name)
    if after:
        os.remove(temp)
        print("{}: 作った .zip が上限に合いません。消しました。".format(PROG), file=sys.stderr)
        for line in after:
            print(line, file=sys.stderr)
        return 2
    os.replace(temp, out)
    print("{}: {} を作りました（{}個、{:,}バイト、sha256 {}）。".format(
        PROG, out, len(entries), len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
