from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "skills" / "ai-annual-report" / "scripts" / "render.py"


class Styles(unittest.TestCase):
    def test_gallery_matches_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            md = (ROOT / "README.md").read_text("utf-8")
            for name, theme in [("research", "signal"), ("code", "signal"),
                                ("growth", "paper"), ("music", "pop")]:
                with self.subTest(name=name):
                    dest = Path(temp) / (name + ".html")
                    subprocess.run([sys.executable, "-B", str(RENDER), "--demo", name,
                                    "--out", str(dest)], check=True, capture_output=True)
                    self.assertEqual(md.count(".github.io/AI-Annual-Report/" + dest.name + ")"), 2)
                    self.assertEqual(dest.read_bytes(), (ROOT / "showcase" / dest.name).read_bytes())
                    page = dest.read_text("utf-8")
                    self.assertIn('data-theme="' + theme + '"', page)
                    self.assertEqual("data:image/webp;base64," in page, name == "research")
                    self.assertIn("AI 年度报告", page)
