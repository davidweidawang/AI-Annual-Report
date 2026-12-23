"""Build a TXT or HTML report, or an isolated HTML share card. Python 3.9+."""
import argparse
import base64
import html
import json
from pathlib import Path
import re
import sys
import weave

ASSETS = Path(__file__).resolve().parents[1] / "assets"
THEMES = ("signal", "paper", "pop")
STAGES = ("讨论", "尝试", "交付", "复盘")
TOOLS = ("ChatGPT", "Codex")
DEMOS = {"sound": "demo.json", "research": "research.json", "code": "research.json",
         "growth": "research.json", "music": "demo.json"}
DEFAULT_THEMES = {"growth": "paper", "music": "pop"}


def demo_edition(name, story):
    """Alternate openings for the same fictional year. Never applied to personal inputs."""
    if name == "code":
        return dict(story, title=["那七行数据，", "找到了。"],
                    lead="四月，你靠计算器才发现表格少了七行。十月，你写的测试已经能查出少一行又多一行的情况。",
                    threads=[story["threads"][2], *story["threads"][:2]])
    if name == "growth":
        return dict(story, title=["这一次，", "我举手了。"],
                    lead="一月的组会，读完十二篇论文的你只说了句「还在看」。三月，讲到第二个公式时，你举起手说，等一下，这里我没懂。")
    return story


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def keys(obj, required, optional=()):
    needed = set(required.split())
    check(type(obj) is dict and needed <= obj.keys() <= needed.union(optional),
          "字段缺失或多余。允许的必填字段为 " + required)


def line(s, limit=400):
    check(isinstance(s, str) and s.strip() and len(s) <= limit, f"需要 1–{limit} 字符的非空文本")
    check(not re.search(r'[\x00-\x1f\u202a-\u202e\u2066-\u2069]', s), "请移除控制字符")


def items(seq, lo=1, hi=5000):
    check(type(seq) is list and lo <= len(seq) <= hi, f"列表长度应在 {lo}–{hi} 之间")
    return seq


def number(n, a, b):
    check(type(n) is int and a <= n <= b, f"需要 {a}–{b} 之间的整数")


def validate(d):
    keys(d, "year through scope title lead events questions portrait letter", ("life_note", "activity", "threads"))
    if "life_note" in d:
        line(d["life_note"], 600)
    number(d["year"], 1000, 9999)
    number(d["through"], 1, 12)
    if "activity" in d:
        end = d["through"]
        for m, row in enumerate(items(d["activity"], end, end), 1):
            keys(row, "month ChatGPT Codex")
            number(row["month"], m, m)
            for tool in TOOLS:
                number(row[tool], 0, 10**7)
    for s in items(d["title"], 1, 2):
        line(s, 18)
    line(d["lead"], 140)
    line(d["scope"])
    ids = set()
    for e in items(d["events"]):
        keys(e, "id month title body", ("project", "stage", "prompts", "sources"))
        eid = e["id"]
        line(eid, 6)
        check(re.fullmatch(r'E[0-9]{2,5}', eid) and eid not in ids, "事件编号重复或格式错误")
        ids.add(eid)
        number(e["month"], 1, d["through"])
        if "sources" in e:
            check(all(x in TOOLS for x in items(e["sources"], 1, 2))
                  and len(set(e["sources"])) == len(e["sources"]), "来源名称无效")
        if "prompts" in e:
            keys(e["prompts"], "", TOOLS)
            check(e["prompts"], "请提供至少一条提问，或移除 prompts")
            for prompt in e["prompts"].values():
                line(prompt, 300)
        line(e["title"], 64)
        line(e["body"], 600)
        if "stage" in e or "project" in e:
            line(e.get("project"), 60)
            check(e.get("stage") in STAGES, "每个项目事件需要一个有效阶段")
    if "life_note" in d:
        check(any("project" not in e for e in d["events"]), "项目之外的短文需要日常记录支持")
    for key, fields in (("questions", "title answer try"), ("portrait", "title strength cost try")):
        for insight in items(d[key], 0, 8):
            keys(insight, fields + " refs")
            for field in fields.split():
                line(insight[field], 80 if field == "title" else 500)
            refs = items(insight["refs"], 2, 12)
            check(all(type(r) is str and r in ids for r in refs) and len(set(refs)) == len(refs),
                  "每条观察需引用至少两件不同的已收录事件")
    for t in items(d.get("threads", []), 0, 6):
        keys(t, "title summary refs")
        line(t["title"], 80)
        line(t["summary"], 360)
        refs = items(t["refs"], 1, 6)
        check(all(isinstance(x, str) and x in ids for x in refs) and len(set(refs)) == len(refs),
              "跨平台线索的事件有误")
        check({src for e in d["events"] if e["id"] in refs for src in e.get("sources", [])} == set(TOOLS),
              "线索需包含两个来源")
    for s in items(d["letter"], 1, 10):
        line(s, 600)


def share_card(d):
    keys(d, "year headline line reviewed")
    number(d["year"], 1000, 9999)
    check(d["reviewed"] is True, "请逐字审阅独立卡片后再设置 reviewed")
    for k, limit in (("headline", 24), ("line", 80)):
        line(d[k], limit)
        check(not re.search(r'[/\\@#]|[0-9]{5}|[a-z0-9]\.[a-z]{2,}|https?:|www\.|E\d{2,}', d[k], re.I),
              "卡片含疑似地址、标识或长数字，请改写")
    return (ASSETS / "card.html").read_text(encoding="utf-8").format(
        year=d["year"], headline=html.escape(d["headline"]), line=html.escape(d["line"]))


def read_album(path, story):
    album = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    keys(album, "reviewed frames")
    check(album["reviewed"] is True, "请先审阅每张图的内容与授权")
    events = {e["id"] for e in story["events"]}
    result = []
    for f in items(album["frames"], 1, 6):
        keys(f, "file event caption alt place")
        for name, limit in (("file", 64), ("caption", 24), ("alt", 180), ("event", 6)):
            line(f[name], limit)
        check(f["event"] in events, "插图未对应到已收录事件")
        check(f["place"] in ("cover", "life", "projects", "questions", "portrait", "letter"),
              "插图位置无效")
        check(re.fullmatch(r"[a-zA-Z0-9_-]+\.webp", f["file"]), "只接受同目录 WebP 文件名")
        image = path.parent / f["file"]
        check(not image.is_symlink() and image.is_file() and image.stat().st_size <= 2_000_000,
              "请提供不超过 2 MB 的普通 WebP 文件")
        raw = image.read_bytes()
        size = int.from_bytes(raw[16:20], "little")
        check(len(raw) >= 30 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
              and int.from_bytes(raw[4:8], "little") + 8 == len(raw)
              and raw[12:16] in (b"VP8 ", b"VP8L") and 20 + size + size % 2 == len(raw),
              "请使用不含元数据的单帧 WebP")
        result.append(dict(event=f["event"], caption=f["caption"], alt=f["alt"], place=f["place"],
                           src="data:image/webp;base64," + base64.b64encode(raw).decode("ascii")))
    return result


def report(d, theme="signal", demo=False, album=None):
    validate(d)
    check(theme in THEMES, "主题不存在")
    if album is not None:
        d = dict(d, frames=read_album(album, d))
    data = json.dumps(d, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return ((ASSETS / "report.html").read_text(encoding="utf-8")
            .replace("~THEME~", theme).replace("~LABEL~", "虚构示例" if demo else "私人收藏")
            .replace("~DATA~", data))


def text_report(d, demo=False):
    """Produce a linear reading edition with human-readable references."""
    validate(d)
    months = "一 二 三 四 五 六 七 八 九 十 十一 十二".split()
    def month(e):
        return months[e["month"] - 1] + "月"

    events = sorted(d["events"], key=lambda e: e["month"])
    by_id = {e["id"]: e for e in events}
    projects, life = {}, []
    for e in events:
        if "project" in e:
            projects.setdefault(e["project"], []).append(e)
        else:
            life.append(e)

    edition = "虚构示例" if demo else "私人收藏"
    end = d["through"]
    period = {1: "一月", 12: "全年"}.get(end, "一月至" + months[end-1] + "月")
    parts = ["".join(d["title"]), f'{d["year"]} 年 · {period}回顾 · {edition}',
             "", d["lead"], "", d["scope"]]
    if "activity" in d:
        counts = [sum(row[t] for row in d["activity"]) for t in TOOLS]
        parts.extend(["", f"共 {sum(counts)} 次会话　ChatGPT {counts[0]} 次 · Codex {counts[1]} 次"])

    def section(title):
        parts.extend(["", "", title])

    if d.get("threads"):
        section("序　从 ChatGPT 到 Codex")
        for t in d["threads"]:
            parts.extend(["", t["title"], t["summary"]])
            for ref in t["refs"]:
                event = by_id[ref]
                parts.append(month(event) + " · " + " + ".join(event["sources"]) + "　" + event["title"])
    section("一　逐月回放")
    for m in range(1, d["through"] + 1):
        rows = [e for e in events if e["month"] == m]
        if "activity" in d:
            a = d["activity"][m-1]
            parts.extend(["", "", months[m-1] + "月　" + " · ".join(f"{t} {a[t]} 次" for t in TOOLS)])
        if not rows:
            parts.extend(["", "本月没有收录事件。" if "activity" in d else months[m-1] + "月　暂无记录。"])
        for i, e in enumerate(rows):
            prefix = "" if "activity" in d else (month(e) if not i else "同月") + "　"
            origin = "　〔" + " + ".join(e["sources"]) + "〕" if "sources" in e else ""
            parts.extend(["", prefix + e["title"] + origin, e["body"]])
            for tool, prompt in e.get("prompts", {}).items():
                parts.append(f"　问 {tool}　「{prompt}」")

    section("二　项目之外")
    if "life_note" in d:
        parts.extend(["", d["life_note"]])
    elif life:
        parts.extend([""] + [month(e) + "　" + e["title"] for e in life])
    else:
        parts.extend(["", "这份选集中没有单独收录的日常片段。"])

    section("三　项目全景")
    total = len(events) - len(life)
    deliveries = sum(e.get("stage") == "交付" for e in events)
    parts.extend(["", f"共收录 {len(events)} 件事，其中 {total} 条项目记录，{len(life)} 条日常记录。",
                  f"{len(projects)} 个项目，共 {deliveries} 次交付。每件事只归入一个主项目，交付按事件计。"])
    for name, rows in projects.items():
        active = len({e["month"] for e in rows})
        count = sum(e["stage"] == "交付" for e in rows)
        parts.extend(["", f"{name}　{active} 个月有记录，{count} 次交付"])
        parts.extend(f'{month(e)} · {e["stage"]}　{e["title"]}' for e in rows)

    for key, heading in (("questions", "四　反复出现的问题"), ("portrait", "五　记录里看见的你")):
        section(heading)
        if not d[key]:
            parts.extend(["", "现有记录不足以支持判断。"])
        for item in d[key]:
            parts.extend(["", item["title"], ""])
            if key == "questions":
                parts.append(item["answer"])
            else:
                parts.extend([item["strength"], "", item["cost"]])
            refs = sorted((by_id[r] for r in item["refs"]), key=lambda e: e["month"])
            parts.extend(["", item["try"], "",
                          "回看　" + "、".join(month(e) + "《" + e["title"] + "》" for e in refs)])

    section("六　写给年末的你" if d["through"] == 12 else "六　写给此刻的你")
    for paragraph in d["letter"]:
        parts.extend(["", paragraph])
    return "\n".join(parts) + "\n"


def unique(pairs):
    d = {}
    for k, v in pairs:
        check(k not in d, "JSON 字段重复")
        d[k] = v
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="curated private JSON")
    src.add_argument("--demo", nargs="?", const="sound", choices=DEMOS, help="bundled fictional story")
    src.add_argument("--card", type=Path, help="separate, reviewed share copy only")
    p.add_argument("--records", type=Path, help="selected private JSONL from collect.py")
    p.add_argument("--links", type=Path, help="reviewed event-to-record mapping")
    p.add_argument("--theme", choices=THEMES)
    p.add_argument("--album", type=Path, help="reviewed local illustration manifest for --input HTML")
    p.add_argument("--out", type=Path, required=True, help="new .html or .txt file")
    args = p.parse_args()
    ext = args.out.suffix.lower()
    check(ext in (".html", ".txt"), "输出文件请使用 .html 或 .txt")
    check(ext != ".txt" or not (args.card or args.theme), "纯文字版不使用主题或分享卡参数")
    check(not (args.card and args.theme), "分享卡使用独立版式")
    check(not args.album or (args.input and ext == ".html"), "相册只用于 --input 的完整网页")
    source = args.input or args.card or ASSETS / DEMOS[args.demo]
    d = json.loads(source.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    check(bool(args.records) == bool(args.links) and (not args.records or args.input),
          "对照表只与 --input、--records 和 --links 一起使用")
    if args.demo in ("research", "code", "growth") or args.records:
        validate(d)
        if args.demo:
            rows, links = weave.sample(ASSETS)
        else:
            rows = weave.read(args.records)
            links = json.loads(args.links.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        d = weave.join(d, rows, links)
    if args.demo:
        d = demo_edition(args.demo, d)
    if ext == ".txt":
        page = text_report(d, bool(args.demo))
    else:
        album = ASSETS / "frames/album.json" if args.demo == "research" else args.album
        page = share_card(d) if args.card else report(d, args.theme or DEFAULT_THEMES.get(args.demo, "signal"), bool(args.demo), album)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as f:
        f.write(page)
    if ext == ".txt":
        print("已生成 UTF-8 纯文字年报。")
    else:
        print("已生成离线 HTML。" if not args.card else "已生成独立分享卡。发布前请复查可识别信息。")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError) as err:
        sys.exit("生成失败 · " + (type(err).__name__ if not isinstance(err, ValueError) else str(err)))
