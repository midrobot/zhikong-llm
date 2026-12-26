# -*- coding: utf-8 -*-
"""原始短 QA 体检 v3 —— 不调 API，纯规则，自动识别字段"""
import json, os, sys, re, glob, collections

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

print("=== audit_qa v3 ===")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

Q_FIELD = ""      # 留空=自动识别；也可手填 "instruction"
A_FIELD = ""      # 留空=自动识别；也可手填 "output"

Q_HINTS = ["instruction", "问题", "提问", "题干", "question", "query", "input",
           "prompt", "ask", "title", "q"]
A_HINTS = ["output", "答案", "回答", "结论", "解析", "answer", "response",
           "solution", "content", "reply", "text", "a"]

PLACEHOLDER = {"无", "不知道", "看情况", "不确定", "没有", "同上", "略", "……", "...",
               "待定", "问题", "答案", "暂无", "看看", "自己查"}
BAD_KEYS = ("报价", "价格", "多少钱", "采购", "招聘", "安装包", "破解",
            "注册码", "授权码", "供应商", "出售", "二手", "兼职")


def find_data():
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        return sys.argv[1]
    cands = []
    for ext in ("*.json", "*.jsonl", "*.txt"):
        for p in glob.glob(os.path.join(BASE_DIR, ext)):
            n = os.path.basename(p).lower()
            if os.path.isfile(p) and not n.startswith(("audit_report", "manifest", "train", "sft_")):
                cands.append(p)
    cands = sorted(set(cands))
    if not cands:
        sys.exit("[错误] 文件夹里没找到数据文件")
    if len(cands) == 1:
        return cands[0]
    for i, p in enumerate(cands, 1):
        print("  [%d] %s (%.0f KB)" % (i, os.path.basename(p), os.path.getsize(p) / 1024))
    return cands[int(input("选第几个: ")) - 1]


def load_rows(path):
    text = open(path, encoding="utf-8-sig").read().strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict):
            for v in obj.values():
                if isinstance(v, list):
                    return v
    except Exception as e:
        print("[提示] 整体 JSON 解析失败，按行解析:", e)
    rows = []
    for line in text.splitlines():
        line = line.strip().rstrip(",")
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
    return rows


def norm(s):
    return re.sub(r"[\s，。、？！,.?!:：;；()（）\[\]【】\"'“”‘’\-—]", "", str(s).lower())


def key_norm(k):
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", str(k).lower())


def shingles(s, k=4):
    s = norm(s)
    return set(s[i:i + k] for i in range(len(s) - k + 1))


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(int(len(xs) * p), len(xs) - 1)] if xs else 0


# ================= 读取 =================
src = find_data()
rows = load_rows(src)
print("文件:", src)
print("条数:", len(rows))
if not rows or not isinstance(rows[0], dict):
    sys.exit("[错误] 数据不是对象数组，请检查文件格式")

first = rows[0]
print("\n首条字段:", list(first.keys()))
print("首条预览:", json.dumps(first, ensure_ascii=False)[:300])

keys = list(first.keys())

def nice(k):
    return key_norm(k)

QF = Q_FIELD if Q_FIELD in keys else None
AF = A_FIELD if A_FIELD in keys else None

if not QF:
    for h in Q_HINTS:
        hit = [k for k in keys if nice(k) == nice(h)]
        if hit:
            QF = hit[0]
            break
if not QF:
    for h in Q_HINTS:
        if len(h) <= 2:
            continue
        hit = [k for k in keys if nice(h) in nice(k)]
        if hit:
            QF = hit[0]
            break

if not AF:
    for h in A_HINTS:
        hit = [k for k in keys if nice(k) == nice(h) and k != QF]
        if hit:
            AF = hit[0]
            break
if not AF:
    for h in A_HINTS:
        if len(h) <= 2:
            continue
        hit = [k for k in keys if nice(h) in nice(k) and k != QF]
        if hit:
            AF = hit[0]
            break

# 兜底：按平均长度取两个字段，短的当问题、长的当答案
if not QF or not AF:
    stat = []
    for k in keys:
        vals = [str(r.get(k) or "") for r in rows[:200]]
        vals = [v for v in vals if v.strip()]
        if len(vals) >= 20:
            stat.append((k, sum(len(v) for v in vals) / len(vals)))
    stat.sort(key=lambda x: x[1])
    if len(stat) >= 2:
        QF = QF or stat[0][0]
        AF = AF or stat[-1][0]

print("\n识别字段: Q=%s  A=%s" % (QF, AF))
if not QF or not AF or QF == AF:
    sys.exit("[错误] 字段识别失败，请在脚本顶部手填 Q_FIELD / A_FIELD（可选值：%s）" % keys)

# ================= 检查 =================
buckets = collections.defaultdict(list)
ql, al = [], []

for i, r in enumerate(rows):
    q = str(r.get(QF) or "").strip()
    a = str(r.get(AF) or "").strip()
    rid = r.get("id") or ("line_%d" % i)
    ql.append(len(q))
    al.append(len(a))

    if not q or not a:
        buckets["empty_field"].append(rid)
        continue
    if a in PLACEHOLDER or q in PLACEHOLDER:
        buckets["placeholder"].append(rid)
    if len(a) < 15:
        buckets["answer_lt15"].append(rid)
    if len(q) < 8:
        buckets["question_lt8"].append(rid)
    if len(a) < len(q):
        buckets["answer_shorter_than_q"].append(rid)
    if "\ufffd" in (q + a) or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", q + a):
        buckets["garbled"].append(rid)
    letters = sum(1 for ch in a if ch.isascii() and ch.isalpha())
    if len(a) > 30 and letters / len(a) > 0.45:
        buckets["english_heavy"].append(rid)
    if re.search(r"1[3-9]\d{9}|[\w.]+@[\w.]+\.\w+", q + a):
        buckets["contact_like"].append(rid)
    for k in BAD_KEYS:
        if k in q or k in a:
            buckets["non_maintenance"].append(rid)
            break

# 精确重复
seen = {}
for i, r in enumerate(rows):
    k = norm(r.get(QF) or "")
    if not k:
        continue
    rid = r.get("id") or ("line_%d" % i)
    if k in seen:
        buckets["exact_dup_question"].append(rid)
    else:
        seen[k] = rid

# 近重复
sh = [shingles(r.get(QF) or "") for r in rows]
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

near = []
for (i, j), c in pair_hits.items():
    if c < 3:
        continue
    A, B = sh[i], sh[j]
    if A and B and len(A & B) / len(A | B) > 0.7:
        near.append((i, j))

if near:
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in near:
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b
    clusters = collections.defaultdict(set)
    for i, j in near:
        clusters[find(i)].update([i, j])
    for v in clusters.values():
        buckets["near_dup_cluster"].append(
            [rows[x].get("id") or ("line_%d" % x) for x in sorted(v)])

# ================= 报告 =================
print("\n长度: 问题 最短 %d / 中位 %d / 最长 %d" % (min(ql), pct(ql, .5), max(ql)))
print("      答案 最短 %d / 中位 %d / 最长 %d" % (min(al), pct(al, .5), max(al)))

MUST = ("empty_field", "placeholder", "garbled", "exact_dup_question", "not_object")
SOFT = ("answer_lt15", "question_lt8", "answer_shorter_than_q",
        "english_heavy", "contact_like", "non_maintenance", "near_dup_cluster")

bad_ids = set()
print("\n=== 硬伤 ===")
for k in MUST:
    v = buckets.get(k, [])
    print("  %-22s %5d  %5.1f%%" % (k, len(v), 100.0 * len(v) / len(rows)))
    bad_ids.update(v)

print("\n=== 软伤 ===")
for k in SOFT:
    v = buckets.get(k, [])
    print("  %-22s %5d  %5.1f%%" % (k, len(v), 100.0 * len(v) / len(rows)))
    for x in v:
        if isinstance(x, list):
            bad_ids.update(x)
        else:
            bad_ids.add(x)

print("\n=== 汇总 ===")
print("瑕疵记录: %d 条 (%.1f%%)" % (len(bad_ids), 100.0 * len(bad_ids) / len(rows)))
print("干净记录: %d 条 (%.1f%%)" % (len(rows) - len(bad_ids),
                              100.0 * (len(rows) - len(bad_ids)) / len(rows)))

out = os.path.join(BASE_DIR, "audit_report.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({k: (v if len(v) <= 500 else v[:500]) for k, v in buckets.items()},
              f, ensure_ascii=False, indent=1)
print("明细:", out)