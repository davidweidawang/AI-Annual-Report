"""Optional, local-only shortlist from selected text exports. Output is sensitive."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import hashlib
import zipfile
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def chatgpt(path):
    # Read selected text JSON members in memory. Never extract an archive to disk.
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            parts = sorted(n for n in archive.namelist()
                           if re.fullmatch(r"conversations(?:[-_]\d+)?\.json", n.split("/")[-1]))
            if not parts:
                raise ValueError("找不到支持的对话文件")
            index = 0
            for name in parts:
                with archive.open(name) as stream:
                    data = json.load(stream)
                yield from branch(data, index)
                index += len(data)
    else:
        yield from branch(json.loads(path.read_text(encoding="utf-8-sig")), 0)


def branch(conversations, offset):
    if not isinstance(conversations, list):
        raise ValueError("需要对话数组")
    for index, thread in enumerate(conversations, offset + 1):
        mapping = thread.get("mapping", {})
        cursor = thread.get("current_node")
        if not cursor or cursor not in mapping:
            yield None
            continue
        chain, seen = [], set()
        while cursor:
            if cursor in seen or cursor not in mapping:
                raise ValueError("对话分支损坏")
            seen.add(cursor)
            node = mapping[cursor]
            msg = node.get("message") or {}
            if msg.get("author", {}).get("role") == "user":
                content = msg.get("content", {})
                if not (msg.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
                    parts = [s for s in content.get("parts", []) if isinstance(s, str)]
                    chain.append((index, msg.get("create_time"), "\n".join(parts)))
            cursor = node.get("parent")
        yield from reversed(chain)


def codex(path):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            payload = obj.get("payload") or {}
            # Only the explicit user-message stream, never the parallel response stream.
            if obj.get("type") == "event_msg" and payload.get("type") == "user_message":
                yield 1, obj.get("timestamp"), payload.get("message")


def selected(chat_files, codex_files, folders):
    inputs = [("chatgpt", path) for path in chat_files] + [("codex", path) for path in codex_files]
    for folder in folders:
        if not folder.is_dir() or folder.is_symlink():
            raise ValueError("请指定会话目录")
        for path in sorted(folder.rglob("rollout-*.jsonl")):
            if path.is_file() and not path.is_symlink() and folder.resolve() in path.resolve().parents:
                inputs.append(("codex", path))
    return inputs


def shortlist(inputs, year, through, zone):
    out, counts, known = [], Counter(), set()
    for index, (kind, path) in enumerate(inputs, 1):
        resolved = path.resolve()
        if resolved in known:
            raise ValueError("请勿重复提供同一文件")
        known.add(resolved)
        for n, row in enumerate((chatgpt if kind == "chatgpt" else codex)(path), 1):
            if row is None:
                counts["无可用分支"] += 1
                continue
            thread, stamp, text = row
            if not isinstance(text, str) or not text.strip():
                counts["无文本"] += 1
                continue
            try:
                if type(stamp) in (int, float):
                    when = datetime.fromtimestamp(stamp, timezone.utc)
                else:
                    when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if when.tzinfo is None:
                    raise ValueError
                local = when.astimezone(zone)
            except (AttributeError, TypeError, ValueError, OverflowError, OSError):
                counts["时间未知"] += 1
                continue
            if local.year != year or local.month > through:
                counts["范围外"] += 1
                continue
            utc = when.astimezone(timezone.utc).isoformat()
            # Collapse duplicate copies within a source, preserving the two sources separately.
            identity = json.dumps([kind, utc, text.strip()], ensure_ascii=False).encode("utf-8")
            ref = ("G" if kind == "chatgpt" else "C") + hashlib.sha256(identity).hexdigest()[:16]
            if ref in known:
                counts["疑似重复"] += 1
                continue
            known.add(ref)
            counts[kind] += 1
            out.append(dict(source=kind, slot=index, thread=thread, row=n,
                            date=local.date().isoformat(), text=text.strip(), ref=ref, utc=utc))
    return sorted(out, key=lambda x: x["utc"]), counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for kind in ("chatgpt", "codex"):
        p.add_argument("--" + kind, type=Path, action="append", default=[])
    p.add_argument("--codex-dir", type=Path, action="append", default=[],
                   help="specifically selected directory of rollout-*.jsonl files")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--through", type=int, choices=range(1, 13), default=12)
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. UTC")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.suffix != ".jsonl" or not (args.chatgpt or args.codex or args.codex_dir):
        p.error("需要输入文件及新的 .jsonl 输出路径")
    inputs = selected(args.chatgpt, args.codex, args.codex_dir)
    rows, counts = shortlist(inputs, args.year, args.through, ZoneInfo(args.tz))
    print("候选消息计数（非成果）", dict(counts))
    for source in ("chatgpt", "codex"):
        months = sorted({int(row["date"][5:7]) for row in rows if row["source"] == source})
        print(source, "有记录的月份", months or "未读到，不能声称已合并此来源")
    if not rows:
        sys.exit("未发现可用消息，请核对格式、年份与时区。")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("含私人原文，请勿发布。仍需人工核对粘贴内容、重复记录与交付证据。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, AttributeError, TypeError, KeyError, ZoneInfoNotFoundError, zipfile.BadZipFile) as e:
        sys.exit("读取失败，请检查导出结构、时区和新文件路径。错误类型 " + type(e).__name__)
