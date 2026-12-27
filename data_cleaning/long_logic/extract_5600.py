#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os, glob, random

N = 5600          # 抽多少条
SEED = 42         # 随机种子
INFILE = ""       # 留空 = 自动找；也可写 "qa_7094.json"

BASE = os.path.dirname(os.path.abspath(__file__))

# 1) 找输入文件
if INFILE:
    path = os.path.join(BASE, INFILE)
else:
    cands = [p for p in glob.glob(os.path.join(BASE, "*.json*")) if os.path.isfile(p)]
    assert cands, "文件夹里没找到 .json 文件"
    if len(cands) == 1:
        path = cands[0]
    else:
        for i, p in enumerate(cands, 1):
            print(f"[{i}] {os.path.basename(p)}")
        path = cands[int(input("选第几个: ")) - 1]

print("输入:", path)

# 2) 读数据（JSON 数组 / JSONL 都支持，不改任何字段）
text = open(path, encoding="utf-8-sig").read().strip()
try:
    rows = json.loads(text)
    if isinstance(rows, dict):
        rows = next(v for v in rows.values() if isinstance(v, list))
except json.JSONDecodeError:
    rows = [json.loads(l) for l in text.splitlines() if l.strip()]

print("读入", len(rows), "条")
assert len(rows) >= N, f"数据只有 {len(rows)} 条，不足 {N}"

# 3) 打乱，取前 5600
random.Random(SEED).shuffle(rows)
train, rest = rows[:N], rows[N:]

# 4) 写出
out = os.path.join(BASE, "split_out")
os.makedirs(out, exist_ok=True)

def dump(name, data):
    p = os.path.join(out, name)
    with open(p, "w", encoding="utf-8") as f:
        for r in data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(name, len(data), "条 ->", p)

dump("to_expand.jsonl", train)     # 5600 条，拿去 Dify 扩写
dump("holdout.jsonl", rest)        # 剩下的 1494 条

print("完成。")
input("按回车退出...")