# -*- coding: utf-8 -*-
"""
用法：
   py 2_run.py                 正常跑（batches -> out）
   py 2_run.py batches_repair  补跑（batches_repair -> out_repair）
"""
import json, os, sys, glob, time, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

BATCH_DIR = config.BATCH_DIR
OUT_DIR   = config.OUT_DIR
if len(sys.argv) > 1:
    arg = sys.argv[1]
    BATCH_DIR = arg if os.path.isabs(arg) else os.path.join(config.BASE_DIR, arg)
    OUT_DIR   = getattr(config, "REPAIR_OUT_DIR", os.path.join(config.BASE_DIR, "out_repair"))

H = {"Authorization": "Bearer " + config.API_KEY}
lock = threading.Lock()
counter = {"n": 0}


def upload(path):
    with open(path, "rb") as f:
        r = requests.post(config.BASE_URL + "/files/upload", headers=H,
                          files={"file": (os.path.basename(path), f, "text/plain")},
                          data={"user": config.USER}, timeout=(10, 120))
    if r.status_code not in (200, 201):
        raise RuntimeError("upload HTTP %s: %s" % (r.status_code, r.text[:200]))
    return r.json()["id"]


def run_workflow(fid):
    payload = {"inputs": {"qa_file": {"type": "document",
                                      "transfer_method": "local_file",
                                      "upload_file_id": fid}},
               "response_mode": "streaming", "user": config.USER}
    r = requests.post(config.BASE_URL + "/workflows/run", json=payload, headers=H,
                      stream=True, timeout=(10, 900))
    if r.status_code != 200:
        raise RuntimeError("run HTTP %s: %s" % (r.status_code, r.text[:300]))
    final = None
    for line in r.iter_lines():
        if not line:
            continue
        s = line.decode("utf-8")
        if not s.startswith("data:"):
            continue
        try:
            ev = json.loads(s[5:].strip())
        except Exception:
            continue
        if ev.get("event") == "workflow_finished":
            final = ev.get("data", {})
    if final is None:
        raise RuntimeError("没收到 workflow_finished")
    if final.get("status") != "succeeded":
        raise RuntimeError(final.get("error") or "workflow failed")
    return final.get("outputs") or {}


def do_batch(idx, total, p):
    name = os.path.basename(p)[:-4]
    outp = os.path.join(OUT_DIR, name + ".jsonl")
    if os.path.exists(outp) and os.path.getsize(outp) > 0:
        with lock:
            counter["n"] += 1
        return
    for attempt in range(1, config.RETRY + 1):
        try:
            o = run_workflow(upload(p))
            with open(outp, "w", encoding="utf-8") as f:
                f.write(o.get("jsonl") or "")
            with lock:
                counter["n"] += 1
                print("[%d/%d] %s count=%s stats=%s" %
                      (idx, total, name, o.get("count"), o.get("stats")), flush=True)
            return
        except Exception as e:
            print("[%d/%d] %s 第%d次失败: %s" % (idx, total, name, attempt, e), flush=True)
            time.sleep(3 * attempt)
    print("  -> %s 放弃，重跑本脚本会自动补" % name, flush=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = sorted(glob.glob(os.path.join(BATCH_DIR, "*.txt")))
    if not files:
        sys.exit("[错误] %s 里没有批次文件" % BATCH_DIR)

    total = len(files)
    t0 = time.time()
    print("批次目录: %s" % BATCH_DIR)
    print("输出目录: %s" % OUT_DIR)
    print("批次 %d 个，同时跑 %d 个" % (total, config.PARALLEL_RUNS), flush=True)

    with ThreadPoolExecutor(max_workers=config.PARALLEL_RUNS) as ex:
        futs = [ex.submit(do_batch, i, total, p) for i, p in enumerate(files, 1)]
        for f in as_completed(futs):
            f.result()
            n = counter["n"]
            if n and n % 10 == 0:
                el = time.time() - t0
                print("   进度 %d/%d，已用 %.0f 分钟，预计还需 %.0f 分钟" %
                      (n, total, el / 60, el / n * (total - n) / 60), flush=True)

    print("批次全部结束，下一步跑 3_merge.py", flush=True)


if __name__ == "__main__":
    main()