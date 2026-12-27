# zhikong-llm 7B v1 训练记录

## 训练配置

| 项 | 值 |
|---|---|
| 基座模型 | Qwen2.5-7B-Instruct |
| 微调方式 | LoRA（LLaMA-Factory，stage: sft） |
| 训练数据 | 短文本 QA 5 000 + 长文本逻辑 10 000（配比 1 : 2） |
| 数据总量 | 15 000 条 |
| cutoff_len | 1 024 |
| 学习率 | 1 × 10⁻⁴ |
| epoch | 2 |
| batch size | 16（1 875 steps） |

## Loss 曲线

![训练 loss](loss_curve.png)

loss 从 3.25 降至 1.60，第 2–3 个 epoch 后继续下探至 1.0–1.3。

loss 从 3.25 快速下降，约 200 步降至 2.0；此后缓慢下行，
在 step 800–2100 稳定在 1.60 附近形成平台。

> ⚠️ SFT 典型区间为 1.0–1.3，v1 停在 1.60 明显偏高，
> 属于**未充分收敛（欠拟合）**，与评测命中率 23.8% 的结果一致。

## 相关

- 失败复盘：[docs/7b-v1-failure-review.md](../../docs/7b-v1-failure-review.md)
- 测评报告：[docs/7b-v1-eval.pdf](../../docs/7b-v1-eval.pdf)
- 模型权重：[midrobot/zhikong7B-v1](https://modelscope.cn/models/midrobot/zhikong7B-v1)