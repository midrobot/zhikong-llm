# -*- coding: utf-8 -*-
"""盲测结果机械报告（不调模型）
用法：
    py eval_report.py                        默认读 eval_pred_7b.jsonl
    py eval_report.py eval_pred_7b_v2.jsonl  指定文件
"""
import json, os, sys, re, difflib, collections

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
fname = sys.argv[1] if len(sys.argv) > 1 else "eval_pred_7b.jsonl"
fpath = fname if os.path.isabs(fname) else os.path.join(BASE, fname)
if not os.path.exists(fpath):
    sys.exit("[错误] 找不到 %s" % fpath)

rows = [json.loads(l) for l in open(fpath, encoding="utf-8") if l.strip()]
n = len(rows)
if n == 0:
    sys.exit("[错误] 文件里没有数据")

print("=" * 64)
print("评测文件:", fpath)
print("样本数  :", n)
print("=" * 64)

# ---------- 1. 长度 ----------
lens = sorted(r["n_char"] for r in rows)

def pct(xs, q):
    return xs[min(int(len(xs) * q), len(xs) - 1)]

print("\n【1. 输出长度】")
print("平均 %d   中位 %d   P95 %d   最大 %d" %
      (sum(lens) / n, pct(lens, .5), pct(lens, .95), lens[-1]))

buckets = collections.Counter()
for L in lens:
    if L < 50:
        buckets["<50"] += 1
    elif L < 150:
        buckets["50-150"] += 1
    elif L < 300:
        buckets["150-300"] += 1
    elif L < 600:
        buckets["300-600"] += 1
    else:
        buckets[">600"] += 1
print("分布:", dict(buckets))

# ---------- 2. 形式问题 ----------
def cnt(pred):
    return sum(1 for r in rows if pred(r["prediction"]))

def rep_ratio(s):
    ss = [x.strip() for x in re.split(r"[。；;！!\n]", s) if len(x.strip()) > 8]
    return 0.0 if not ss else len(set(ss)) / len(ss)

print("\n【2. 形式问题（越少越好）】")
print("空输出                :", cnt(lambda s: len(s.strip()) == 0))
print("元话语(作为AI/以下是)   :", cnt(lambda s: any(k in s for k in ("作为AI", "以下是", "希望以上"))))
print("编号分段(Step1/第一步)  :", cnt(lambda s: re.search(r"(Step\s*\d|第[一二三四五]步|第[一二三四五]阶段)", s) is not None))
print("混入 JSON 片段        :", cnt(lambda s: '"question"' in s or '{"' in s))
print("英文占比 > 40%        :", cnt(lambda s: len(s) > 40 and sum(c.isascii() and c.isalpha() for c in s) / len(s) > .4))
print("疑似复读(去重比<0.85)   :", cnt(lambda s: rep_ratio(s) < 0.85))

# ---------- 3. 关键编号命中 ----------
CODE = re.compile(r"[A-Za-z]{1,3}\d{3,6}|p\d{3,4}|\d+hex", re.I)

def codes(t):
    return set(x.lower() for x in CODE.findall(t or ""))

hit = tot = 0
for r in rows:
    c = codes(r["reference_answer"])
    if not c:
        continue
    tot += 1
    if c & codes(r["prediction"]):
        hit += 1

print("\n【3. 关键编号命中】")
if tot:
    print("参考答含编号 %d 条, 命中 %d 条 (%.1f%%)" % (tot, hit, 100.0 * hit / tot))
else:
    print("参考答案里没有可比较的编号")

# ---------- 4. 与参考答案相似度 ----------
sims = sorted(difflib.SequenceMatcher(None, r["reference_answer"], r["prediction"]).ratio()
              for r in rows)
print("\n【4. 与参考答案的字符级相似度】")
print("平均 %.3f  中位 %.3f  P95 %.3f" %
      (sum(sims) / n, pct(sims, .5), pct(sims, .95)))

# ---------- 5. 按家族 ----------
fam = collections.defaultdict(list)
for r in rows:
    fam[r.get("family") or "未知"].append(r["n_char"])
print("\n【5. 各产品族平均字数】")
for k, v in sorted(fam.items(), key=lambda x: -len(x[1])):
    print("  %-16s %3d 条  平均 %d 字" % (k, len(v), sum(v) / len(v)))

# ---------- 6. 样例 ----------
print("\n【6. 最长的 5 条（看是否啰嗦/编造）】")
for r in sorted(rows, key=lambda x: -x["n_char"])[:5]:
    print("-" * 60)
    print("Q:", r["question"][:70])
    print("(%d字)" % r["n_char"], r["prediction"][:220].replace("\n", " "))

print("\n【7. 命中率最低的 5 条（编号没对上的）】")
worst = []
for r in rows:
    c = codes(r["reference_answer"])
    if c and not (c & codes(r["prediction"])):
        worst.append(r)
for r in worst[:5]:
    print("-" * 60)
    print("Q:", r["question"][:70])
    print("参考:", r["reference_answer"][:120].replace("\n", " "))
    print("模型:", r["prediction"][:160].replace("\n", " "))

print("\n" + "=" * 64)