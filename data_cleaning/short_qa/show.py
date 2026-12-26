# -*- coding: utf-8 -*-
import json, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "merged_siemens_final.json")
REPORT = os.path.join(BASE, "audit_report.json")
QK, AK = "instruction", "output"

rows = json.load(open(DATA, encoding="utf-8-sig"))
rep = json.load(open(REPORT, encoding="utf-8"))

idx = {}
for i, r in enumerate(rows):
    idx[r.get("id") or ("line_%d" % i)] = r

SHOW = ["answer_lt15", "answer_shorter_than_q", "non_maintenance",
        "english_heavy", "near_dup_cluster", "exact_dup_question"]
N = 5
rng = random.Random(0)

for k in SHOW:
    ids = rep.get(k) or []
    flat = []
    for x in ids:
        if isinstance(x, list):
            flat.extend(x)
        else:
            flat.append(x)
    flat = [x for x in flat if x in idx]
    print("\n" + "=" * 70)
    print("[%s] 共 %d 条，抽样：" % (k, len(flat)))
    for rid in rng.sample(flat, min(N, len(flat))):
        r = idx[rid]
        print("-" * 60)
        print("Q:", str(r.get(QK))[:120])
        print("A:", str(r.get(AK))[:200])