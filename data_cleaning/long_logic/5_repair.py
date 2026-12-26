# -*- coding: utf-8 -*-
"""把还没修好的记录重新拼成补跑批次 -> batches_repair/"""
import json, os, sys, glob, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

OUT_DIR      = config.OUT_DIR
REPAIR_DIR   = getattr(config, "REPAIR_OUT_DIR", os.path.join(config.BASE_DIR, "out_repair"))
REPAIR_BATCH = getattr(config, "REPAIR_BATCH",   os.path.join(config.BASE_DIR, "batches_repair"))

RANK = {"ok": 2, "need_check": 1, "failed": 0}

best = {}
paths = sorted(glob.glob(os.path.join(OUT_DIR, "*.jsonl")))
if os.path.isdir(REPAIR_DIR):
    paths += sorted(glob.glob(os.path.join(REPAIR_DIR, "*.jsonl")))

for p in paths:
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        q = str(r.get("src_question") or "").strip()
        a = str(r.get("src_answer") or "").strip()
        if not q or not a:
            continue
        key = q + "||" + a[:60]
        rank = RANK.get(str(r.get("status")), 0)
        cur = best.get(key)
        if cur is None or rank > cur["rank"]:
            best[key] = {"rank": rank, "q": q, "a": a, "status": str(r.get("status"))}

bad = [v for v in best.values() if v["rank"] < 2]

print("总记录:", len(best), " 已 ok:", sum(1 for v in best.values() if v["rank"] == 2))
print("需要补跑:", len(bad), "条")
if not bad:
    print("没有需要补跑的，收工。")
    sys.exit(0)

os.makedirs(REPAIR_BATCH, exist_ok=True)
for f in os.listdir(REPAIR_BATCH):
    os.remove(os.path.join(REPAIR_BATCH, f))

n = config.BATCH_SIZE
k = 0
for i in range(0, len(bad), n):
    with open(os.path.join(REPAIR_BATCH, "r%03d.txt" % k), "w", encoding="utf-8") as f:
        for v in bad[i:i + n]:
            rid = "r_" + hashlib.md5(v["q"].encode("utf-8")).hexdigest()[:10]
            f.write(json.dumps({"id": rid, "question": v["q"], "answer": v["a"]},
                               ensure_ascii=False) + "\n")
    k += 1

print("已生成 %d 个补跑批次（每批 %d 条）-> %s" % (k, n, REPAIR_BATCH))
print("下一步:  py 2_run.py batches_repair")