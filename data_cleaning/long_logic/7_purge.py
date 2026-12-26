# -*- coding: utf-8 -*-
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ASK_WORDS = ("请提供", "请补充", "需要更多", "无法确定", "请你确认",
             "please provide", "need exact", "could you", "more information",
             "cannot determine", "unable to")


def dirty(a):
    low = a.lower()
    if "question" in low:
        return "JSON_MIX"
    for w in ASK_WORDS:
        if w in low:
            return "ASK_BACK"
    letters = sum(1 for ch in a if ch.isascii() and ch.isalpha())
    if len(a) > 50 and letters / len(a) > 0.45:
        return "TOO_ENGLISH"
    return ""


def clean_msgs(path):
    keep, bad = [], []
    for l in open(path, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        r = json.loads(l)
        a = r["messages"][-1]["content"]
        why = dirty(a)
        if why:
            bad.append((why, r["messages"][-2]["content"][:60], a[:200]))
        else:
            keep.append(l)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(keep) + "\n")
    return keep, bad


def clean_flat(path):
    keep = []
    for l in open(path, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        r = json.loads(l)
        if dirty(str(r.get("answer") or "")):
            continue
        keep.append(l)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(keep) + "\n")
    return keep


msgs_path = os.path.join(config.BASE_DIR, "train.jsonl")
flat_path = os.path.join(config.BASE_DIR, "train_flat.jsonl")

keep, bad = clean_msgs(msgs_path)
print("train.jsonl      清洗掉 %d 条，剩余 %d 条" % (len(bad), len(keep)))
print("原因分布:", dict(collections.Counter(b[0] for b in bad)))
for why, q, a in bad[:8]:
    print("-" * 50)
    print("[%s] Q: %s" % (why, q))
    print("A:", a)

if os.path.exists(flat_path):
    kf = clean_flat(flat_path)
    print("train_flat.jsonl 剩余 %d 条" % len(kf))