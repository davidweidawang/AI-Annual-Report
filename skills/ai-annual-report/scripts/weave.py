"""Verify the Skill's reviewed message-to-event map. Keep private records outside the output."""
import json
import re
from datetime import date, timezone
from pathlib import Path

LABELS = {"chatgpt": "ChatGPT", "codex": "Codex"}


def require(value, message):
    if not value:
        raise ValueError(message)


def join(story, records, links):
    """Coalesce cited records under one event; never copy raw text or archive identifiers."""
    require(isinstance(links, dict) and set(links) == {"events", "threads"}, "需要事件对照表和主题线索")
    lookup = {}
    for r in records:
        token = r["ref"]
        require(isinstance(token, str) and re.fullmatch(r"[GC][0-9a-f]{16}", token)
                and token not in lookup, "记录编号重复或格式错误")
        require(r["source"] in LABELS and token[0] == ("G" if r["source"] == "chatgpt" else "C"),
                "来源和编号不符")
        lookup[token] = r
    events = {e["id"]: e for e in story["events"]}
    mapping = links["events"]
    require(isinstance(mapping, dict) and set(mapping) == set(events), "每件事都要核对来源")
    output, assigned, origins = [], set(), {}
    for eid, e in events.items():
        refs = mapping[eid]
        require(isinstance(refs, list) and refs, "缺少来源记录")
        names = set()
        for ref in refs:
            require(isinstance(ref, str) and ref in lookup and ref not in assigned,
                    "记录不存在或已计入另一件事")
            r = lookup[ref]
            day = date.fromisoformat(r["date"])
            require(day.year == story["year"] and day.month <= story["through"], "记录超出年报范围")
            assigned.add(ref)
            names.add(LABELS[r["source"]])
        for name, quote in e.get("prompts", {}).items():
            require(any(LABELS[lookup[k]["source"]] == name and quote in lookup[k]["text"] for k in refs),
                    "引文与对应工具的记录不符")
        origins[eid] = list(sorted(names))
        output.append(dict(e, sources=origins[eid]))
    threads = links["threads"]
    require(isinstance(threads, list) and len(threads) <= 6, "最多六条跨平台线索")
    for thread in threads:
        require(isinstance(thread, dict) and set(thread) == {"title","summary","refs"}, "线索字段有误")
        refs = thread["refs"]
        require(isinstance(refs, list) and 1 <= len(refs) <= 6
                and all(isinstance(e, str) and e in origins for e in refs)
                and len(set(refs)) == len(refs), "请引用一至六件不同的事")
        require(set().union(*(origins[r] for r in refs)) == set(LABELS.values()), "跨平台线索缺少一方记录")
    return dict(story, events=output, threads=threads)


def sample(assets):
    import collect
    folder = assets / "example"
    rows, _ = collect.shortlist([("chatgpt", folder / "conversations.json"),
                                 ("codex", folder / "rollout-demo.jsonl")], 2025, 12, timezone.utc)
    return rows, json.loads((folder / "links.json").read_text(encoding="utf-8"))


def read(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)
