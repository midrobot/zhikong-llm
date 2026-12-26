# -*- coding: utf-8 -*-
"""把 out/ 与 out_repair/ 的结果转成可直接训练的新问法 QA 样本。"""
import json, os, sys, glob, re, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SYSTEM_PROMPT = ("你是西门子 PLC 维修专家。面对现场故障问题，请按现象与范围、假设与排查、"
                 "定位与机理、处置与复测的顺序给出完整回答。")
INCLUDE_SYSTEM = True
MIN_ANS        = 280
MAX_ANS        = 2000
SHUFFLE        = True
SEED           = 42

# 属于"轻微问题"的错误，内容可用，放行
MINOR = ("ANSWER_SHORT", "ANSWER_LONG", "NUMBERED")


def norm(s):
    return re.sub(r"[\s，。、？！,.?!:：;；()（）\[\]【】\"'“”‘’\-—]", "", s.lower())


def accept(r):
    st = str(r.get("status"))
    if st == "ok":
        return True
    if st == "need_check":
        errs = [str(e).split(":")[0] for e in (r.get("errors") or [])]
        return bool(errs) and all(e in MINOR for e in errs)
    return False


OUT_DIR = config.OUT_DIR
REPAIR_DIR = getattr(config, "REPAIR_OUT_DIR", os.path.join(config.BASE_DIR, "out_repair"))

files = sorted(glob.glob(os.path.join(OUT_DIR, "*.jsonl")))
rep = sorted(glob.glob(os.path.join(REPAIR_DIR, "*.jsonl"))) if os.path.isdir(REPAIR_DIR) else []
files = rep + files                      # 补跑结果排前面，去重时优先保留
if not files:
    sys.exit("[错误] 没有结果文件，先跑 2_run.py")

keep, drop, seen = [], collections.Counter(), set()

for p in files:
    for raw in open(p, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        try:
            r = json.loads(raw)
        except Exception:
            drop["json_error"] += 1
            continue

        if not accept(r):
            drop["status_" + str(r.get("status"))] += 1
            continue

        q = str(r.get("question") or "").strip()
        a = str(r.get("answer") or "").strip()
        if not q or not a:
            drop["empty_field"] += 1
            continue
        if len(a) < MIN_ANS:
            drop["answer_short"] += 1
            continue
        if len(a) > MAX_ANS:
            drop["answer_long"] += 1
            continue

        # 按【源问题】去重：同一源问答只保留一条（补跑版优先）
        k = norm(str(r.get("src_question") or q))
        if k in seen:
            drop["dup_source"] += 1
            continue
        seen.add(k)
        keep.append((q, a))

if not keep:
    sys.exit("[错误] 没有可用样本")

if SHUFFLE:
    random.Random(SEED).shuffle(keep)

msgs_path = os.path.join(config.BASE_DIR, "train.jsonl")
with open(msgs_path, "w", encoding="utf-8") as f:
    for q, a in keep:
        msgs = []
        if INCLUDE_SYSTEM:
            msgs.append({"role": "system", "content": SYSTEM_PROMPT})
        msgs.append({"role": "user", "content": q})
        msgs.append({"role": "assistant", "content": a})
        f.write(json.dumps({"messages": msgs}, ensure_ascii=False) + "\n")

flat_path = os.path.join(config.BASE_DIR, "train_flat.jsonl")
with open(flat_path, "w", encoding="utf-8") as f:
    for q, a in keep:
        f.write(json.dumps({"question": q, "answer": a}, ensure_ascii=False) + "\n")

print("=" * 60)
print("可用样本 : %d 条" % len(keep))
print("丢弃统计 :", dict(drop))
print("对话格式 : %s" % msgs_path)
print("扁平格式 : %s" % flat_path)
print("=" * 60)

q, a = keep[0]
print("\n--- 第 1 条预览 ---")
print("Q:", q[:100])
print("A:", a[:200].replace("\n", " "), "...")