# -*- coding: utf-8 -*-
"""从清洗后的源数据里隔离出盲测评测集（不参与任何训练）"""
import json, os, sys, re, random, collections

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(BASE)

N_EVAL = 200
SEED = 7

FAMILIES = [
    ("S7-1200", ["S7-1200", "1200"]),
    ("S7-1500", ["S7-1500", "1500"]),
    ("S7-300/400", ["S7-300", "S7-400"]),
    ("S7-200", ["S7-200", "200SMART", "200 SMART"]),
    ("SINAMICS/变频", ["G120", "G130", "G150", "S120", "V90", "V20", "MM4", "变频"]),
    ("SINUMERIK/840D", ["840D", "802D", "828D", "SINUMERIK"]),
    ("网络/通信", ["SCALANCE", "PROFINET", "PROFIBUS", "交换机", "通信"]),
]


def locate(name):
    for d in (BASE, PARENT):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def norm(s):
    s = re.sub(r"^\s*西门子设备\s*[:：]\s*", "", str(s))
    return re.sub(r"[\s，。、？！,.?!:：;；()（）\[\]【】\"'“”‘’\-—]", "", s.lower())


def family_of(q):
    for name, kws in FAMILIES:
        for k in kws:
            if k.lower() in q.lower():
                return name
    return "其它"


clean_path = locate("merged_siemens_clean.json") or locate("merged_siemens_final.json")
if not clean_path:
    sys.exit("[错误] 找不到 merged_siemens_clean.json")
rows = json.load(open(clean_path, encoding="utf-8-sig"))
QK, AK = "instruction", "output"
print("清洗后源数据:", len(rows))

# ---- 已用于扩写/训练的源问题 ----
used = set()
for name in ("all_expanded.jsonl", "to_expand.jsonl"):
    p = locate(name)
    if not p:
        continue
    n = 0
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        sq = r.get("src_question") or r.get(QK) or r.get("question") or ""
        if sq:
            used.add(norm(sq))
            n += 1
    print("已用源问题 %-20s %d 条" % (name, n))
print("已用（去重）:", len(used))

unused = [r for r in rows if norm(r.get(QK) or "") not in used]
print("未参与训练的源问答:", len(unused))

lock_path = os.path.join(BASE, "eval_lock.json")
if os.path.exists(lock_path):
    # 已有锁定集，直接复用，保证每次都一样
    lock = json.load(open(lock_path, encoding="utf-8"))
    lock_qs = set(lock["questions_norm"])
    picked_rows = [r for r in rows if norm(r.get(QK) or "") in lock_qs]
    print("复用已有锁定集:", len(picked_rows), "条")
    if len(picked_rows) != len(lock_qs):
        print("[警告] 锁定集里有问题在当前数据中找不到，可能数据被改动过")
else:
    if len(unused) < N_EVAL:
        sys.exit("[错误] 未参与训练的只有 %d 条，不够 %d" % (len(unused), N_EVAL))

    groups = collections.defaultdict(list)
    for r in unused:
        groups[family_of(str(r.get(QK) or ""))].append(r)
    rng = random.Random(SEED)
    for v in groups.values():
        rng.shuffle(v)

    picked_rows, idx = [], 0
    fams = sorted(groups.keys(), key=lambda k: -len(groups[k]))
    picked_fam = []
    while len(picked_rows) < N_EVAL:
        moved = False
        for f in fams:
            if len(picked_rows) >= N_EVAL:
                break
            if idx < len(groups[f]):
                picked_rows.append(groups[f][idx])
                picked_fam.append(f)
                moved = True
        if not moved:
            break
        idx += 1

    lock = {
        "n": len(picked_rows),
        "seed": SEED,
        "source": os.path.basename(clean_path),
        "questions": [str(r.get(QK) or "").strip() for r in picked_rows],
        "questions_norm": [norm(r.get(QK) or "") for r in picked_rows],
        "families": picked_fam,
    }
    json.dump(lock, open(lock_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- 写出 ----
out_path = os.path.join(BASE, "eval_set.jsonl")
with open(out_path, "w", encoding="utf-8") as f:
    for i, r in enumerate(picked_rows, 1):
        f.write(json.dumps({
            "id": "eval_%04d" % i,
            "family": family_of(str(r.get(QK) or "")),
            "question": str(r.get(QK) or "").strip(),
            "reference_answer": str(r.get(AK) or "").strip(),
        }, ensure_ascii=False) + "\n")

q_path = os.path.join(BASE, "eval_questions.txt")
with open(q_path, "w", encoding="utf-8") as f:
    for i, r in enumerate(picked_rows, 1):
        f.write("%d\t%s\n" % (i, str(r.get(QK) or "").strip()))

print("\n" + "=" * 60)
print("盲测评测集 :", len(picked_rows), "条 ->", out_path)
print("问题清单   :", q_path)
print("锁定文件   :", lock_path)
print("产品族分布 :", dict(collections.Counter(family_of(str(r.get(QK) or "")) for r in picked_rows)))
print("未训练池   :", len(unused), "条（只取了", len(picked_rows), "）")

leak = [r for r in picked_rows if norm(r.get(QK) or "") in used]
print("泄漏校验   :", "通过（0 条与训练重叠）" if not leak else "!!! %d 条重叠" % len(leak))
print("=" * 60)