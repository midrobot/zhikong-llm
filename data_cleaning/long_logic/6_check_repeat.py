# -*- coding: utf-8 -*-
"""训练前重复度体检"""
import json, os, sys, re, glob, random, collections, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

train_path = os.path.join(config.BASE_DIR, "train.jsonl")
if not os.path.exists(train_path):
    sys.exit("[错误] 没有 train.jsonl，先跑 4_to_train.py")

train = [json.loads(l) for l in open(train_path, encoding="utf-8") if l.strip()]
print("训练样本:", len(train))

questions = [t["messages"][-2]["content"] for t in train]
answers   = [t["messages"][-1]["content"] for t in train]

# ---------- 1) 完全相同的答案 ----------
c = collections.Counter(a.strip() for a in answers)
print("完全相同的答案: %d 条 (涉及 %d 组)" %
      (sum(v for v in c.values() if v > 1), sum(1 for v in c.values() if v > 1)))

# ---------- 2) 高频句子 ----------
sent = collections.Counter()
for a in answers:
    for s in re.split(r"[。！？!?\n]", a):
        s = s.strip()
        if len(s) >= 12:
            sent[s] += 1

print("\n高频句子 Top 15:")
for s, n in sent.most_common(15):
    print("  %5d  %4.1f%%  %s" % (n, 100.0 * n / len(answers), s[:60]))

# ---------- 3) 答案两两相似度 ----------
def sh(s, k=4):
    s = re.sub(r"\s+", "", s)
    return set(s[i:i + k] for i in range(len(s) - k + 1))

sets = [sh(a) for a in answers]
rng = random.Random(0)
sims = []
for _ in range(3000):
    i, j = rng.randrange(len(sets)), rng.randrange(len(sets))
    if i == j:
        continue
    A, B = sets[i], sets[j]
    if A and B:
        sims.append(len(A & B) / len(A | B))
sims.sort()
if sims:
    print("\n答案两两 4-gram Jaccard: 平均 %.3f  中位 %.3f  P95 %.3f  最高 %.3f" %
          (sum(sims) / len(sims), sims[len(sims) // 2],
           sims[int(len(sims) * 0.95)], sims[-1]))

# ---------- 4) 新问题 vs 原问题 相似度 ----------
src_map = {}
paths = sorted(glob.glob(os.path.join(config.OUT_DIR, "*.jsonl")))
rdir = getattr(config, "REPAIR_OUT_DIR", os.path.join(config.BASE_DIR, "out_repair"))
if os.path.isdir(rdir):
    paths += sorted(glob.glob(os.path.join(rdir, "*.jsonl")))

for p in paths:
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        q = str(r.get("question") or "").strip()
        sq = str(r.get("src_question") or "").strip()
        if q and sq and q not in src_map:
            src_map[q] = sq

qs = []
for q in questions:
    sq = src_map.get(q.strip())
    if sq:
        qs.append(difflib.SequenceMatcher(None, q, sq).ratio())
if qs:
    qs.sort()
    hi = sum(1 for x in qs if x > 0.85)
    print("\n新问题 vs 原问题 相似度: 匹配 %d 条, 平均 %.3f  P95 %.3f  >0.85 的 %d 条 (%.1f%%)" %
          (len(qs), sum(qs) / len(qs), qs[int(len(qs) * 0.95)], hi, 100.0 * hi / len(qs)))

print("\n" + "=" * 60)
print("判读标准：完全相同答案=0 / 高频句单条<20%% / 答案Jaccard平均<0.25 / "
      "新老问题相似度平均<0.6、>0.85 的 <5%")
print("=" * 60)