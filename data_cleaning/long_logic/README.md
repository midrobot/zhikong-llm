# 长文本逻辑拓展 · 数据清洗

将原始 PLC 故障问答通过 Dify 工作流扩写为「新问法」的长链推理样本，
最终输出可直接用于 SFT 训练的 `messages` 格式数据。

## 处理流程

```
原始问答 (to_expand.jsonl)
   │  extract_5600.py      随机抽 5600 条，其余留作 holdout
   ▼
   │  1_split.py           按 BATCH_SIZE 切批
   ▼
batches/b000.txt …
   │  2_run.py             上传 Dify 工作流，流式取回结果
   ▼
out/b000.jsonl …
   │  3_merge.py           合并 + 按源问题去重
   ▼
all_expanded.jsonl
   │  5_repair.py          挑出非 ok 记录，重拼补跑批次
   ▼
batches_repair/r000.txt
   │  2_run.py batches_repair
   ▼
out_repair/*.jsonl
   │  3_merge.py           再次合并（补跑结果优先）
   ▼
all_expanded.jsonl
   │  4_to_train.py        过滤 + 组装 messages 格式
   ▼
train.jsonl / train_flat.jsonl
   │  6_check_repeat.py    重复度体检
   │  7_purge.py           脏数据清洗
   ▼
最终训练数据
```

## 文件说明

| 文件 | 作用 |
|---|---|
| `config.py` | 全局配置：Dify 地址、API Key、批次大小、并发数等 |
| `extract_5600.py` | 从原始数据集随机抽 5600 条，其余存为 `holdout.jsonl` |
| `1_split.py` | 把数据切成 `BATCH_SIZE` 条一批的 txt 文件 |
| `2_run.py` | 调用 Dify 工作流 API 批量处理，支持并发与重试 |
| `3_merge.py` | 合并所有批次结果，按 `src_question` 去重 |
| `5_repair.py` | 把 `failed` / `need_check` 的记录重拼成补跑批次 |
| `4_to_train.py` | 过滤可用样本，输出 `messages` 与扁平两种训练格式 |
| `6_check_repeat.py` | 训练前重复度体检：重复答案、高频句、Jaccard 相似度 |
| `7_purge.py` | 清洗脏数据：JSON 混入、反问用户、英文占比过高 |

## 快速开始

```bash
# 0. 配置 Dify 地址与 API Key
#    编辑 config.py 里的 BASE_URL 和 API_KEY

# 1.（可选）从原始数据抽 5600 条
python extract_5600.py

# 2. 切批
python 1_split.py

# 3. 调 Dify 扩写
python 2_run.py

# 4. 合并
python 3_merge.py

# 5. 补跑未成功的记录
python 5_repair.py
python 2_run.py batches_repair
python 3_merge.py

# 6. 转训练格式
python 4_to_train.py

# 7. 质控
python 6_check_repeat.py
python 7_purge.py
```

## 配置说明（config.py）

| 项 | 说明 |
|---|---|
| `BASE_URL` | Dify API 地址；自建填内网地址，云端填 `https://api.dify.ai/v1` |
| `API_KEY` | Dify 应用「访问 API」里生成的密钥 |
| `DATA_FILE` | 输入数据文件名；留空则自动在目录里查找 |
| `BATCH_SIZE` | 每批条数，**上限 29**（代码节点数组输出会被沙箱拦住） |
| `PARALLEL_RUNS` | 同时跑几个批次 |
| `RETRY` | 单批失败重试次数 |
| `USER` | Dify API 的 user 标识 |

## 输出格式

### `train.jsonl`（对话格式）

```json
{
  "messages": [
    {"role": "system", "content": "你是西门子 PLC 维修专家。面对现场故障问题，请按现象与范围、假设与排查、定位与机理、处置与复测的顺序给出完整回答。"},
    {"role": "user", "content": "…"},
    {"role": "assistant", "content": "…"}
  ]
}
```

### `train_flat.jsonl`（扁平格式）

```json
{"question": "…", "answer": "…"}
```

## 过滤规则（4_to_train.py）

| 规则 | 值 |
|---|---|
| 状态要求 | `ok`，或 `need_check` 且错误全在 `ANSWER_SHORT` / `ANSWER_LONG` / `NUMBERED` 内 |
| 答案长度 | 280 ≤ 字数 ≤ 2000 |
| 去重方式 | 按 `src_question` 去重，补跑结果优先保留 |
| 顺序 | 固定随机种子 42 打乱 |

## 质控标准（6_check_repeat.py）

| 指标 | 合格线 |
|---|---|
| 完全相同的答案 | 0 条 |
| 高频句单条占比 | < 20% |
| 答案两两 4-gram Jaccard 平均 | < 0.25 |
| 新问题 vs 原问题相似度平均 | < 0.6 |
| 新问题 vs 原问题相似度 > 0.85 占比 | < 5% |

## 脏数据清洗（7_purge.py）

| 类型 | 判定 |
|---|---|
| `JSON_MIX` | 答案里混入 JSON / `question` 字段 |
| `ASK_BACK` | 反问用户（请提供 / 无法确定 / please provide 等） |
| `TOO_ENGLISH` | 长度 > 50 且英文占比 > 45% |

## 注意事项

- **`config.py` 里的 `API_KEY` 不要提交到仓库**，本地填写真实值，仓库内保留占位符
- `BATCH_SIZE` 超过 29 会导致 Dify 代码节点沙箱报错
- 中间产物可随时重跑，脚本按文件名跳过已完成批次（`2_run.py` 会检查 `out/` 是否已存在）