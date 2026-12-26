# zhikong-llm

End-to-end domain LLM fine-tuning, evaluation \& deployment framework. PLC case study included.

# zhikong-llm

工业自动化领域 LLM 项目，包含 PLC 案例研究。

## 目录结构

```
zhikong-llm/
├── data_cleaning/
│   ├── short_qa/          短文本 QA 数据清洗与判断
│   └── long_logic/        长文本逻辑拓展数据清洗
├── deployment/
│   └── vllm/              vLLM 推理环境验证与并发测试
├── dify/                  Dify 工作流 DSL
├── docs/                  技术报告
├── samples/               数据格式示例
├── .gitignore
├── LICENSE
└── README.md
```

## 文档

| 文档 | 说明 |
|---|---|
| [vllm_concurrency_test_4080S32G.pdf](docs/vllm_concurrency_test_4080S32G.pdf) | 7B v1 模型 vLLM 并发测试报告（RTX 4080 SUPER 32 GB） |

## 推理部署测试

`deployment/vllm/` 下为 vLLM 推理环境的验证与并发测试记录。

| 测试 | 模型 | 平台 | 目的 |
|---|---|---|---|
| 环境验证 | Qwen2.5-1.5B-Instruct（官方基线） | RTX 3080 Ti | 验证 vLLM 部署链路可用 |
| 并发测试 | zhikong-llm 7B v1 | RTX 4080 SUPER 32 GB | 10 / 25 / 50 并发压测 |

测试说明见 [deployment/vllm/README.md](deployment/vllm/README.md)，
图表与报告的对应关系见 [图表索引](deployment/vllm/images/vllm-zhikong7B-v1/README.md)。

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

数据内容的使用限制见上文「数据说明」，不随 MIT 许可一同授权。

## 免责声明

本项目为个人技术研究与学习项目，与 Siemens AG 无任何关联，未获得其授权或认可。
所有商标、产品名称与技术文档著作权归各自权利人所有。