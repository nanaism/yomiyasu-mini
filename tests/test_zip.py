"""Agent Builder に上げる .zip の試験（tools/build_zip.py）。

2回作ると同じバイトになること、項目の並び、時刻、圧縮しないこと、先頭のフォルダを付けず SKILL.md を .zip のルートに
置くこと、中身が配る一式と同じこと、コメント、README のロゴ（assets/）、拡張子のない LICENSE、MANIFEST.json が
入らないこと、Copilot Cowork の上限を超える一式と、SKILL.md の name がフォルダの名前と違う一式からは作らないことを
確かめる。
"""
import hashlib
import json
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _util  # noqa: E402

limits = _util.load_tool("limits")

# 試験用の見本（tests/fixtures/basic/expected）から作った .zip の sha256。Python 3.9 と 3.14 で同じになる。
# 見本を作り直したら、この値も書き換える。
FIXTURE_ZIP_SHA256 = "ebf4686f248f5de45b06c4f6dc5b78b972ba4e76b6e8e4719d1e48c542d72bb7"


class ZipCheck:
    """root（MANIFEST.json と skills/yomiyasu-mini/ があるフォルダ）を持つクラスで使う。"""

    def build(self, name):
        out = os.path.join(_util.temp_dir(self), name)
        done = _util.build_zip("--root", self.root, "--out", out)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(out, "rb") as handle:
            return out, handle.read()

    def test_twice_same_bytes(self):
        _, a = self.build("a.zip")
        _, b = self.build("b.zip")
        self.assertEqual(hashlib.sha256(a).hexdigest(), hashlib.sha256(b).hexdigest())
        self.assertEqual(a, b)

    def test_entries(self):
        path, data = self.build("a.zip")
        self.assertLessEqual(len(data), limits.ZIP_MAX_BYTES)
        self.assertLessEqual(len(data), limits.COWORK_ZIP_MAX_BYTES)
        self.assertEqual(limits.zip_problems(path, "yomiyasu-mini"), [])
        bundle = _util.read_tree(os.path.join(self.root, _util.OUTPUT_DIR))
        manifest = _util.load_json(os.path.join(self.root, "MANIFEST.json"))
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            names = [i.filename for i in infos]
            self.assertEqual(names, sorted(names, key=lambda n: n.encode("utf-8")))
            # 項目の名前は、配る一式のフォルダの中のパスそのもの（先頭のフォルダを付けない）。
            self.assertEqual(names, sorted(bundle, key=lambda n: n.encode("utf-8")))
            for info in infos:
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.create_system, 3)
                self.assertEqual(info.external_attr >> 16, 0o100644)
                self.assertFalse(info.is_dir())
                self.assertEqual(archive.read(info), bundle[info.filename])
            comment = archive.comment.decode("utf-8")
        self.assertEqual(comment, "yomiyasu-mini {}; {} {} {}".format(
            manifest["version"], manifest["source"]["repository"], manifest["source"]["tag"],
            manifest["source"]["commit"]))
        for name in names:
            self.assertFalse(name.startswith(("yomiyasu-mini/", "skills/", "/")), name)
            self.assertNotIn("assets/", name)
            self.assertNotEqual(name.split("/")[-1], "MANIFEST.json")
            self.assertNotEqual(name.split("/")[-1], "LICENSE")
            self.assertLessEqual(len(name.split("/")), limits.MAX_DEPTH)
        # SKILL.md は .zip のルートに置く。
        self.assertIn("SKILL.md", names)


class FixtureZipTest(ZipCheck, unittest.TestCase):
    def setUp(self):
        self.root = _util.copy_fixture(self, expected=True)

    def test_known_bytes(self):
        _, data = self.build("a.zip")
        self.assertEqual(hashlib.sha256(data).hexdigest(), FIXTURE_ZIP_SHA256)

    def test_extra_file_stops(self):
        with open(os.path.join(self.root, _util.OUTPUT_DIR, ".DS_Store"), "wb") as handle:
            handle.write(b"x")
        out = os.path.join(_util.temp_dir(self), "a.zip")
        done = _util.build_zip("--root", self.root, "--out", out)
        self.assertEqual(done.returncode, 2)
        self.assertIn(".DS_Store", done.stderr)
        self.assertFalse(os.path.exists(out))

    def test_edited_file_stops(self):
        with open(os.path.join(self.root, _util.OUTPUT_DIR, "SKILL.md"), "a", encoding="utf-8") as handle:
            handle.write("手で足した行\n")
        out = os.path.join(_util.temp_dir(self), "a.zip")
        done = _util.build_zip("--root", self.root, "--out", out)
        self.assertEqual(done.returncode, 2)
        self.assertIn("sha256", done.stderr)
        self.assertFalse(os.path.exists(out))

    def test_measure_variant_is_refused(self):
        path = os.path.join(self.root, "MANIFEST.json")
        manifest = _util.load_json(path)
        manifest["measure_variant"] = True
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle)
        done = _util.build_zip("--root", self.root, "--out", os.path.join(_util.temp_dir(self), "a.zip"))
        self.assertEqual(done.returncode, 2)

    def test_missing_manifest_stops(self):
        os.remove(os.path.join(self.root, "MANIFEST.json"))
        done = _util.build_zip("--root", self.root, "--out", os.path.join(_util.temp_dir(self), "a.zip"))
        self.assertEqual(done.returncode, 2)
        self.assertIn("MANIFEST.json", done.stderr)

    def add_files(self, files):
        """配る一式にファイルを足し、MANIFEST.json にも書き足す（生成し直さずに、作るときの上限を試すため）。"""
        path = os.path.join(self.root, "MANIFEST.json")
        manifest = _util.load_json(path)
        for rel, data in sorted(files.items()):
            full = os.path.join(self.root, _util.OUTPUT_DIR, *rel.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as handle:
                handle.write(data)
            manifest["files"].append({"path": _util.OUTPUT_DIR + "/" + rel, "bytes": len(data),
                                      "sha256": hashlib.sha256(data).hexdigest()})
        _util.write_json(path, manifest)

    def assertBuildStops(self, *needles):
        out = os.path.join(_util.temp_dir(self), "a.zip")
        done = _util.build_zip("--root", self.root, "--out", out)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        for needle in needles:
            self.assertIn(needle, done.stderr)
        self.assertFalse(os.path.exists(out))
        self.assertFalse(os.path.exists(out + ".tmp-build-zip"))

    def test_cowork_companion_count(self):
        # SKILL.md のほかのファイルが20個までなら作り、21個なら止める（Copilot Cowork の上限）。
        others = len(_util.read_tree(os.path.join(self.root, _util.OUTPUT_DIR))) - 1
        self.add_files({"references/extra{:02d}.md".format(i): b"x\n" for i in range(20 - others)})
        path, _ = self.build("a.zip")
        self.assertEqual(limits.zip_problems(path, "yomiyasu-mini"), [])
        self.add_files({"references/extra20.md": b"x\n"})
        self.assertBuildStops("21個", "Copilot Cowork")

    def test_cowork_companion_size_stops(self):
        self.add_files({"big.txt": b"x" * 5000001})
        self.assertBuildStops("big.txt", "5,000,000バイト")

    def test_skill_name_must_match_the_folder(self):
        # .zip にはフォルダの名前が残らないので、作る前に SKILL.md の name と output_dir のフォルダの名前を比べる。
        os.rename(os.path.join(self.root, _util.OUTPUT_DIR), os.path.join(self.root, "skills", "other-name"))
        path = os.path.join(self.root, "MANIFEST.json")
        manifest = _util.load_json(path)
        manifest["output_dir"] = "skills/other-name"
        for item in manifest["files"]:
            item["path"] = item["path"].replace(_util.OUTPUT_DIR + "/", "skills/other-name/", 1)
        _util.write_json(path, manifest)
        self.assertBuildStops("「other-name」")


class RealZipTest(ZipCheck, unittest.TestCase):
    """本番の抽出表から一時フォルダに生成したものから作る .zip。抽出表がまだなければ飛ばす。"""

    def setUp(self):
        self.root = _util.real_output(self)


class CommittedZipTest(ZipCheck, unittest.TestCase):
    """コミットする生成物（リポジトリの skills/yomiyasu-mini/ と MANIFEST.json）から作る .zip。CI と同じ形。"""

    def setUp(self):
        _util.require_real_table(self)
        _util.require_committed_output(self)
        self.root = _util.REPO


if __name__ == "__main__":
    unittest.main()
