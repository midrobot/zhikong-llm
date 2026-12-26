# 7B v1 模型 vLLM 并发测试 · 图表索引

本目录存放 `zhikong-llm 7B v1` 模型在 vLLM 下的并发测试截图。
图片编号与测试报告《并发测试——4080S32G版本.pdf》中的 **图 1 – 图 11** 一一对应，
详细数据与结论请对照报告原文查看。

## 测试环境

| 项 | 配置 |
|---|---|
| GPU | NVIDIA RTX 4080 SUPER 32 GB（31.5 GiB，80 SM，Ada 8.9） |
| 驱动 | 595.71.05 |
| Python | 3.11.18 |
| vLLM | 0.10.2 |
| PyTorch | 2.8.0+cu128 |
| transformers | 4.55.2 |
| peft | 0.22.0 |
| 模型 | Qwen2.5-7B-Instruct + LoRA（r=8, α=16, dropout=0），merge 后 BF16 |
| 服务 | vLLM OpenAI 兼容 API Server |

## 启动参数

```bash
--max-model-len 6144
--gpu-memory-utilization 0.90
--max-num-seqs 64
--max-num-batched-tokens 4096
--enable-chunked-prefill
--kv-cache-dtype fp8
--no-enable-prefix-caching
```

> KV Cache 可承载最大并发 82.12x（6144 tokens/request），覆盖本次 50 并发测试需求。

## 图表索引

| 图号 | 文件 | 内容 | 报告页 |
|---|---|---|---|
| 图 1 | `env_snapshot.png` | 运行环境快照（GPU / 驱动 / CUDA / 框架版本） | p.2 |
| 图 2 | `launch_log.png` | vLLM 服务启动日志，显示 KV Cache 82.12x | p.2 |
| 图 3 | `smoke_lock.png` | 冒烟测试（`ignore_eos` / `min_tokens` 校验） | p.3 |
| 图 4 | `c10.png` | 10 并发压测结果 | p.4 |
| 图 5 | `c25.png` | 25 并发压测结果 | p.5 |
| 图 6 | `c50.png` | 50 并发压测结果 | p.6 |
| 图 7 | `c50_repeat.png` | 50 并发重复测试（稳定性验证） | p.7 |
| 图 8 | `summary_table.png` | 各并发档位汇总表 | p.8 |
| 图 9 | `knee_full.png` | 性能拐点分析（a）–（d） | p.9 |
| 图 10 | `knee_single.png` | 单点拐点分析 | p.10 |
| 图 11 | `answers.png` | 模型输出样例（H01–H03） | p.11 |

## 关键结果

摘自 图 8 `summary_table.png`：

| 并发 | 总耗时 (s) | 吞吐 (tok/s) | 相对线性扩展效率 | TTFT p50 / p95 (ms) | TPOT p50 (ms) | ITL p50 (ms) |
|---|---|---|---|---|---|---|
| 10 | 29.3 | 327 | 100% | 129 / 629 | 24 | 64 |
| 25 | 15.9 | 602 | 74% | 310 / 312 | 27 | 55 |
| 50 | 13.1 | 731 | 45% | 715 / 5003 | 48 | 568 |
| 50（重复） | 14.1 | 683 | 42% | 764 / 5105 | 51 | 794 |

全部档位请求成功率 50 / 50，`num_preemptions_total = 0`，KV Cache 占用约 9%。

> 完整指标（prefill 分离 TTFT、TPOT h/l、ITL p95 等）与结论分析见测试报告。

## 相关文件

- 测试报告：[vllm_concurrency_test_4080S32G.pdf](../docs/vllm_concurrency_test_4080S32G.pdf)