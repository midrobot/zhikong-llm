# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

src = config.find_data_file()
rows = config.load_records(src)
print("数据文件:", src)
print("读入:", len(rows), "条")
if not rows:
    sys.exit("[错误] 一条都没读到")

n = config.BATCH_SIZE
if n > 29:
    print("[警告] BATCH_SIZE=%d > 29，代码节点的数组输出会被沙箱拦住" % n)

os.makedirs(config.BATCH_DIR, exist_ok=True)
for f in os.listdir(config.BATCH_DIR):
    os.remove(os.path.join(config.BATCH_DIR, f))

k = 0
for i in range(0, len(rows), n):
    p = os.path.join(config.BATCH_DIR, "b%03d.txt" % k)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows[i:i + n]:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    k += 1

print("已切成 %d 个批次（每批 %d 条）-> %s" % (k, n, config.BATCH_DIR))