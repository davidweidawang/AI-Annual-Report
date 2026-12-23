"""Build the public demo from four verified fictional reports only."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEMOS = {"research": ("插画纪事", "research-signal.webp"), "code": ("深空频谱", "code.webp"),
         "growth": ("日落纸刊", "growth.webp"), "music": ("撞色唱片", "pop.png")}


TRACKS = {"research": "泳池打烊前", "code": "夜间编译", "growth": "靠窗的座位", "music": "街角采样"}


def build(dest):
    if dest.exists() and (dest.is_symlink() or any(dest.iterdir())):
        raise ValueError("请选择空的输出目录")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / ".nojekyll").touch()
    shutil.copyfile(ROOT / "site/index.html", dest / "index.html")
    (dest / "audio").mkdir()
    player = (ROOT / "site/player.html").read_text("utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        for key, (title, cover) in DEMOS.items():
            path = Path(tmp) / (key + ".html")
            subprocess.run([sys.executable, "-B", str(ROOT / "skills/ai-annual-report/scripts/render.py"),
                            "--demo", key, "--out", str(path)], check=True)
            if path.read_bytes() != (ROOT / "showcase" / path.name).read_bytes():
                raise ValueError(f"{path.name} 与内置演示不一致")
            page = path.read_text("utf-8")
            page = page.replace("<title>AI 年度报告</title>", f"<title>{title} · AI 年度报告</title>")
            page = page.replace('<a class="brand" href="#cover">',
                                '<a class="brand" href="index.html" aria-label="返回全部样报">')
            page = page.replace("</svg>AI 年度报告</a>", "</svg>全部样报</a>", 1)
            page = page.replace('<footer class="wrap">', '<footer class="wrap"><a href="index.html">← 全部样报</a>')
            page = page.replace("</style>", "footer.wrap{flex-wrap:wrap;gap:12px}@media(max-width:560px){footer.wrap span{order:1;width:100%}}</style>", 1)
            track = ROOT / "site/audio" / (key + ".mp3")
            if track.is_symlink() or track.parent.is_symlink():
                raise ValueError("配乐不能是符号链接")
            shutil.copyfile(track, dest / "audio" / track.name)
            page = page.replace("default-src 'none';", "default-src 'none'; media-src 'self';", 1)
            widget = player.replace("~KEY~", key).replace("~TITLE~", TRACKS[key])
            if "</body>" not in page or "media-src 'self'" not in page:
                raise ValueError("演示模板缺少音乐播放器所需的标记")
            page = page.replace("</body>", widget + "</body>", 1)
            (dest / path.name).write_text(page, encoding="utf-8")
            image = ROOT / "showcase" / cover
            if image.is_symlink():
                raise ValueError("封面不能是符号链接")
            shutil.copyfile(image, dest / cover)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
