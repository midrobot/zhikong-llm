# -*- coding: utf-8 -*-
import json, os, sys, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

OUT_DIR = config.OUT_DIR
REPAIR_DIR = getattr(config, "REPAIR_OUT_DIR", os.path.join(config.BASE_DIR, "out_repair"))

files = sorted(glob.glob(os.path.join(OUT_DIR, "*.jsonl")))
rep = sorted(glob.glob(os.path.join(REPAIR_DIR, "*.jsonl"))) if os.path.isdir(REPAIR_DIR) else []
files = rep + files                      # 补跑结果排前面，去重时优先保留
if not files:
    sys.exit("[错误] out/ 里没有结果文件，先跑 2_run.py")

lines, status_cnt, err_cnt = [], collections.Counter(), collections.Counter()
seen, dup, bad_json = set(), 0, 0

for p in files:
    for raw in open(p, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        try:
            r = json.loads(raw)
        except Exception:
            bad_json += 1
            continue

        # 用「源问题」文本去重（原始数据每条不同，id 字段可能重复不能用）
        key = (str(r.get("src_question") or "").strip()
               or str(r.get("question") or "").strip()
               or raw)
        if key in seen:
            dup += 1
            continue
        seen.add(key)

        lines.append(json.dumps(r, ensure_ascii=False))
        status_cnt[str(r.get("status"))] += 1
        for e in (r.get("errors") or []):
            err_cnt[str(e).split(":")[0]] += 1

all_path = os.path.join(config.BASE_DIR, "all_expanded.jsonl")
with open(all_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

ok_lines = [l for l in lines if json.loads(l).get("status") == "ok"]
ok_path = os.path.join(config.BASE_DIR, "all_expanded_ok.jsonl")
with open(ok_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ok_lines) + "\n")

print("=" * 60)
print("来源文件 : %d 个" % len(files))
print("合并完成 : %d 条" % len(lines))
print("状态统计 :", dict(status_cnt))
print("错误分布 :", dict(err_cnt))
if dup:
    print("重复记录 : %d 条（已剔除）" % dup)
if bad_json:
    print("坏行     : %d 条（无法解析，已跳过）" % bad_json)
print("全部结果 : %s" % all_path)
print("仅 ok 的 : %s  (%d 条)" % (ok_path, len(ok_lines)))
print("=" * 60)