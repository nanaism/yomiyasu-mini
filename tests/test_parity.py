"""mini_check.py が、本体の yomiyasu_diff.diff() と同じ値を出すかを確かめる。

比べる値: meaning_risks（全種類）、markers、new_words、lost_words、type_changes と、--fail-on に当たる件数。
本体と mini は、この試験と同じ Python で動かす。この試験は何も生成しない。生成物は tools/generate.py で作る。

入力（どれも公開しているもの）:
- 本体の tests/corpus の組（yomiyasu_rewritten の書き直しと、元の raw_ai か blacklist_ai の文。v2.1.1、v2.2.2、v2.4.0、v2.5.0、v3.0.0 では48組）。
  文書の種類なしと pr の2通り。CLI（--json）でも同じ値になるかを見る。
- 本体の試験を一時フォルダの写しで走らせ、diff() に渡された入力をその場で集めたもの（集めた入力は保存しない）。
  走らせるのは、本文に「diff(」がある試験のファイルだけ（v2.1.1 では75本のうち36本で、集まる入力は全部を走らせたときと同じ
  3,885件。v2.2.2 では89本のうち41本で3,919件、v2.4.0 では96本のうち43本で4,130件、v2.5.0 では101本のうち45本で4,153件、v3.0.0 では108本のうち45本で4,166件）。ファイルごとに別のプロセスと別の写しで、並べて走らせる。

場所:
- 本体の木: 環境変数 YOMIYASU_MAIN。なければ、このリポジトリの _main/（CI が本体を取り出す場所）。
- mini のスクリプト: 環境変数 YOMIYASU_MINI_SCRIPTS。なければ skills/yomiyasu-mini/scripts/。
どちらかがないときは飛ばす。YOMIYASU_REQUIRE_MAIN=1 のときは、飛ばさずに失敗にする。
本体の試験の入力を集める段を飛ばすときは YOMIYASU_PARITY_HARVEST=0、全部の試験のファイルを走らせるときは all にする。"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("YOMIYASU_MAIN") or REPO / "_main").resolve()
MINI_SCRIPTS = Path(os.environ.get("YOMIYASU_MINI_SCRIPTS") or REPO / "skills" / "yomiyasu-mini" / "scripts").resolve()
MAIN_SCRIPTS = MAIN / "skills" / "yomiyasu" / "scripts"
# CLI の試験は本体の tests/corpus を作業フォルダにして、組を相対のパスで渡す（mini_check は作業フォルダの外を読まない）
CORPUS = MAIN / "tests" / "corpus"
NOT_RUN_INPUT = "yomiyasu-mini-check: not_run reason=input"
REQUIRE = os.environ.get("YOMIYASU_REQUIRE_MAIN") == "1"
KEYS = ("meaning_risks", "markers", "new_words", "lost_words", "type_changes")

# 本体の試験を写しの木で走らせ、diff() に渡された (元, 後, doc_type) を JSON に書く。別のプロセスで動かす
# （本体の試験が sys.modules や作業フォルダを変えても、この試験に響かないようにするため）。
HARVEST = r'''
import hashlib, json, os, sys, unittest
root, pattern, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "scripts"))
os.chdir(root)
import yomiyasu_diff as D
seen, inputs = set(), []
original = D.diff
def wrapped(orig_raw, rw_raw, stance=None, *, encoding_notes=None, doc_type=None, reader=None, **extra):
    if isinstance(orig_raw, str) and isinstance(rw_raw, str) and (doc_type is None or isinstance(doc_type, str)):
        key = hashlib.sha256(json.dumps([orig_raw, rw_raw, doc_type]).encode("ascii")).hexdigest()
        if key not in seen:
            seen.add(key)
            inputs.append([orig_raw, rw_raw, doc_type])
    # extra は本体 v2.2.0 で足された words（語の一覧）など。そのまま渡す（差分と候補は変わらない）
    return original(orig_raw, rw_raw, stance, encoding_notes=encoding_notes, doc_type=doc_type, reader=reader, **extra)
D.diff = wrapped
suite = unittest.defaultTestLoader.discover(os.path.join(root, "tests"), pattern=pattern,
                                            top_level_dir=os.path.join(root, "tests"))
with open(os.devnull, "w") as sink:
    result = unittest.TextTestRunner(stream=sink, verbosity=0).run(suite)
with open(out, "w", encoding="ascii") as handle:
    json.dump({"tests_run": result.testsRun, "inputs": inputs}, handle)
'''


def harvest(main_root):
    """本体の試験を写しで走らせ、diff() の入力を集める。[(元, 後, doc_type)] と走らせた試験の数を返す。"""
    tests = Path(main_root) / "tests"
    every = os.environ.get("YOMIYASU_PARITY_HARVEST") == "all"
    names = sorted(path.name for path in tests.glob("test_*.py")
                   if every or "diff(" in path.read_text(encoding="utf-8", errors="replace"))
    env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["GIT_OPTIONAL_LOCKS"] = "0"

    def one(name):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "main")
            shutil.copytree(str(main_root), root, ignore=shutil.ignore_patterns(".git", "__pycache__", "_main"))
            out = os.path.join(tmp, "inputs.json")
            run = subprocess.run([sys.executable, "-I", "-B", "-c", HARVEST, root, name, out], cwd=root, env=env,
                                 capture_output=True, timeout=1800)
            if run.returncode != 0:
                raise AssertionError("{}: {}".format(name, run.stderr.decode("utf-8", "replace")[-2000:]))
            with open(out, encoding="ascii") as handle:
                return json.load(handle)

    with ThreadPoolExecutor(max_workers=max(1, min(4, os.cpu_count() or 1))) as pool:
        results = list(pool.map(one, names))
    seen, inputs = set(), []
    for result in results:
        for item in result["inputs"]:
            key = json.dumps(item)
            if key not in seen:
                seen.add(key)
                inputs.append(item)
    return inputs, sum(result["tests_run"] for result in results), len(names)


_STATE = {}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def setUpModule():
    # 本体と mini のフォルダに __pycache__ を作らない（mini のフォルダは zip にそのまま入る）
    sys.dont_write_bytecode = True
    missing = []
    if not (MAIN_SCRIPTS / "yomiyasu_diff.py").is_file():
        missing.append("本体の木（{}）に skills/yomiyasu/scripts/yomiyasu_diff.py がない。YOMIYASU_MAIN で指す".format(MAIN))
    if not (MINI_SCRIPTS / "mini_check.py").is_file():
        missing.append("mini のスクリプト（{}）がまだない。tools/generate.py で生成してから回す".format(MINI_SCRIPTS))
    if missing:
        if REQUIRE:
            raise AssertionError("; ".join(missing))
        raise unittest.SkipTest("; ".join(missing))
    _STATE["main"] = _load(MAIN_SCRIPTS / "yomiyasu_diff.py", "yomiyasu_diff_main_for_mini_parity")
    _STATE["mini"] = _load(MINI_SCRIPTS / "mini_check.py", "yomiyasu_mini_check_for_parity")


def _dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _main_values(main, orig, rw, doc_type, encoding_notes=None):
    d = main.diff(orig, rw, None, encoding_notes=encoding_notes, doc_type=doc_type)
    return {key: d[key] for key in KEYS}, d["fail_on_meaning_risk_count"]


def corpus_pairs():
    corpus = MAIN / "tests" / "corpus"
    pairs = []
    for path in sorted((corpus / "yomiyasu_rewritten").glob("*.md")):
        if path.name.endswith("_bl.md"):
            source = corpus / "blacklist_ai" / (path.name[:-len("_bl.md")] + ".md")
        else:
            source = corpus / "raw_ai" / path.name
        pairs.append((source, path))
    return pairs


class CorpusParity(unittest.TestCase):
    def test_corpus_pairs_function(self):
        main, mini = _STATE["main"], _STATE["mini"]
        pairs = corpus_pairs()
        self.assertTrue(pairs, "本体の tests/corpus/yomiyasu_rewritten に組がない")
        risks = 0
        for source, final in pairs:
            self.assertTrue(source.is_file(), "元の文がない: {}".format(source))
            orig, orig_info, problem = main._read_input(str(source))
            self.assertIsNone(problem)
            rw, rw_info, problem = main._read_input(str(final))
            self.assertIsNone(problem)
            notes = main._encoding_notes(orig_info, rw_info)
            for doc_type in (None, "pr"):
                with self.subTest(pair=final.name, doc_type=doc_type):
                    want, counted = _main_values(main, orig, rw, doc_type, notes)
                    got = mini.check(orig, rw, doc_type)
                    for key in KEYS:
                        self.assertEqual(_dump(got[key]), _dump(want[key]), key)
                    self.assertEqual(mini.fail_on_count(got["meaning_risks"]), counted)
                    risks += len(want["meaning_risks"])
        self.assertGreater(risks, 0, "どの組でも恐れが出ていない（比べる意味が薄い）")

    def test_corpus_pairs_cli(self):
        main = _STATE["main"]
        script = MINI_SCRIPTS / "mini_check.py"
        for source, final in corpus_pairs():
            with self.subTest(pair=final.name):
                orig, orig_info, _ = main._read_input(str(source))
                rw, rw_info, _ = main._read_input(str(final))
                want, counted = _main_values(main, orig, rw, None, main._encoding_notes(orig_info, rw_info))
                run = subprocess.run([sys.executable, "-I", "-B", str(script), "--source", os.path.relpath(str(source), str(CORPUS)),
                                      "--final", "-", "--json"], input=final.read_bytes(), capture_output=True, timeout=120,
                                     cwd=str(CORPUS))
                self.assertEqual(run.returncode, 0, run.stdout.decode("utf-8", "replace")[-500:])
                got = json.loads(run.stdout.decode("utf-8"))
                self.assertEqual(got["status"], "ran")
                for key in KEYS:
                    self.assertEqual(_dump(got[key]), _dump(json.loads(_dump(want[key]))), key)
                self.assertEqual(got["counted"], counted)
                self.assertEqual(got["meaning_risk_count"], len(want["meaning_risks"]))
                self.assertEqual(got["status_line"], "yomiyasu-mini-check: ran version={} base={}@{} meaning_risk={} "
                                 "counted={}".format(got["version"], got["source"]["tag"], got["source"]["commit"][:7],
                                                     len(want["meaning_risks"]), counted))


    def test_corpus_pairs_stdin(self):
        # --stdin（本体の run --stdin と同じ区切りの行）で原文と最終稿を1つの標準入力にまとめても、本体と同じ値になる。
        # 原文の部分は最終稿の区切りの行の前まで（行末の改行を含む）なので、改行で終わらない原文には改行を1つ足して渡し、
        # 本体にも同じバイト列を渡して比べる。
        main = _STATE["main"]
        script = MINI_SCRIPTS / "mini_check.py"
        for source, final in corpus_pairs():
            with self.subTest(pair=final.name):
                src, fin = source.read_bytes(), final.read_bytes()
                if not src.endswith(b"\n"):
                    src += b"\n"
                want, counted = _main_values(main, main.decode_source(src)[0], main.decode_source(fin)[0], None)
                data = b"<<<yomiyasu:original>>>\n" + src + b"<<<yomiyasu:final>>>\n" + fin
                run = subprocess.run([sys.executable, "-I", "-B", str(script), "--stdin", "--json"], input=data,
                                     capture_output=True, timeout=120, cwd=tempfile.gettempdir())
                self.assertEqual(run.returncode, 0, run.stdout.decode("utf-8", "replace")[-500:])
                got = json.loads(run.stdout.decode("utf-8"))
                self.assertEqual(got["status"], "ran")
                for key in KEYS:
                    self.assertEqual(_dump(got[key]), _dump(json.loads(_dump(want[key]))), key)
                self.assertEqual(got["counted"], counted)


@unittest.skipIf(os.environ.get("YOMIYASU_PARITY_HARVEST") == "0", "YOMIYASU_PARITY_HARVEST=0")
class HarvestParity(unittest.TestCase):
    def test_inputs_from_main_tests(self):
        main, mini = _STATE["main"], _STATE["mini"]
        inputs, tests_run, files = harvest(MAIN)
        self.assertGreater(tests_run, 0)
        self.assertGreater(len(inputs), 100, "本体の試験から集めた入力が少ない: {}".format(len(inputs)))
        compared = 0
        kinds = set()
        for index, (orig, rw, doc_type) in enumerate(inputs):
            try:
                want, counted = _main_values(main, orig, rw, doc_type)
            except Exception as error:
                with self.subTest(index=index, main_error=type(error).__name__):
                    with self.assertRaises(type(error)):
                        mini.check(orig, rw, doc_type)
                continue
            compared += 1
            kinds.update(risk["kind"] for risk in want["meaning_risks"])
            got = mini.check(orig, rw, doc_type)
            with self.subTest(index=index, doc_type=doc_type):
                for key in KEYS:
                    self.assertEqual(_dump(got[key]), _dump(want[key]), key)
                self.assertEqual(mini.fail_on_count(got["meaning_risks"]), counted)
        self.assertGreater(compared, 100)
        # v2.1.1 と v2.2.2 の本体の試験の入力では、meaning_risks の20種類がすべて出る
        self.assertGreaterEqual(len(kinds), 15, sorted(kinds))


class CliStatus(unittest.TestCase):
    """状態の行と終了コード。"""

    def run_cli(self, script, *args, stdin=b""):
        run = subprocess.run([sys.executable, "-I", "-B", str(script)] + list(args), input=stdin, capture_output=True,
                             timeout=120, cwd=str(CORPUS))
        return run.returncode, run.stdout.decode("utf-8").splitlines()

    def test_status_lines(self):
        source, final = (os.path.relpath(str(path), str(CORPUS)) for path in corpus_pairs()[0])
        code, lines = self.run_cli(MINI_SCRIPTS / "mini_check.py", "--source", source, "--final", final)
        self.assertEqual(code, 0)
        self.assertRegex(lines[1], r"^yomiyasu-mini-check: ran version=\S+ base=\S+@[0-9a-f]{7} meaning_risk=\d+ counted=\d+$")
        self.assertEqual(lines[-1], lines[1])
        code, lines = self.run_cli(MINI_SCRIPTS / "mini_check.py", "--help")
        self.assertEqual(code, 0)
        self.assertFalse([line for line in lines if line.startswith("yomiyasu-mini-check:")])
        self.assertTrue([line for line in lines if "--stdin" in line])
        code, lines = self.run_cli(MINI_SCRIPTS / "mini_check.py", "--source", "-", "--final", "-")
        self.assertEqual((code, lines[1], lines[-1]), (2, "yomiyasu-mini-check: not_run reason=input",
                                                       "yomiyasu-mini-check: not_run reason=input"))

    def test_missing_or_broken_part(self):
        source, final = (os.path.relpath(str(path), str(CORPUS)) for path in corpus_pairs()[0])
        parts = sorted(path.name for path in MINI_SCRIPTS.glob("mini_*.py") if path.name != "mini_check.py")
        self.assertTrue(parts)
        for name, broken in [(parts[0], None), (parts[-1], b"def broken(:\n")]:
            with tempfile.TemporaryDirectory() as tmp, self.subTest(part=name, broken=bool(broken)):
                folder = Path(tmp) / "a" / "scripts"
                shutil.copytree(str(MINI_SCRIPTS), str(folder), ignore=shutil.ignore_patterns("__pycache__"))
                if broken:
                    with open(str(folder / name), "ab") as handle:
                        handle.write(broken)
                else:
                    (folder / name).unlink()
                code, lines = self.run_cli(folder / "mini_check.py", "--source", source, "--final", final)
                self.assertEqual((code, lines[1], lines[-1]), (3, "yomiyasu-mini-check: not_run reason=check_error",
                                                               "yomiyasu-mini-check: not_run reason=check_error"))
                self.assertFalse(list(folder.rglob("__pycache__")))

    def test_no_main_status_line(self):
        for path in sorted(MINI_SCRIPTS.glob("*.py")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("yomiyasu-check: ", text, path.name)


class CliInput(unittest.TestCase):
    """--stdin の区切りと、読むファイルの場所（作業フォルダの中だけ。点で始まる名前のファイルとフォルダの中は読まない）。"""

    ORIG = "新しい枕は首の疲れに配慮した形です。この設定で通知を止めることができます。\n".encode("utf-8")
    FINAL = "新しい枕は首の疲れを軽減します。この設定で通知を止めます。\n".encode("utf-8")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / "work"
        self.work.mkdir()
        (self.work / "o.md").write_bytes(self.ORIG)
        (self.work / "f.md").write_bytes(self.FINAL)

    def run_cli(self, *args, stdin=b""):
        run = subprocess.run([sys.executable, "-I", "-B", str(MINI_SCRIPTS / "mini_check.py")] + list(args), input=stdin,
                             capture_output=True, timeout=120, cwd=str(self.work))
        return run.returncode, run.stdout.decode("utf-8")

    def assertNotRunInput(self, code, out, *needles):
        lines = out.splitlines()
        self.assertEqual((code, lines[1], lines[-1]), (2, NOT_RUN_INPUT, NOT_RUN_INPUT), out)
        for needle in needles:
            self.assertIn(needle, out)

    def test_files_in_the_working_folder(self):
        before = sorted(p.name for p in self.work.iterdir())
        code, out = self.run_cli("--source", "o.md", "--final", "f.md")
        self.assertEqual(code, 0, out)
        self.assertRegex(out.splitlines()[1], r" meaning_risk=2 counted=0$")
        # 作業フォルダの中なら、絶対パスと .. を含むパスも読む
        (self.work / "sub").mkdir()
        for source in (str(self.work / "o.md"), "sub/../o.md"):
            with self.subTest(source=source):
                self.assertEqual(self.run_cli("--source", source, "--final", "f.md"), (0, out))
        # 何も書かない
        self.assertEqual(sorted(p.name for p in self.work.iterdir()), before + ["sub"])
        self.assertEqual(list((self.work / "sub").iterdir()), [])

    def test_outside_and_dot_paths_are_not_read(self):
        outside = self.root / "outside.md"
        outside.write_bytes(self.ORIG)
        (self.work / ".hidden").mkdir()
        (self.work / ".hidden" / "o.md").write_bytes(self.ORIG)
        (self.work / ".o.md").write_bytes(self.ORIG)
        cases = [(str(outside), "作業フォルダの外"), ("../outside.md", "作業フォルダの外"),
                 (".hidden/o.md", "点で始まる"), (".o.md", "点で始まる")]
        try:
            (self.work / "link.md").symlink_to(outside)
            cases.append(("link.md", "作業フォルダの外"))
        except (OSError, NotImplementedError):
            pass   # シンボリックリンクを作れない環境（権限のない Windows など）
        for path, needle in cases:
            for side in ("--source", "--final"):
                with self.subTest(path=path, side=side):
                    args = (["--source", path, "--final", "f.md"] if side == "--source"
                            else ["--source", "o.md", "--final", path])
                    code, out = self.run_cli(*args)
                    self.assertNotRunInput(code, out, needle, "--stdin で渡してください")

    def test_stdin_form_gives_the_same_values_as_files(self):
        data = b"<<<yomiyasu:original>>>\n" + self.ORIG + b"<<<yomiyasu:final>>>\n" + self.FINAL
        variants = {"LF": (data, self.ORIG, self.FINAL),
                    "CRLF": (data.replace(b"\n", b"\r\n"), self.ORIG.replace(b"\n", b"\r\n"),
                             self.FINAL.replace(b"\n", b"\r\n")),
                    "BOM と前の空行": (b"\xef\xbb\xbf\n \n" + data, self.ORIG, self.FINAL),
                    "最終稿が先": (b"<<<yomiyasu:final>>>\n" + self.FINAL + b"<<<yomiyasu:original>>>\n" + self.ORIG,
                                   self.ORIG, self.FINAL)}
        for name, (stdin, orig, final) in variants.items():
            with self.subTest(variant=name):
                (self.work / "a.md").write_bytes(orig)
                (self.work / "b.md").write_bytes(final)
                code, want = self.run_cli("--source", "a.md", "--final", "b.md", "--json")
                self.assertEqual(code, 0, want)
                code, got = self.run_cli("--stdin", "--json", stdin=stdin)
                self.assertEqual(code, 0, got)
                self.assertEqual(json.loads(got), json.loads(want))
                code, text = self.run_cli("--stdin", stdin=stdin)
                self.assertEqual((code, text), (0, self.run_cli("--source", "a.md", "--final", "b.md")[1]))

    def test_stdin_errors(self):
        good = b"<<<yomiyasu:original>>>\nA\n<<<yomiyasu:final>>>\nB\n"
        cases = {
            "<<<yomiyasu:final>>> の行がありません": b"<<<yomiyasu:original>>>\nA\n",
            "<<<yomiyasu:original>>> の行がありません": b"<<<yomiyasu:final>>>\nB\n",
            "<<<yomiyasu:final>>> の行が2つ以上あります": good + b"<<<yomiyasu:final>>>\nC\n",
            "空白以外の最初の行が区切りの行ではありません": b"A\n" + good,
            "3行目の「<<<yomiyasu:final>>> 」が区切りの行と一字一句同じではありません": good.replace(
                b"<<<yomiyasu:final>>>", b"<<<yomiyasu:final>>> "),
            "資料は渡せません": b"<<<yomiyasu:original>>>\nA\n<<<yomiyasu:material>>>\nM\n<<<yomiyasu:final>>>\nB\n",
            "の行がありません": b"",
        }
        for needle, data in cases.items():
            with self.subTest(needle=needle):
                code, out = self.run_cli("--stdin", stdin=data)
                self.assertNotRunInput(code, out, needle, "<<<yomiyasu:original>>>\n（書き直す前の原文）")
        for args in (["--stdin", "--source", "o.md"], ["--stdin", "--final", "-"]):
            with self.subTest(args=args):
                code, out = self.run_cli(*args, stdin=good)
                self.assertNotRunInput(code, out, "--stdin と --source、--final は一緒に使えません。")
        code, out = self.run_cli("--stdin", "--json", stdin=b"")
        self.assertEqual((code, json.loads(out)["status_line"]), (2, NOT_RUN_INPUT))

    def test_text_output_names_counted_instead_of_fail_on(self):
        # 能力の言い方が消えた候補と、原文にない「〜します」の候補。本体の文は「--fail-on には数えません。」
        code, out = self.run_cli("--source", "o.md", "--final", "f.md")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("状態の行の counted= には数えません。"), 2, out)
        self.assertNotIn("--fail-on", out)


if __name__ == "__main__":
    unittest.main()
