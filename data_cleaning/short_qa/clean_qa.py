# -*- coding: utf-8 -*-
"""源数据清洗：剥前缀 + 精确去重 + 近重复去重"""
import json, os, sys, re, collections, hashlib

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "merged_siemens_final.json")
OUT = os.path.join(BASE, "merged_siemens_clean.json")
QK, AK = "instruction", "output"

STRIP_PREFIX = True      # 去掉"西门子设备："前缀
NEAR_THRESHOLD = 0.80    # 近重复阈值（已剥前缀后）

PREFIX = re.compile(r"^\s*西门子设备\s*[:：]\s*")


def norm(s):
    s = PREFIX.sub("", str(s))
    return re.sub(r"[\s，。、？！,.?!:：;；()（）\[\]【】\"'“”‘’\-—]", "", s.lower())


def shingles(s, k=4):
    s = norm(s)
    return set(s[i:i + k] for i in range(len(s) - k + 1))


rows = json.load(open(SRC, encoding="utf-8-sig"))
print("原始:", len(rows))

# ---------- 1) 精确去重（同题保留答案最长的）----------
best = {}
for i, r in enumerate(rows):
    k = norm(r.get(QK) or "")
    if not k:
        continue
    a = str(r.get(AK) or "")
    if k not in best or len(a) > len(str(best[k].get(AK) or "")):
        best[k] = r

kept = list(best.values())
print("精确去重后:", len(kept), " (剔除 %d)" % (len(rows) - len(kept)))

# ---------- 2) 近重复去重 ----------
sh = [shingles(r.get(QK) or "") for r in kept]
inv = collections.defaultdict(list)
for i, s in enumerate(sh):
    for g in s:
        inv[g].append(i)

pair_hits = collections.Counter()
for g, ids in inv.items():
    if len(ids) < 2 or len(ids) > 40:
        continue
    for x in range(len(ids)):
        for y in range(x + 1, len(ids)):
            pair_hits[(ids[x], ids[y])] += 1

parent = {}

def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

pairs = 0
for (i, j), c in pair_hits.items():
    if c < 3:
        continue
    A, B = sh[i], sh[j]
    if A and B and len(A & B) / len(A | B) >= NEAR_THRESHOLD:
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b
        pairs += 1

groups = collections.defaultdict(list)
for i in range(len(kept)):
    groups[find(i)].append(i)

final = []
dropped = 0
for g, ids in groups.items():
    if len(ids) == 1:
        final.append(kept[ids[0]])
    else:
        # 同簇保留答案最长的那条
        pick = max(ids, key=lambda x: len(str(kept[x].get(AK) or "")))
        final.append(kept[pick])
        dropped += len(ids) - 1

print("近重复合并后:", len(final), " (剔除 %d, 命中 %d 对)" % (dropped, pairs))

# ---------- 3) 剥前缀 ----------
if STRIP_PREFIX:
    for r in final:
        q = str(r.get(QK) or "")
        r[QK] = PREFIX.sub("", q).strip()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(final, f, ensure_ascii=False, indent=1)

print("\n输出:", OUT)
print("最终条数:", len(final))
print("示例:")
for r in final[:3]:
    print("  Q:", str(r.get(QK))[:60])
    print("  A:", str(r.get(AK))[:80])