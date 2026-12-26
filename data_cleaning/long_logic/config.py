# -*- coding: utf-8 -*-
"""
只改下面两行：BASE_URL 和 API_KEY，其余保持默认。
"""

BASE_URL      = "/"     # 自建 Dify；云端用 https://api.dify.ai/v1
API_KEY       = "/"              # 应用左侧「访问 API」里生成
DATA_FILE     = "to_expand.jsonl"         # 你的数据文件名；留空=自动在文件夹里找
BATCH_SIZE    = 25                        # 每批条数（不改 .env 时上限 29）
PARALLEL_RUNS = 4                         # ← 新增：同时跑几个批次
RETRY         = 3
USER          = "plc-clean"

import json, os, glob, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE_URL = str(BASE_URL).strip().rstrip("/")
API_KEY  = str(API_KEY).strip()

BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
BATCH_DIR      = os.path.join(BASE_DIR, "batches")
OUT_DIR        = os.path.join(BASE_DIR, "out")
REPAIR_BATCH   = os.path.join(BASE_DIR, "batches_repair")
REPAIR_OUT_DIR = os.path.join(BASE_DIR, "out_repair")


def find_data_file():
    if DATA_FILE:
        p = DATA_FILE if os.path.isabs(DATA_FILE) else os.path.join(BASE_DIR, DATA_FILE)
        if os.path.exists(p):
            return p
        print("[警告] DATA_FILE=%s 不存在，改为自动查找" % DATA_FILE)

    cands = []
    for ext in ("*.jsonl", "*.json", "*.txt"):
        for p in glob.glob(os.path.join(BASE_DIR, ext)):
            n = os.path.basename(p).lower()
            if os.path.isfile(p) and not n.startswith(("all_expanded", "manifest", "train")):
                cands.append(p)
    cands = sorted(set(cands))
    if not cands:
        sys.exit("[错误] 文件夹里没找到 .json / .jsonl / .txt 数据文件")
    if len(cands) == 1:
        return cands[0]
    for i, p in enumerate(cands, 1):
        print("  [%d] %s  (%.0f KB)" % (i, os.path.basename(p), os.path.getsize(p) / 1024))
    return cands[int(input("选第几个: ")) - 1]


def load_records(path):
    text = open(path, encoding="utf-8-sig").read().strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict):
            for v in obj.values():
                if isinstance(v, list):
                    return v
    except Exception:
        pass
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