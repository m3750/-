import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

PATCH = Path(sys.argv.pop(1)).resolve()
REGISTRY = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else None


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extraction = tempfile.TemporaryDirectory()
        with ZipFile(PATCH) as archive:
            assert archive.testzip() is None
            archive.extractall(cls.extraction.name)
        cls.tools = Path(cls.extraction.name) / "DCM90s_v4.8.5/tools"
        sys.path.insert(0, str(cls.tools))
        import repair
        import png
        cls.fix = repair
        cls.png = png

    @classmethod
    def tearDownClass(cls):
        cls.extraction.cleanup()

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        self.mod = self.base / "steamapps/common/Sea Power/Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin"
        (self.mod / "vessels").mkdir(parents=True)
        self.profiles = self.mod / "ui/profiles"
        self.profiles.mkdir(parents=True)
        self.state = self.base / "state"
        self.oh, self.bh = self.fix.UNITS
        registry = self.mod / "dcm90_registry.tsv"
        body = [u.alias + "\t" + "\t".join(["value"] * 9) for u in self.fix.UNITS]
        if REGISTRY:
            body = [r for r in REGISTRY.read_text().splitlines() if len(r.split("\t")) == 10]
        registry.write_text("DCM90-ROSTER-1\n" + "\n".join(body) + "\n")

    def execute(self, mode, success=True):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", str(self.tools / "start.py"),
                            mode, str(self.mod)], capture_output=True, encoding="utf8",
                           env={**os.environ, "LOCALAPPDATA": str(self.state)})
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)
        return p.stdout

    def image(self, width=640, transparent=False):
        output = io.BytesIO()
        colors = [(125,133,142,0 if transparent else 255),
                  (135,143,152,0 if transparent else 255)]
        self.png.Writer(width, 80, greyscale=False, alpha=True).write(
            output, [list(colors[0])*(width//2)+list(colors[1])*(width-width//2)]*80)
        return output.getvalue()

    def targets(self, unit):
        return [self.profiles / (k + ".png") for k in (unit.raw, unit.alias)]

    def test_missing_mesh_apply_repeat_check_undo(self):
        weak = self.image()
        for p in self.targets(self.oh):
            p.write_bytes(weak)
        unrelated = self.profiles / "usn_ssgn_ohio.png"
        unrelated.write_bytes(b"leave alone")
        expected_files = 4 + (sum(len(set((u.raw,u.alias))) for u in self.fix.VARIANTS) if REGISTRY else 0)
        self.assertIn(f"파일 {expected_files}개", self.execute("check"))
        self.assertFalse(self.targets(self.bh)[0].exists())
        self.assertIn(f"파일 {expected_files}개", self.execute("apply"))
        for unit in (*self.fix.UNITS, *(self.fix.VARIANTS if REGISTRY else [])):
            donor = (self.tools / "profiles" / unit.art_file).read_bytes()
            self.assertTrue(self.fix.has_detail(donor))
            for p in self.targets(unit):
                self.assertEqual(p.read_bytes(), donor)
        self.assertIn("파일 0개", self.execute("apply"))
        self.assertIn("파일 0개", self.execute("check"))
        self.assertIn(f"파일 {expected_files}개", self.execute("undo"))
        self.assertEqual(unrelated.read_bytes(), b"leave alone")
        self.assertTrue(all(p.read_bytes() == weak for p in self.targets(self.oh)))
        self.assertFalse(any(p.exists() for p in self.targets(self.bh)))

    def test_dedicated_workshop_outranks_fallback(self):
        self.execute("apply")
        exact = self.base / "steamapps/workshop/content/1286220" / self.oh.workshop_id / "ui/profiles"
        exact.mkdir(parents=True)
        dedicated = self.image(width=512)
        (exact / (self.oh.raw + ".png")).write_bytes(dedicated)
        self.assertIn("전용 그림", self.execute("apply"))
        for dest in self.targets(self.oh):
            self.assertEqual(dest.read_bytes(), dedicated)
        self.execute("undo")
        self.assertFalse(self.targets(self.oh)[0].exists())

    def test_alias_supplies_raw_and_changes_to_custom_images_are_preserved(self):
        raw, alias = self.targets(self.oh)
        alias.write_bytes(self.image(width=512))
        self.execute("apply")
        self.assertEqual(raw.read_bytes(), alias.read_bytes())
        custom = self.image(width=510)
        raw.write_bytes(custom)
        self.execute("apply")
        self.assertEqual(raw.read_bytes(), custom)
        self.assertNotEqual(raw.read_bytes(), alias.read_bytes())

    def test_invalid_or_transparent_replaced(self):
        for f, content in zip(self.targets(self.oh), [self.image(512, True), self.image()[:-12]]):
            f.write_bytes(content)
        self.execute("apply")
        self.assertEqual(self.targets(self.oh)[0].read_bytes(), self.targets(self.oh)[1].read_bytes())
        self.assertEqual(self.fix.sha(self.targets(self.oh)[0]), self.oh.art_hash)

    def test_full_catalogue_read_only(self):
        self.targets(self.oh)[0].write_bytes(self.image(width=512))
        self.targets(self.bh)[0].write_bytes(self.image())
        import csv
        before = {f.name: f.read_bytes() for f in self.profiles.iterdir()}
        self.execute("audit")
        output = max(self.tools.parent.glob("My_Preview_Audit_*.csv"))
        with output.open(encoding="utf-8-sig", newline="") as stream:
            rows = {r["등록 ID"]: r for r in csv.DictReader(stream)}
        self.assertEqual(len(rows), 2229 if REGISTRY else 2)
        self.assertEqual(rows[self.oh.alias]["로컬 모드 원본 ID"], "그림 있음")
        self.assertIn("의심", rows[self.bh.alias]["로컬 모드 원본 ID"])
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.profiles.iterdir()})

    def test_korean_reapply_and_undo(self):
        import json
        source = os.environ.get("KOREAN484_INPUT")
        result = os.environ.get("KOREAN485_OUTPUT")
        if not source or not result:
            self.skipTest("requires Korean game overlay to test its exact binary")
        folder = self.mod.parent / "DCM한글패치"
        folder.mkdir()
        dll = folder / "SONSSAM_DCM_Korean.dll"
        old = Path(source).read_bytes()
        dll.write_bytes(old)
        record = {"files":[{"path": dll.name, "size":len(old), "sha256":self.fix.sha(old)}]}
        manifest = folder / "PACKAGE_MANIFEST.json"
        manifest.write_text(json.dumps(record))
        original_manifest = manifest.read_bytes()
        self.assertIn("파일 2개", self.execute("korean-check"))
        self.assertEqual(old,dll.read_bytes())
        self.assertIn("파일 2개", self.execute("korean-apply"))
        self.assertEqual(dll.read_bytes(), Path(result).read_bytes())
        item = json.loads(manifest.read_bytes())["files"][0]
        self.assertEqual((item["size"], item["sha256"]), (dll.stat().st_size, self.fix.sha(dll)))
        self.assertIn("파일 0개", self.execute("korean-apply"))
        self.assertIn("파일 2개", self.execute("korean-undo"))
        self.assertEqual(old,dll.read_bytes())
        self.assertEqual(original_manifest,manifest.read_bytes())
        dll.write_bytes(b"custom")
        self.execute("korean-apply", success=False)
        self.assertEqual(b"custom",dll.read_bytes())
        self.assertEqual(original_manifest,manifest.read_bytes())

    def test_unregistered_unit_skipped(self):
        f = self.mod / "dcm90_registry.tsv"
        f.write_text("\n".join(s for s in f.read_text().splitlines() if not s.startswith(self.bh.alias + "\t")))
        self.assertIn("등록표에 없음", self.execute("apply"))
        self.assertFalse(any(p.exists() for p in self.targets(self.bh)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
