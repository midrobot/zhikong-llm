# 评测与盲测

本目录包含评测集构建与盲测环节的四个脚本。

## 处理流程

```
merged_siemens_clean.json
   │  eval.py             隔离盲测评测集（按产品族分层抽样 200 条）
   ▼
eval_set.jsonl / eval_lock.json / eval_questions.txt
   │  trainpool.py        从源数据剔除评测题
   ▼
merged_siemens_trainpool.json  →  用于训练

        ── 训练完成后 ──

eval_set.jsonl
   │  blind_eval.py       逐条调用模型生成回答
   ▼
预测结果 jsonl
   │  blind_report.py     统计输出并生成报告
   ▼
终端报告
```

## 文件说明

| 文件 | 作用 | 输入 | 输出 |
|---|---|---|---|
| `eval.py` | 隔离盲测评测集 | `merged_siemens_clean.json` | `eval_set.jsonl`、`eval_lock.json`、`eval_questions.txt` |
| `trainpool.py` | 从源数据剔除评测题，生成训练池 | `merged_siemens_clean.json`、`eval_lock.json` | `merged_siemens_trainpool.json` |
| `blind_eval.py` | 调用模型对评测集生成回答 | `eval_set.jsonl` | 预测结果 jsonl |
| `blind_report.py` | 统计预测结果并输出报告 | 预测结果 jsonl | 终端报告 |

## 各脚本说明

### `eval.py` —— 隔离盲测评测集

- 从 `merged_siemens_clean.json`（或 `merged_siemens_final.json`）读取清洗后的源数据
- 先排除已用于扩写/训练的源问题（`all_expanded.jsonl`、`to_expand.jsonl`）
- 按产品族分层轮流抽样，取 200 条（`N_EVAL = 200`、`SEED = 7`）
- 若 `eval_lock.json` 已存在则直接复用，保证评测集每次完全一致
- 输出 `eval_set.jsonl`，每条含 `id` / `family` / `question` / `reference_answer`
- 末尾自动做泄漏校验：评测集与训练集重叠必须为 0

**产品族分层关键词**

| 产品族 | 关键词 |
|---|---|
| S7-1200 | S7-1200 / 1200 |
| S7-1500 | S7-1500 / 1500 |
| S7-300/400 | S7-300 / S7-400 |
| S7-200 | S7-200 / 200SMART / 200 SMART |
| SINAMICS/变频 | G120 / G130 / G150 / S120 / V90 / V20 / MM4 / 变频 |
| SINUMERIK/840D | 840D / 802D / 828D / SINUMERIK |
| 网络/通信 | SCALANCE / PROFINET / PROFIBUS / 交换机 / 通信 |
| 其它 | 未匹配到以上关键词 |

### `trainpool.py` —— 生成训练池

- 读取 `eval_lock.json` 中的归一化问题集合
- 从 `merged_siemens_clean.json` 中剔除评测题
- 自动识别问题字段（依次尝试 `instruction` / `question` / `问题` / `input` / `prompt` / `q`）
- 输出 `merged_siemens_trainpool.json`
- 二次校验：训练池内不得出现任何评测题

### `blind_eval.py` —— 盲测执行

- 读取 `eval_set.jsonl`，**只把 `question` 送入模型**，不提供 `reference_answer`
- 逐条调用推理服务生成回答
- 结果落盘为 jsonl，供 `blind_report.py` 统计

### `blind_report.py` —— 结果统计

对预测结果做五类统计：

| 统计项 | 内容 |
|---|---|
| 输出长度 | 平均 / 中位 / P95 / 最大，以及分段分布 |
| 形式问题 | 空输出、元话语、编号分段、混入 JSON 片段、英文占比 > 40%、疑似复读 |
| 关键编号命中 | 参考答案含编号的样本中，输出是否包含相同编号 |
| 字符级相似度 | 与参考答案做字符级比对，给出平均 / 中位 / P95 |
| 各产品族平均字数 | 按 `family` 分组统计平均输出字数 |

## 盲测隔离原则

| 原则 | 实现方式 |
|---|---|
| 评测题不参与训练 | 抽样前先排除已用于扩写/训练的源问题 |
| 评测集固定不变 | `eval_lock.json` 记录 200 条问题的归一化文本，重复运行时直接复用 |
| 防止数据泄漏 | 脚本末尾自动校验：评测集与训练集重叠必须为 0 |
| 训练池剔除评测题 | `trainpool.py` 从源数据中删除锁定题并二次校验 |
| 盲测不看答案 | `blind_eval.py` 只传 `question`，不传 `reference_answer` |

## 归一化规则

`eval.py` 与 `trainpool.py` 共用同一套 `norm()`，保证两边比对口径一致：

1. 去掉开头的「西门子设备：」前缀
2. 转小写
3. 去掉空白与中英文标点

## 使用方式

```bash
# 1. 构建评测集
python eval.py

# 2. 生成不含评测题的训练池
python trainpool.py

# 3. 训练完成后执行盲测
python blind_eval.py

# 4. 统计结果
python blind_report.py
```

## 数据文件

| 文件 | 内容 |
|---|---|
| `eval_set.jsonl` | 评测集 200 条 |
| `eval_lock.json` | 评测集锁定指纹（`questions` / `questions_norm` / `families` / `seed` / `source`） |
| `eval_questions.txt` | 问题清单（序号 + 问题） |
| `merged_siemens_trainpool.json` | 剔除评测题后的训练池 |
| `merged_siemens_clean.json` | 清洗后的源数据 |