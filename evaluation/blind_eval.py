# -*- coding: utf-8 -*-
"""用本地 Ollama 模型跑盲测集。
用法：
    py eval_ollama.py          跑全部（200 条）
    py eval_ollama.py 20       只跑前 20 条试速度
"""
import json, os, sys, time, requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

OLLAMA  = " "
MODEL   = " "
SYS     = "你是西门子 PLC 诊断专家。先给结论，再给必要的排查步骤，控制在 200 字以内。"
OUT     = "eval_pred_7b.jsonl"
MAX_NEW = 600

BASE = os.path.dirname(os.path.abspath(__file__))
eval_path = os.path.join(BASE, "eval_set.jsonl")
if not os.path.exists(eval_path):
    sys.exit("[错误] 找不到 eval_set.jsonl")

items = [json.loads(l) for l in open(eval_path, encoding="utf-8") if l.strip()]
if len(sys.argv) > 1:
    try:
        items = items[:int(sys.argv[1])]
    except ValueError:
        pass

out_path = os.path.join(BASE, OUT)

done = set()
if os.path.exists(out_path):
    for l in open(out_path, encoding="utf-8"):
        l = l.strip()
        if l:
            try:
                done.add(json.loads(l)["id"])
            except Exception:
                pass

print("模型:", MODEL)
print("待测:", len(items), " 已完成:", len(done))
print("输出:", out_path)

t0 = time.time()
ok = fail = 0

with open(out_path, "a", encoding="utf-8") as f:
    for i, it in enumerate(items, 1):
        if it["id"] in done:
            continue
        try:
            r = requests.post(OLLAMA + "/api/chat", json={
                "model": MODEL,
                "messages": [{"role": "system", "content": SYS},
                             {"role": "user", "content": it["question"]}],
                "stream": False,
                "options": {"temperature": 0, "num_predict": MAX_NEW},
            }, timeout=900)

            if r.status_code != 200:
                print("[%d/%d] HTTP %s %s" % (i, len(items), r.status_code, r.text[:200]),
                      flush=True)
                fail += 1
                continue

            ans = (r.json().get("message") or {}).get("content", "").strip()

        except Exception as e:
            print("[%d/%d] 失败: %s" % (i, len(items), e), flush=True)
            fail += 1
            continue

        f.write(json.dumps({
            "id": it["id"],
            "family": it.get("family"),
            "question": it["question"],
            "reference_answer": it["reference_answer"],
            "prediction": ans,
            "n_char": len(ans),
        }, ensure_ascii=False) + "\n")
        f.flush()
        ok += 1
        print("[%d/%d] %d 字  %.1fs" % (i, len(items), len(ans), time.time() - t0),
              flush=True)

print("完成: 成功 %d, 失败 %d, 用时 %.1f 分钟" % (ok, fail, (time.time() - t0) / 60))
print("结果 ->", out_path)