# 评测脚本

本目录存放模型效果评测与盲测相关的脚本。

## 文件说明

| 文件 | 说明 |
|---|---|
| `blind_eval.py` | 盲测执行脚本，调用模型对评测集生成回答 |
| `blind_report.py` | 盲测结果统计与报告生成 |

## 使用方式

```bash
# 1. 生成盲测结果
python blind_eval.py --eval-set eval_set.jsonl --out blind_pred.jsonl

# 2. 统计并生成报告
python blind_report.py --pred blind_pred.jsonl
```

## 说明

- 评测集 `eval_set.jsonl`（200 条）与锁定文件 `eval_lock.json` 未公开
- 评测采用关键词命中 + SequenceMatcher 字符级相似度判定
- 盲测环节的参考答案不参与模型输入，避免数据泄漏

## 相关

- 评测结果：[docs/7b-v1-eval.pdf](../docs/7b-v1-eval.pdf)
- 失败复盘：[docs/7b-v1-failure-review.md](../docs/7b-v1-failure-review.md)