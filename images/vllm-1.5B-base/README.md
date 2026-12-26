# vLLM 推理环境验证

在 RTX 3080 Ti 上使用 vLLM 部署 Qwen2.5-1.5B-Instruct 模型，验证推理环境是否可用。

本次测试**不涉及本项目微调后的模型**，仅使用官方原始模型跑通部署链路，
为后续自研模型的大规模调用做环境预验证。

## 测试环境

| 项 | 配置 |
|---|---|
| GPU | NVIDIA RTX 3080 Ti（12 GB） |
| 运行环境 | AutoDL 容器 |
| 推理框架 | vLLM（OpenAI 兼容 API Server） |
| 模型 | Qwen2.5-1.5B-Instruct（官方原始模型，未微调） |
| 服务地址 | `http://0.0.0.0:8000` |

## 启动服务

```bash
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-1.5B-Instruct \
  --served-model-name qwen2.5-1.5b-instruct \
  --host 0.0.0.0 \
  --port 8000
```

> 后续切换到自研模型时，只需把 `--model` 改为本地权重路径、
> `--served-model-name` 改为自己的模型名，其余配置不变。

## 测试内容

1. 启动 vLLM API Server，确认 OpenAI 兼容接口可用
2. 用 `test.py` 模拟 50 个用户并发请求 `/v1/chat/completions`
3. 统计请求成功率与延迟

## 测试结果

### 1. 服务启动

![vLLM 服务启动日志](images/1.5b-v1/server_start.png)

服务正常启动，`/v1/chat/completions` 接口返回 `200 OK`。

### 2. 并发压测

![并发压测结果](images/1.5b-v1/stress_test.png)

| 指标 | 结果 |
|---|---|
| 并发用户数 | 50 |
| 成功请求 | 50 / 50 |
| 失败请求 | 0 |
| 总耗时 | 2.33 s |
| 平均单请求延迟 | 1.99 s |
| 最慢请求延迟 | 2.30 s |

## 结论

vLLM 在 RTX 3080 Ti 上可正常运行 Qwen2.5-1.5B-Instruct，
OpenAI 兼容接口可用，50 并发下请求全部成功、平均延迟约 2 秒。

本次测试属于**环境验证**，用于确认部署链路可行，不代表生产环境的性能指标。
自研模型微调完成后，将复用同一套部署流程，并在更大规模压测中进一步验证
吞吐量、显存占用与长上下文表现。

## 文件说明

| 文件 | 说明 |
|---|---|
| `test.py` | 并发压测脚本 |
| `images/` | 测试结果截图 |