# -*- coding: utf-8 -*-
import json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))


def norm(s):
    s = re.sub(r"^\s*西门子设备\s*[:：]\s*", "", str(s))
    return re.sub(r"[\s，。、？！,.?!:：;；()（）\[\]【】\"'“”‘’\-—]", "", s.lower())


lock_path = os.path.join(BASE, "eval_lock.json")
if not os.path.exists(lock_path):
    sys.exit("[错误] 没有 eval_lock.json，请先运行eval.py")

lock = json.load(open(lock_path, encoding="utf-8"))
lock_qs = set(lock.get("questions_norm") or [])
print("锁定评测题:", len(lock_qs), "条")

src = os.path.join(BASE, "merged_siemens_clean.json")
if not os.path.exists(src):
    sys.exit("[错误] 找不到 merged_siemens_clean.json")

rows = json.load(open(src, encoding="utf-8-sig"))
print("清洗后源数据:", len(rows), "条")
if not rows or not isinstance(rows[0], dict):
    sys.exit("[错误] 数据不是对象数组")

print("首条字段:", list(rows[0].keys()))

# 自动挑问题字段
QF = None
for k in ("instruction", "question", "问题", "input", "prompt", "q"):
    if k in rows[0]:
        QF = k
        break
if not QF:
    sys.exit("[错误] 认不出问题字段，请把首条字段贴给我")

print("使用字段:", QF)

keep, hit = [], 0
for r in rows:
    if norm(r.get(QF) or "") in lock_qs:
        hit += 1
    else:
        keep.append(r)

out = os.path.join(BASE, "merged_siemens_trainpool.json")
json.dump(keep, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("剔除评测集:", hit, "条")
print("训练池:", len(keep), "条 ->", out)

# 校验
still = [r for r in keep if norm(r.get(QF) or "") in lock_qs]
print("校验:", "通过（池内 0 条评测题）" if not still else "!!! 仍有 %d 条" % len(still))