# zhikong-llm

工业自动化领域 LLM 项目，包含 PLC 案例研究。

## 目录结构

```
zhikong-llm/
├── data_cleaning/          数据清洗（短文本 QA / 长文本逻辑拓展）
├── evaluation/             评测集构建与盲测脚本
├── dify/                   Dify 工作流 DSL
├── docs/                   技术报告与复盘文档
├── images/                 测试与训练截图
├── samples/                数据格式示例（每类 5 条）
├── .gitignore
├── LICENSE
└── README.md
```
##文档
| 文档 | 说明 |
|---|---|
| [vllm_concurrency_test_4080S32G.pdf](docs/vllm_concurrency_test_4080S32G.pdf) | 7B v1 模型 vLLM 并发测试报告（RTX 4080 SUPER 32 GB） |
| [7b-v1-eval.pdf](docs/7b-v1-eval.pdf) | 7B v1 模型效果测评报告 |
| [7b-v1-failure-review.md](docs/7b-v1-failure-review.md) | 7B v1 失败复盘（教学反例） |

## 模型权重

| 版本 | 状态 | 链接 |
|---|---|---|
| 7B v1 | ⚠️ **效果未达预期**，保留作教学反例 | [midrobot/zhikong7B-v1](https://modelscope.cn/models/midrobot/zhikong7B-v1) |

> **v1 是本项目第一次微调尝试，训练效果未达预期。**
> 命中率 23.8%（目标 > 70%），答案相似度 0.196（目标 0.30–0.50）。
> 保留该版本仅作为过程记录与后续版本的对照基线，**不建议直接使用**。
>
> 失败复盘见 [7b-v1-failure-review.md](docs/7b-v1-failure-review.md)。

基座模型：[Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)

> 权重采用 CC BY-NC 4.0 许可，**禁止商业用途**。

## 训练与评测

### 训练 loss

![7B v1 训练 loss](images/train-zhikong7B-v1/loss_curve.png)

loss 从 3.25 快速下降，约 200 步降至 2.0；此后缓慢下行，
在 step 800–2100 稳定在 **1.60** 附近形成平台，未继续下降。

相比 SFT 常见区间 1.0–1.3 明显偏高，说明模型未充分收敛。
### 评测结果

![7B v1 评测报告](images/eval-zhikong7B-v1/eval_report.png)

| 指标 | 实测 | 目标 |
|---|---|---|
| 关键编号命中率 | 15 / 63 = **23.8%** | > 70% |
| 字符级相似度（均值） | **0.196** | 0.30 – 0.50 |
| 输出长度（平均 / 中位 / P95） | 95 / 93 / 152 | — |

形式问题合计 6 / 200（3%），输出格式基本正常，但内容命中率不足 ——
典型的**学会了怎么说，没学会说什么**。

训练与评测明细见 [images/train-zhikong7B-v1](images/train-zhikong7B-v1/README.md)
与 [images/eval-zhikong7B-v1](images/eval-zhikong7B-v1/README.md)。

## 评测与盲测

`evaluation/` 目录下为评测集构建与盲测环节的脚本：

| 文件 | 作用 |
|---|---|
| `eval.py` | 从清洗后的源数据隔离出盲测评测集（按产品族分层抽样 200 条） |
| `trainpool.py` | 从源数据剔除评测题，生成不含泄漏的训练池 |
| `blind_eval.py` | 调用模型对评测集生成回答（不提供参考答案） |
| `blind_report.py` | 统计输出长度、形式问题、关键编号命中、字符级相似度 |

评测集与锁定文件（`eval_set.jsonl`、`eval_lock.json`）含数据，未公开。
详见 [evaluation/README.md](evaluation/README.md)。

## 推理部署测试

| 测试 | 模型 | 平台 | 目的 |
|---|---|---|---|
| 环境验证 | Qwen2.5-1.5B-Instruct（官方基线） | RTX 3080 Ti | 验证 vLLM 部署链路可用 |
| 并发测试 | zhikong-llm 7B v1 | RTX 4080 SUPER 32 GB | 10 / 25 / 50 并发压测 |

测试截图与报告图号的对应关系见 [图表索引](images/vllm-zhikong7B-v1/README.md)，
完整数据与分析见 [测试报告](docs/vllm_concurrency_test_4080S32G.pdf)。

> 上述测试仅验证部署链路的性能指标（吞吐、TTFT、TPOT、ITL），与模型效果无关。

## 数据说明

### 数据来源

本项目使用的原始语料来源于**西门子官方技术平台**公开发布的技术文档、手册与问答内容，由作者自行完成抽取、清洗、去重、结构化与格式转换，构建为可用于指令微调的数据集。

> 所有原始内容的著作权归 Siemens AG 所有。本项目仅对公开内容进行整理与格式转换，不主张对原始内容的任何权利。

### 使用限制

- 本项目及其中数据**仅用于学习、研究与技术交流**
- **不得用于任何商业用途**
- 实际设备操作、参数修改与故障处置，请以西门子官方文档和现场安全规程为准
- 如权利人认为内容使用不当，请联系作者删除

### 数据格式

完整数据集因版权与规模原因未公开。`samples/` 目录下提供每类 5 条样例，字段结构与完整数据集完全一致。

| 文件 | 任务类型 | 格式 |
|---|---|---|
| `samples/short_qa_sample.json` | 短文本 QA（故障问答） | JSON 数组 |
| `samples/long_logic_sample.jsonl` | 长文本逻辑拓展（现场排障推理） | JSONL |

字段说明与完整样例见 [samples/README.md](samples/README.md)。

## Dify 工作流

`dify/` 目录下为项目使用的 Dify 工作流 DSL 文件，可直接导入复现。

导入后需自行配置模型供应商 API Key 与知识库。详见 [dify/README.md](dify/README.md)。

## 许可证

代码部分采用 [MIT License](LICENSE)。

模型权重采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，禁止商业用途。

数据内容的使用限制见上文「数据说明」，不随 MIT 许可一同授权。

## 免责声明

本项目为个人技术研究与学习项目，与 Siemens AG 无任何关联，未获得其授权或认可。
所有商标、产品名称与技术文档著作权归各自权利人所有。