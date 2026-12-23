import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from datetime import timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "ai-annual-report" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import render
import collect


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.story = json.loads((render.ASSETS / "demo.json").read_text("utf-8"))
        self.card = json.loads((render.ASSETS / "card.json").read_text("utf-8"))

    def test_demo_matches_renderer(self):
        self.assertEqual(render.report(self.story, demo=True),
                         (ROOT / "showcase/index.html").read_text("utf-8"))
        self.assertEqual(render.share_card(self.card),
                         (ROOT / "showcase/card.html").read_text("utf-8"))

    def test_research_editions(self):
        data = json.loads((render.ASSETS / "research.json").read_text("utf-8"))
        self.assertEqual(len(data["events"]), 48)
        self.assertEqual(sum(len(e.get("prompts", {})) for e in data["events"]), 19)
        self.assertEqual(len({e["project"] for e in data["events"] if "project" in e}), 4)
        self.assertEqual(len(data["questions"]), 4)
        self.assertEqual(len(data["portrait"]), 3)
        with TemporaryDirectory() as tmp:
            for suffix in ("txt", "html"):
                filename = "research." + suffix
                path = Path(tmp) / filename
                subprocess.run([sys.executable, "-B", str(SCRIPTS / "render.py"),
                                "--demo", "research", "--out", str(path)], check=True, capture_output=True)
                page = path.read_text("utf-8")
                self.assertEqual(page, (ROOT / "showcase" / filename).read_text("utf-8"))
                self.assertIn("虚构示例", page)
                if suffix == "txt":
                    self.assertIn("共 776 次会话　ChatGPT 537 次 · Codex 239 次", page)
                    self.assertIn("4 个项目，共 6 次交付", page)
                    self.assertEqual(page.count("问 Codex　「"), 8)
                    self.assertEqual(page.count("问 ChatGPT　「"), 11)

    def test_album_isolation(self):
        data = json.loads((render.ASSETS / "research.json").read_text("utf-8"))
        album = render.ASSETS / "frames/album.json"
        page = render.report(data, demo=True, album=album)
        self.assertEqual(page.count("data:image/webp;base64,"), 6)
        self.assertNotIn("data:image/webp;base64,", render.report(data))
        self.assertNotIn("data:image/webp;base64,", render.share_card(self.card))
        self.assertNotIn("data:image/webp;base64,", render.text_report(data))

    def test_album_validation(self):
        source = render.ASSETS / "frames"
        meta = json.loads((source / "album.json").read_text("utf-8"))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "album.json"
            local = path.parent / "sample.webp"
            local.write_bytes((source / "avenue.webp").read_bytes())
            base = dict(next(f for f in meta["frames"] if f["file"] == "avenue.webp"), file=local.name)
            for update, reviewed in [({}, False), (dict(event="E99"), True),
                                     (dict(file="../sample.webp"), True), (dict(place="other"), True)]:
                path.write_text(json.dumps(dict(reviewed=reviewed, frames=[dict(base, **update)])), "utf-8")
                with self.assertRaises(ValueError):
                    render.read_album(path, self.story)
            path.write_text(json.dumps(dict(reviewed=True, frames=[base])), "utf-8")
            self.assertEqual(len(render.read_album(path, self.story)), 1)
            local.write_bytes(local.read_bytes() + b"extra")
            with self.assertRaises(ValueError):
                render.read_album(path, self.story)

    def test_activity_requires_known_ordered_months(self):
        data = json.loads((render.ASSETS / "research.json").read_text("utf-8"))
        for field, value in [("month", 2), ("Codex", -1), ("ChatGPT", None), ("ChatGPT", 0.5)]:
            row = dict(data["activity"][0], **{field: value})
            with self.assertRaises(ValueError):
                render.validate(dict(data, activity=[row] + data["activity"][1:]))
        with self.assertRaises(ValueError):
            render.validate(dict(data, activity=data["activity"][:-1]))

    def test_prompt_field_limits(self):
        for obj in [{}, {"Extra": "text"}, {"Codex": "a" * 301}, {"ChatGPT": ""}]:
            self.story["events"][0]["prompts"] = obj
            with self.assertRaises(ValueError):
                render.validate(self.story)
        self.story["events"][0]["prompts"] = {"ChatGPT": "</script><p>"}
        self.assertNotIn("</script><p>", render.report(self.story))

    def test_text_demo(self):
        text = render.text_report(self.story, demo=True)
        self.assertEqual(text, (ROOT / "showcase/annual.txt").read_text("utf-8"))
        self.assertIn("虚构示例", text)
        self.assertIn("2 个项目，共 3 次交付", text)
        self.assertIn("七月《雨声，剪到第五版》", text)
        self.assertNotIn("E08", text)
        self.assertNotIn("<script", text)
        self.assertTrue(text.endswith(self.story["letter"][-1] + "\n"))

    def test_text_partial(self):
        d = self.story
        d.pop("life_note")
        d.update(events=d["events"][:1], questions=[], portrait=[], through=2)
        text = render.text_report(d)
        self.assertIn("私人收藏", text)
        self.assertIn("二月　暂无记录", text)
        self.assertIn("写给此刻的你", text)
        self.assertNotIn("三月", text)

    def test_letter_only_preserves_private_text(self):
        with TemporaryDirectory() as tmp:
            src, dest = Path(tmp) / "story.json", Path(tmp) / "letter.txt"
            self.story["letter"] = ["写给三月的你，", "还记得那条路吗？"]
            src.write_text(json.dumps(self.story), "utf-8")
            cmd = [sys.executable, "-B", str(SCRIPTS / "render.py"), "--input",
                   str(src), "--letter-only", "--out", str(dest)]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(dest.read_text("utf-8"), "写给三月的你，\n\n还记得那条路吗？\n")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_letter_only_rejects_other_formats(self):
        with TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-B", str(SCRIPTS / "render.py"), "--letter-only"]
            for args, name in [(["--demo"], "report.html"),
                               (["--card", str(render.ASSETS / "card.json")], "card.txt"),
                               (["--demo", "--theme", "paper"], "report.txt")]:
                dest = Path(tmp) / name
                result = subprocess.run(cmd + args + ["--out", str(dest)], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(dest.exists())

    def test_letter_only_demo_matches_report(self):
        with TemporaryDirectory() as tmp:
            letters = set()
            for name in ("research", "code", "growth", "music"):
                dest = Path(tmp) / (name + ".txt")
                subprocess.run([sys.executable, "-B", str(SCRIPTS / "render.py"),
                                "--demo", name, "--letter-only", "--out", str(dest)],
                               check=True, capture_output=True)
                text = dest.read_text("utf-8")
                self.assertTrue(text.startswith("虚构示例\n\n"))
                full = Path(tmp) / (name + "-full.txt")
                subprocess.run([sys.executable, "-B", str(SCRIPTS / "render.py"),
                                "--demo", name, "--out", str(full)], check=True, capture_output=True)
                report = full.read_text("utf-8")
                self.assertTrue(report.endswith(text.split("\n\n", 1)[1]))
                letters.add(text)
            self.assertEqual(len(letters), 4)

    def test_text_cli(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "example.txt"
            cmd = [sys.executable, "-B", str(SCRIPTS / "render.py"), "--out", str(out)]
            for args in [["--demo", "--theme", "pop"], ["--card", str(render.ASSETS / "card.json")]]:
                self.assertNotEqual(subprocess.run(cmd + args, capture_output=True).returncode, 0)
                self.assertFalse(out.exists())
            subprocess.run(cmd + ["--demo"], check=True, capture_output=True)
            self.assertEqual(out.read_text("utf-8"), render.text_report(self.story, demo=True))

    def test_private_and_partial(self):
        d = self.story
        d.pop("life_note", None)
        d.update(events=d["events"][:1], questions=[], portrait=[], through=3)
        for theme in render.THEMES:
            page = render.report(d, theme)
            self.assertIn("私人收藏", page)
            self.assertIn('data-theme="' + theme + '"', page)

    def test_duplicate_and_invalid_month(self):
        d = self.story
        d["events"].append(d["events"][0])
        with self.assertRaises(ValueError):
            render.validate(d)
        d["events"].pop()
        d["through"] = 9
        with self.assertRaises(ValueError):
            render.validate(d)

    def test_evidence(self):
        d = self.story
        for refs in [["E01"], ["E01", "E01"], ["E01", "E99999"]]:
            d["portrait"][0]["refs"] = refs
            with self.assertRaises(ValueError):
                render.validate(d)

    def test_stage_and_unexpected_fields(self):
        for fields in [dict(stage="上线"), dict(extra="hidden")]:
            self.setUp()
            self.story["events"][0].update(fields)
            with self.assertRaises(ValueError):
                render.validate(self.story)

    def test_script_and_html_escape(self):
        payload = "</script><img src=x>"
        self.story["lead"] = payload
        self.card["line"] = "<b>text"
        self.assertNotIn(payload, render.report(self.story))
        self.assertIn("&lt;b&gt;text", render.share_card(self.card))

    def test_card_isolation(self):
        for values in [dict(reviewed=False), dict(reviewed=1), dict(refs=["E01"]),
                       dict(line="https://example.invalid"), dict(line="12345678")]:
            with self.assertRaises(ValueError):
                render.share_card(dict(self.card, **values))
        with self.assertRaises(ValueError):
            render.share_card(self.story)
        self.assertNotIn(self.story["events"][0]["title"], render.share_card(self.card))
        self.assertNotIn("<script", render.share_card(self.card))

    def test_new_files_only(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "keep.html"
            path.write_text("unchanged", encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "render.py"),
                                  "--demo", "--out", str(path)], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(path.read_text("utf-8"), "unchanged")

    def test_import_branch_roles_and_time(self):
        def node(text, role="user", parent=None):
            return dict(parent=parent, message=dict(author=dict(role=role),
                        create_time=1735689600, content=dict(parts=[text])))
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.json", Path(tmp) / "b.jsonl"
            graph = dict(root=node("first"), alt=node("inactive", parent="root"),
                         last=node("reply", "assistant", "root"))
            a.write_text(json.dumps([dict(mapping=graph, current_node="last")]), "utf-8")
            records = [dict(type=t, timestamp=stamp, payload=dict(type="user_message", message=msg))
                       for t, stamp, msg in [("event_msg", "2024-12-31T22:00:00Z", "second"),
                                             ("response_item", "2025-01-01T03:00:00Z", "dup"),
                                             ("event_msg", "2025-02-01T12:00:00Z", "late")]]
            b.write_text("\n".join(map(json.dumps, records)), "utf-8")
            inputs = [("chatgpt", a), ("codex", b)]
            rows, counts = collect.shortlist(inputs, 2025, 1, timezone(timedelta(hours=8)))
            # Both fall on January 1 locally. The 22:00 UTC event precedes midnight.
            self.assertEqual([(r["text"], r["date"]) for r in rows],
                             [("second", "2025-01-01"), ("first", "2025-01-01")])
            self.assertLess(rows[0]["utc"], rows[1]["utc"])
            self.assertEqual(counts["范围外"], 1)
            with self.assertRaises(ValueError):
                collect.shortlist(inputs + inputs, 2025, 1, timezone.utc)


if __name__ == "__main__":
    unittest.main()
