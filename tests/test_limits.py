"""配る一式の上限の試験（値は tools/limits.py）。

SKILL.md は18,000字以下、description は280字以下、front matter は800字以内、スクリプトは1本90,000バイト以下、
ファイルの数は file_budget と同じ、深さは .zip のルートからファイル名を含めて3段以内、拡張子は Microsoft の文書にあるものだけ、
1ファイル25MB以下、.zip は50MB以下、README に書かないことがない、を確かめる。
Copilot Cowork の上限（SKILL.md は1,000,000バイト以下、SKILL.md のほかのファイルは20個以下で1つ5,000,000バイト以下、
合わせて10,000,000バイト以下、.zip は10,000,000バイト以下、ドットで始まる名前と Windows の予約名を置かない）も確かめる。
本番の生成物（skills/yomiyasu-mini/）があるときはそれを、なければ試験用の見本を確かめる。
"""
import io
import os
import re
import shutil
import sys
import unittest
import warnings
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _util  # noqa: E402

limits = _util.load_tool("limits")

GOOD_FRONT = ('---\nname: yomiyasu-mini\ndescription: 試験の説明。\nlicense: MIT\nmetadata:\n  version: "1.0.0"\n'
              '  source-repository: "nanaism/yomiyasu"\n  source-tag: "v2.2.2"\n'
              '  source-commit: "488dd37c0baa67ec65bf155aced9fa1a01d261e2"\n---\n')


def skill(body="# yomiyasu-mini\n\n本文。\n", front=GOOD_FRONT):
    return front + "\n" + body


class ToolCodingTest(unittest.TestCase):
    def test_tools_declare_utf8(self):
        # 道具も、作り直す人がそのまま動かす（Windows の Python 3.9 でも）
        tools = os.path.join(_util.REPO, "tools")
        for name in sorted(n for n in os.listdir(tools) if n.endswith(".py")):
            with self.subTest(name=name):
                self.assertTrue(declares_utf8(os.path.join(tools, name)), name)


class LimitValuesTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(limits.SKILL_MD_MAX_CHARS, 18000)
        self.assertEqual(limits.SKILL_MD_BODY_LIMIT, 20000)
        self.assertEqual(limits.DESCRIPTION_MAX_CHARS, 280)
        self.assertEqual(limits.FRONT_MATTER_MAX_CHARS, 800)
        self.assertEqual(limits.SCRIPT_MAX_BYTES, 90000)
        self.assertEqual(limits.REFERENCE_MAX_BYTES, 100000)
        self.assertEqual(limits.FILE_MAX_BYTES, 25000000)
        self.assertEqual(limits.ZIP_MAX_BYTES, 50000000)
        self.assertEqual(limits.MAX_FILES_TOTAL, 350)
        self.assertEqual(limits.MAX_DEPTH, 3)
        self.assertEqual(limits.COWORK_SKILL_MD_MAX_BYTES, 1000000)
        self.assertEqual(limits.COWORK_MAX_COMPANION_FILES, 20)
        self.assertEqual(limits.COWORK_COMPANION_FILE_MAX_BYTES, 5000000)
        self.assertEqual(limits.COWORK_COMPANION_TOTAL_MAX_BYTES, 10000000)
        self.assertEqual(limits.COWORK_ZIP_MAX_BYTES, 10000000)
        self.assertEqual(sorted(limits.WINDOWS_RESERVED_NAMES), sorted(
            ["AUX", "CON", "NUL", "PRN"] + ["COM{}".format(i) for i in range(1, 10)]
            + ["LPT{}".format(i) for i in range(1, 10)]))

    def test_skill_md(self):
        self.assertEqual(limits.skill_md_problems(skill(), "yomiyasu-mini"), [])
        long_body = "# yomiyasu-mini\n\n" + "あ" * (18000 - len(skill("")) - 18) + "\n"
        self.assertEqual(limits.skill_md_problems(skill(long_body)), [])
        self.assertTrue(any("18,000字" in p for p in limits.skill_md_problems(skill(long_body + "あい"))))
        self.assertTrue(limits.skill_md_problems("# 見出しだけ\n"))
        bad = GOOD_FRONT.replace("試験の説明。", "あ" * 281)
        self.assertTrue(any("280字" in p for p in limits.skill_md_problems(skill(front=bad))))
        self.assertTrue(any("800字" in p for p in limits.skill_md_problems(
            skill(front=GOOD_FRONT.replace("試験の説明。", "あ" * 270).replace("license: MIT\n", "license: MIT\n" + "x: " + "y" * 500 + "\n")))))
        self.assertTrue(limits.skill_md_problems(skill(front=GOOD_FRONT.replace("name: yomiyasu-mini", "name: Yomiyasu_Mini"))))
        self.assertTrue(limits.skill_md_problems(skill(), "other-name"))
        self.assertTrue(limits.skill_md_problems(skill(front=GOOD_FRONT.replace('  source-commit: "488dd37c0baa67ec65bf155aced9fa1a01d261e2"\n', ""))))
        self.assertTrue(limits.skill_md_problems(skill(front=GOOD_FRONT.replace("試験の説明。", "<b>説明</b>"))))

    def test_path_write_methods(self):
        # pathlib を読むために通したので、Path の書き込みのメソッドは1つずつ止める（呼んでも、取り出すだけでも）
        for method in limits.PATH_WRITE_METHODS:
            for src in ("from pathlib import Path\nPath('x').{}('y')\n", "from pathlib import Path\nf = Path('x').{}\n",
                        "from pathlib import Path\ngetattr(Path('x'), '{}')('y')\n"):
                with self.subTest(method=method, src=src):
                    self.assertTrue(limits.forbidden_calls(limits.ast.parse(src.format(method))), src.format(method))
        # replace と copy は名前の同じ str と dict のメソッドがあるので、引数の数で見分ける
        flagged = ("from pathlib import Path\nPath('x').replace('y')\n", "from pathlib import Path\nPath('x').copy('y')\n")
        allowed = ("'a'.replace('b', 'c')\n", "b'a'.replace(b'b', b'c')\n", "d = {}\nd.copy()\n", "[1].copy()\n",
                   "from pathlib import Path\nwith Path('x').open('rb') as h:\n    h.read()\n")
        for src in flagged:
            with self.subTest(src=src):
                self.assertTrue(limits.forbidden_calls(limits.ast.parse(src)))
        for src in allowed:
            with self.subTest(src=src):
                self.assertEqual(limits.forbidden_calls(limits.ast.parse(src)), [])

    def test_files(self):
        base = {"SKILL.md": skill().encode("utf-8"), "LICENSE.txt": b"MIT\n"}
        self.assertEqual(limits.files_problems(base, "yomiyasu-mini", 2, True), [])
        cases = {
            "深さ": dict(base, **{"references/lists/a/x.md": b"x"}),
            "LICENSE の拡張子": dict(base, LICENSE=b"x"),
            "拡張子": dict(base, **{"a.exe": b"x"}),
            "ドット": dict(base, **{".hidden.md": b"x"}),
            "英数字": dict(base, **{"名前.md": b"x"}),
            "90,000": dict(base, **{"scripts/a.py": b"#" * 90001}),
            "socket": dict(base, **{"scripts/a.py": b"import socket\n"}),
            "subprocess": dict(base, **{"scripts/a.py": b"from subprocess import run\n"}),
            "shutil": dict(base, **{"scripts/a.py": b"import shutil\n"}),
            "os.system": dict(base, **{"scripts/a.py": b"import os\nos.system('echo hi')\n"}),
            "os.remove": dict(base, **{"scripts/a.py": b"import os as o\no.remove('p')\n"}),
            "os.execv": dict(base, **{"scripts/a.py": b"import os\nos.execv('a', ['a'])\n"}),
            "from os import replace": dict(base, **{"scripts/a.py": b"from os import replace\n"}),
            "open（モード w）": dict(base, **{"scripts/a.py": b"open('cache.txt', 'w')\n"}),
            "open（モード r+b）": dict(base, **{"scripts/a.py": b"open('x', mode='r+b')\n"}),
            "open（モードが定数でない）": dict(base, **{"scripts/a.py": b"m = 'a'\nopen('x', m)\n"}),
            "__import__": dict(base, **{"scripts/a.py": b"__import__('subprocess')\n"}),
            "import_module": dict(base, **{"scripts/a.py": b"import importlib\nimportlib.import_module('subprocess')\n"}),
            "getattr(os, 'remove')": dict(base, **{"scripts/a.py": b"import os\ngetattr(os, 'remove')('x')\n"}),
            "vars(os)": dict(base, **{"scripts/a.py": b"import os\nvars(os)['system']('id')\n"}),
            "os.__dict__": dict(base, **{"scripts/a.py": b"import os\nos.__dict__['system']('id')\n"}),
            "3行目で os.system": dict(base, **{"scripts/a.py": b"import os\n\nos.path.os.system('id')\n"}),
            "os.utime": dict(base, **{"scripts/a.py": b"import os\nos.utime('x')\n"}),
            "os.fdopen": dict(base, **{"scripts/a.py": b"import os\nos.fdopen(1, 'w')\n"}),
            "3行目で open（モードが定数でない）": dict(base, **{"scripts/a.py": b"\n\nopen('x', **{'mode': 'w'})\n"}),
            "4行目で open（モードが定数でない）": dict(base, **{"scripts/a.py": b"\n\na = ('x', 'w')\nopen(*a)\n"}),
            "2行目で os.system": dict(base, **{"scripts/a.py": b"import os.path\nos.system('id')\n"}),
            "os.fchmod": dict(base, **{"scripts/a.py": b"import os\nos.fchmod(1, 0)\n"}),
            "5行目で open（モード w）": dict(base, **{"scripts/a.py": b"\n\n\nimport builtins\nbuiltins.open('x', 'w')\n"}),
            "6行目で open（モード w）": dict(base, **{"scripts/a.py": b"\n\n\n\nimport io\nio.FileIO('x', 'w')\n"}),
            "7行目で open（モード w）": dict(base, **{"scripts/a.py": b"\n\n\n\n\nfrom io import open as o\no('x', 'w')\n"}),
            "sys.modules['os']": dict(base, **{"scripts/a.py": b"import sys\nsys.modules['os'].remove('x')\n"}),
            "exec（文字列）": dict(base, **{"scripts/a.py": b"exec('import subprocess')\n"}),
            ".write_text": dict(base, **{"scripts/a.py": b"from pathlib import Path\nPath('x').write_text('y')\n"}),
            ".unlink": dict(base, **{"scripts/a.py": b"from pathlib import Path\nPath('x').unlink()\n"}),
            ".open（モード w）": dict(base, **{"scripts/a.py": b"from pathlib import Path\nPath('x').open('w')\n"}),
            ".open（モードが定数でない）": dict(base, **{"scripts/a.py": b"from pathlib import Path\nm = 'a'\nPath('x').open(m)\n"}),
            "読めません": dict(base, **{"scripts/a.py": b"def (:\n"}),
            "25,000,000": dict(base, **{"big.txt": b"x" * 25000001}),
            "100,000": dict(base, **{"references/rules.md": b"x" * 100001}),
        }
        for needle, files in cases.items():
            with self.subTest(needle=needle):
                problems = limits.files_problems(files, "yomiyasu-mini")
                self.assertTrue(any(needle in p for p in problems), problems)
        self.assertTrue(limits.files_problems({"a.md": b"x"}, "yomiyasu-mini"))
        self.assertTrue(limits.files_problems(base, "yomiyasu-mini", 3, True))
        self.assertTrue(limits.files_problems(base, "yomiyasu-mini", 1, False))
        # 351個では、Copilot Cowork の20個の上限の行にも「350」が入るので、Microsoft の上限の行だけを探す
        many = dict(base, **{"f{}.txt".format(i): b"x" for i in range(349)})
        self.assertTrue(any("ファイルが 351個あり、上限の 350個" in p for p in limits.files_problems(many, "yomiyasu-mini")))
        self.assertEqual(limits.files_problems({"SKILL.md": base["SKILL.md"], "scripts/a.py": b"import json\n"}, "yomiyasu-mini"), [])
        # 読むだけの open と os.path は使ってよい
        reading = (b"import os\nwith open(os.path.join('a', 'b'), 'rb') as h:\n    h.read()\nopen('c')\nos.getcwd()\n"
                   b"os.path.samestat(os.stat('.'), os.stat('..'))\nos.path.samefile('a', 'b')\n"
                   b"q = os.sep.replace('a', 'b')\nflag = getattr(os, 'O_NONBLOCK', 0)\nexec(compile('', 'x', 'exec'))\n"
                   b"from pathlib import Path\nwith Path('p').open('rb') as h:\n    h.read()\nPath('p').open()\n")
        self.assertEqual(limits.files_problems({"SKILL.md": base["SKILL.md"], "scripts/a.py": reading}, "yomiyasu-mini"), [])
        self.assertEqual(limits.files_problems(dict(base, **{"references/rules.md": b"x" * 100000}), "yomiyasu-mini"), [])
        # スキルの名前を None にすれば、SKILL.md の name は形だけを確かめる。
        self.assertEqual(limits.files_problems(base, None), [])
        self.assertTrue(limits.files_problems(base, "other-name"))

    def test_depth_counts_from_the_root(self):
        # 深さは .zip のルート（配る一式のフォルダの直下）から、ファイル名を含めて数える。先頭のフォルダは数えない。
        base = {"SKILL.md": skill().encode("utf-8")}
        for path in ("LICENSE.txt", "references/rules.md", "references/lists/x.md"):
            with self.subTest(path=path):
                self.assertEqual(limits.files_problems(dict(base, **{path: b"x"}), "yomiyasu-mini"), [])
        problems = limits.files_problems(dict(base, **{"references/lists/a/x.md": b"x"}), "yomiyasu-mini")
        self.assertTrue(any("references/lists/a/x.md の深さが 4段" in p and "上限の 3段" in p for p in problems), problems)
        self.assertEqual(len(problems), 1, problems)

    def test_cowork_limits(self):
        skill_md = skill().encode("utf-8")
        base = {"SKILL.md": skill_md, "LICENSE.txt": b"MIT\n"}
        # SKILL.md のほかのファイルは20個まで（LICENSE.txt も数える。SKILL.md は数えない）。
        twenty = dict(base, **{"references/f{}.md".format(i): b"x" for i in range(19)})
        self.assertEqual(len(twenty), 21)
        self.assertEqual(limits.files_problems(twenty, "yomiyasu-mini"), [])
        problems = limits.files_problems(dict(twenty, **{"references/f19.md": b"x"}), "yomiyasu-mini")
        self.assertTrue(any("ほかのファイルが 21個" in p and "Copilot Cowork の上限の 20個" in p for p in problems), problems)
        # 1つ5,000,000バイトまで。
        self.assertEqual(limits.files_problems(dict(base, **{"big.txt": b"x" * 5000000}), "yomiyasu-mini"), [])
        problems = limits.files_problems(dict(base, **{"big.txt": b"x" * 5000001}), "yomiyasu-mini")
        self.assertTrue(any("big.txt が 5,000,001バイト" in p and "5,000,000バイト" in p for p in problems), problems)
        # 合わせて10,000,000バイトまで。
        two = {"SKILL.md": skill_md, "a.txt": b"x" * 5000000, "b.txt": b"x" * 5000000}
        self.assertEqual(limits.files_problems(two, "yomiyasu-mini"), [])
        problems = limits.files_problems(dict(two, **{"c.txt": b"x"}), "yomiyasu-mini")
        self.assertTrue(any("合わせて 10,000,001バイト" in p and "10,000,000バイト" in p for p in problems), problems)
        # SKILL.md は1,000,000バイトまで（18,000字の上限のほうが先に当たるが、Copilot Cowork の上限も別に確かめる）。
        head = skill("# yomiyasu-mini\n\n").encode("utf-8")
        exact = limits.files_problems({"SKILL.md": head + b"x" * (1000000 - len(head))}, "yomiyasu-mini")
        self.assertFalse(any("Copilot Cowork" in p for p in exact), exact)
        problems = limits.files_problems({"SKILL.md": head + b"x" * (1000001 - len(head))}, "yomiyasu-mini")
        self.assertTrue(any("SKILL.md が 1,000,001バイト" in p and "Copilot Cowork の上限の 1,000,000バイト" in p
                            for p in problems), problems)
        # ドットで始まる名前（隠しファイルとフォルダ）は置かない。
        for path in (".hidden.md", "references/.x.md", ".config/x.md"):
            with self.subTest(path=path):
                problems = limits.files_problems(dict(base, **{path: b"x"}), "yomiyasu-mini")
                self.assertTrue(any("ドットで始まる" in p for p in problems), problems)
        # Windows の予約名は、大文字と小文字を区別せず、拡張子が付いていても置かない。
        for path in ("CON.md", "references/aux.md", "nul/x.md", "scripts/com1.py", "LPT9.txt", "prn.tar.txt"):
            with self.subTest(path=path):
                problems = limits.files_problems(dict(base, **{path: b"x"}), "yomiyasu-mini")
                self.assertTrue(any("Windows の予約名" in p for p in problems), problems)
        self.assertEqual(limits.files_problems(dict(base, **{"references/console.md": b"x", "references/com10.md": b"x",
                                                             "references/lpt.md": b"x"}), "yomiyasu-mini"), [])

    def test_bundle_rejects_symlink(self):
        folder = os.path.join(_util.temp_dir(self), "yomiyasu-mini")
        os.makedirs(folder)
        with open(os.path.join(folder, "SKILL.md"), "w", encoding="utf-8") as handle:
            handle.write(skill())
        os.symlink(os.path.join(folder, "SKILL.md"), os.path.join(folder, "link.md"))
        self.assertTrue(any("シンボリックリンク" in p for p in limits.bundle_problems(folder)))

    def write_zip(self, entries):
        path = os.path.join(_util.temp_dir(self), "a.zip")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # 同じ名前の項目を入れたときの zipfile の警告
            with zipfile.ZipFile(path, "w") as archive:
                for name, data in entries:
                    archive.writestr(name, data)
        return path

    def test_zip(self):
        # SKILL.md を .zip のルートに置き、先頭のフォルダを付けない形だけを通す。
        good = [("LICENSE.txt", b"MIT\n"), ("SKILL.md", skill().encode("utf-8")), ("references/rules.md", b"x")]
        self.assertEqual(limits.zip_problems(self.write_zip(good), "yomiyasu-mini"), [])
        self.assertEqual(limits.zip_problems(self.write_zip(good), None), [])
        problems = limits.zip_problems(self.write_zip(good), "other-name")
        self.assertTrue(any("other-name" in p for p in problems), problems)
        # 1.2.0 までの形（先頭のフォルダ yomiyasu-mini/ の下に入れる）は通さない。
        problems = limits.zip_problems(self.write_zip([("yomiyasu-mini/" + n, d) for n, d in good]), "yomiyasu-mini")
        self.assertTrue(any("先頭のフォルダ yomiyasu-mini/" in p for p in problems), problems)
        self.assertTrue(any("SKILL.md がフォルダの直下（.zip ではルート）" in p for p in problems), problems)
        problems = limits.zip_problems(self.write_zip([("other/SKILL.md", good[1][1])]), None)
        self.assertTrue(any("SKILL.md がフォルダの直下（.zip ではルート）" in p for p in problems), problems)
        cases = {
            "フォルダの項目 references/": good[:2] + [("references/", b"")] + good[2:],
            "順に並んでいません": [good[1], good[0], good[2]],
            "同じ名前": good + [("references/rules.md", b"y")],
            "深さが 4段": good[:2] + [("references/lists/a/x.md", b"x")] + good[2:],
            "Copilot Cowork の上限の 20個": good + [("scripts/f{:02d}.py".format(i), b"x = 1\n") for i in range(19)],
        }
        for needle, entries in cases.items():
            with self.subTest(needle=needle):
                problems = limits.zip_problems(self.write_zip(entries), "yomiyasu-mini")
                self.assertTrue(any(needle in p for p in problems), problems)

    def test_zip_size(self):
        self.assertEqual(limits.zip_size_problems(10000000), [])
        problems = limits.zip_size_problems(10000001)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("Copilot Cowork", problems[0])
        problems = limits.zip_size_problems(50000001)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(any("Agent Builder の上限の 50,000,000バイト" in p for p in problems), problems)

    def test_readme_words(self):
        self.assertEqual(limits.readme_problems("Microsoft が公開している上限に合わせ、SKILL.md を18,000字以下にしています。\n"), [])
        for text in ("claude.ai で使えます", "動作は未確認です", "ほかの環境では確かめていません", "今後対応する予定です",
                     "2026年10月に公開", "2026-10-21", "Copilot で動きます", "Co-Authored-By: x"):
            with self.subTest(text=text):
                self.assertTrue(limits.readme_problems(text))


# PEP 263 の文字コードの宣言（1行目か2行目のコメント）
CODING_RE = re.compile(rb"^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)")


def declares_utf8(path):
    with open(path, "rb") as handle:
        lines = handle.read().split(b"\n")[:2]
    return any((m := CODING_RE.match(line)) and m.group(1).lower() in (b"utf-8", b"utf8") for line in lines)


class BundleCheck:
    """配る一式のフォルダを確かめる共通の試験。bundle、budget、name を持つクラスで使う。"""

    def test_scripts_declare_utf8(self):
        # Python 3.9 は、文字コードの宣言のないソースの長い行を BUFSIZ（Windows で512バイト）ずつ読み、区切りで割れた字を
        # 「Non-UTF-8 code」で止める。配るスクリプトは利用者がそのまま動かすので、1行目か2行目に宣言を置く
        scripts = os.path.join(self.bundle, "scripts")
        names = sorted(n for n in os.listdir(scripts) if n.endswith(".py"))
        self.assertTrue(names)
        for name in names:
            with self.subTest(name=name):
                self.assertTrue(declares_utf8(os.path.join(scripts, name)), name)

    def test_bundle_limits(self):
        self.assertEqual(limits.bundle_problems(self.bundle, "yomiyasu-mini", self.budget, exact_budget=True), [])

    def test_skill_md_and_front_matter(self):
        with open(os.path.join(self.bundle, "SKILL.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertLessEqual(len(text), limits.SKILL_MD_MAX_CHARS)
        block, body = limits.split_front_matter(text)
        self.assertLessEqual(len(block), limits.FRONT_MATTER_MAX_CHARS)
        fm = limits.parse_front_matter(block)
        self.assertEqual(fm["name"], "yomiyasu-mini")
        self.assertLessEqual(len(fm["description"]), limits.DESCRIPTION_MAX_CHARS)
        self.assertEqual(fm["license"], "MIT")

    def test_scripts_compile_and_help(self):
        work = os.path.join(_util.temp_dir(self), "yomiyasu-mini")
        shutil.copytree(self.bundle, work)
        scripts = os.path.join(work, "scripts")
        names = sorted(n for n in os.listdir(scripts) if n.endswith(".py")) if os.path.isdir(scripts) else []
        self.assertTrue(names)
        for name in names:
            with self.subTest(script=name):
                with open(os.path.join(scripts, name), encoding="utf-8") as handle:
                    compile(handle.read(), name, "exec")
                done = _util.run(os.path.join(scripts, name), "--help", cwd="/")
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                if name == "mini_check.py":
                    self.assertNotIn("yomiyasu-mini-check:", done.stdout.split("\n")[0])
                    self.assertNotIn("ran version=", done.stdout)
        self.assertNotIn("__pycache__", os.listdir(scripts))

    def test_forbidden_strings_absent(self):
        for path, data in sorted(_util.read_tree(self.bundle).items()):
            if path.endswith((".md", ".py")):
                text = data.decode("utf-8")
                for item in self.forbidden:
                    self.assertNotIn(item, text, path)
                self.assertNotIn("Co-Authored-By", text, path)

    def test_cowork_limits(self):
        # Copilot Cowork の上限を、値ごとに確かめる（test_bundle_limits でも files_problems が確かめる）。
        files = _util.read_tree(self.bundle)
        companions = {path: data for path, data in files.items() if path != "SKILL.md"}
        self.assertLessEqual(len(files["SKILL.md"]), limits.COWORK_SKILL_MD_MAX_BYTES)
        self.assertLessEqual(len(companions), limits.COWORK_MAX_COMPANION_FILES)
        self.assertLessEqual(sum(len(data) for data in companions.values()), limits.COWORK_COMPANION_TOTAL_MAX_BYTES)
        for path, data in sorted(companions.items()):
            self.assertLessEqual(len(data), limits.COWORK_COMPANION_FILE_MAX_BYTES, path)

    def test_zip_size(self):
        # .zip の項目の名前は、配る一式のフォルダの中のパスそのもの（先頭のフォルダを付けない）。
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            for path, data in sorted(_util.read_tree(self.bundle).items()):
                archive.writestr(path, data)
        self.assertEqual(limits.zip_size_problems(len(buffer.getvalue())), [])
        self.assertLessEqual(len(buffer.getvalue()), limits.ZIP_MAX_BYTES)
        self.assertLessEqual(len(buffer.getvalue()), limits.COWORK_ZIP_MAX_BYTES)


class FixtureBundleTest(BundleCheck, unittest.TestCase):
    """試験用の見本（tests/fixtures/basic/expected）。本体の木がなくても回る。"""

    def setUp(self):
        self.bundle = os.path.join(_util.FIXTURES, "basic", "expected", _util.OUTPUT_DIR)
        table = _util.load_json(os.path.join(_util.FIXTURES, "basic", "extract", "table.json"))
        self.budget = table["file_budget"]
        self.forbidden = table["forbidden_strings"]


class RealBundleTest(BundleCheck, unittest.TestCase):
    """本番の抽出表（extract/table.json）から一時フォルダに生成したもの。抽出表がまだなければ飛ばす。

    コミット済みの skills/yomiyasu-mini/ がこれと同じバイトであることは、test_generate の
    RealGenerateTest.test_committed_output_matches（と CI の generate --check）が確かめる。
    """

    def setUp(self):
        root = _util.real_output(self)
        table_path = _util.REAL_TABLE
        self.bundle = os.path.join(root, _util.OUTPUT_DIR)
        table = _util.load_json(table_path)
        self.budget = table["file_budget"]
        self.forbidden = list(table.get("forbidden_strings", []))
        for path in _util.table_files(table_path)[1:]:
            self.forbidden += _util.load_json(path).get("forbidden_strings", [])

    def test_reference_files_fit_the_budget(self):
        # 参照ファイルは1本 100,000 バイト以下に収める（自前の目安。Microsoft の上限ではない）。
        # v2.2.2 の calques.md の追記で rules.md が 101,669 バイトになり、r-stance を doc-types.md に移した。
        folder = os.path.join(self.bundle, "references")
        names = sorted(n for n in os.listdir(folder) if n.endswith(".md"))
        self.assertTrue(names)
        for name in names:
            size = os.path.getsize(os.path.join(folder, name))
            self.assertLessEqual(size, limits.REFERENCE_MAX_BYTES, "references/{} が {:,}バイトあります".format(name, size))

    def test_readme_has_only_facts(self):
        # 公開する README は2つ（リポジトリのルートと、測定の記録）。どちらも同じ決まりで見る。
        for name in ("README.md", os.path.join("measurement", "README.md")):
            with self.subTest(name=name):
                path = os.path.join(_util.REPO, name)
                self.assertTrue(os.path.isfile(path), "{} がありません".format(name))
                with open(path, encoding="utf-8") as handle:
                    self.assertEqual(limits.readme_problems(handle.read()), [])


class GenerateEnforcesLimitsTest(unittest.TestCase):
    """生成の道具が、上限を超えたものを本番の出力に書かないこと。"""

    def test_oversized_skill_md_is_not_written(self):
        main = _util.require_main(self)
        tree = _util.copy_main(self, main)
        repo = _util.copy_fixture(self)
        with open(os.path.join(repo, "extract", "own", "intro.md"), "w", encoding="utf-8") as handle:
            handle.write("# yomiyasu-mini\n\n" + "あ" * 18001 + "\n")
        table = os.path.join(repo, "extract", "table.json")
        done = _util.generate("--source", tree, "--commit", _util.table_commit(table), "--table", table, "--accept")
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("LIMIT", done.stderr)
        self.assertFalse(os.path.exists(os.path.join(repo, "skills")))


if __name__ == "__main__":
    unittest.main()
