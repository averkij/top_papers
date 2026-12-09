import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from scripts.build_pages import build_pages


class BuildPagesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.output = self.root / "payload"
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True)

    def put(self, rel, data=b"test"):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_payload_preserves_paths_and_source_files(self):
        keep = ("index.html", "zh.html", "CNAME", "d/2026-12-01.html",
                "m/2026-12.html", "u/index.html", "assets/pdf/title.jpg",
                "assets/json-public/ok.json", "img/20261201/figure.png")
        omit = ("assets/json/cache.json", "assets/img_data/cache.json",
                "log.txt", "logs/2026-12-01.txt", ".github/workflows/test.yml")
        for path in keep + omit:
            self.put(path)
        big = self.put("assets/pdf/title_img/large.jpg")
        Image.effect_noise((1100, 800), 60).convert("RGB").save(big, quality=95)
        large_bg = self.put("img/20261201/large.jpg")
        large_bg.write_bytes(big.read_bytes())
        small = self.put("img/20261201/small.jpeg")
        Image.new("RGB", (300, 240)).save(small)
        original = big.read_bytes()
        self.git("add", ".")
        self.put("untracked.txt")

        with contextlib.redirect_stdout(io.StringIO()):
            files, resized, size = build_pages(self.repo, self.output)
        self.assertEqual((files, resized), (len(keep) + 3, 2))
        self.assertEqual(size, sum(p.stat().st_size for p in self.output.rglob("*") if p.is_file()))
        for path in keep:
            self.assertEqual((self.output / path).read_bytes(), (self.repo / path).read_bytes())
        for path in omit + ("untracked.txt",):
            self.assertFalse((self.output / path).exists())
        optimized = self.output / "assets/pdf/title_img/large.jpg"
        with Image.open(optimized) as cover:
            self.assertEqual(max(cover.size), 640)
            cover.load()
        self.assertLess(optimized.stat().st_size, len(original))
        self.assertEqual(big.read_bytes(), original)
        self.assertEqual((self.output / "img/20261201/small.jpeg").read_bytes(), small.read_bytes())

    def test_does_not_replace_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            build_pages(self.repo, self.output)
        with self.assertRaises(ValueError):
            build_pages(self.repo, self.repo / "payload")


if __name__ == "__main__":
    unittest.main()
