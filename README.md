# RAG全流程 - Baseline评估与优化系统

完整的RAG（检索增强生成）基线建立与系统优化框架，专注于金融领域文档问答。

## 项目概述

本项目实现了一个模块化的RAG系统，包含：
- **Baseline建立**：构建可复现的基准系统
- **测试集生成**：自动生成多类型测试问题
- **RAGAS评估**：四维度量化评估（Faithfulness、Answer Relevancy、Context Precision、Context Recall）
- **Badcase分析**：自动分类错误类型
- **实验管理**：版本化追踪优化过程

## 项目结构

```
RAG全流程/
├── config/                     # 配置文件
│   └── baseline.yaml          # Baseline配置
├── data/                       # 数据目录
│   ├── raw_pdfs/              # 原始PDF文档（金融领域）
│   ├── knowledge_base/        # 向量知识库
│   ├── test_set/              # 测试集
│   └── test_set_generator.py  # 测试集生成工具
├── ingest/                     # 文档处理模块
│   ├── pdf_processor.py       # PDF解析
│   ├── chunker.py             # 文档切块
│   ├── kb_builder.py          # 向量库构建
│   └── pipeline.py            # 摄入流程
├── retrieval/                  # 检索模块
│   └── retriever.py           # Dense Vector检索器
├── generation/                 # 生成模块
│   └── generator.py           # LLM答案生成
├── evaluation/                 # 评估模块
│   ├── ragas_eval.py          # RAGAS评估
│   ├── badcase_analyzer.py    # Badcase分析
│   └── experiment_manager.py  # 实验管理
├── experiments/                # 实验结果（自动生成）
│   └── baseline_*/            # 各次实验目录
│       ├── config.yaml        # 实验配置
│       ├── metrics.json       # 评估指标
│       ├── badcases.json      # Badcase详情
│       └── report.md          # 实验报告
├── logs/                       # 日志目录
├── requirements.txt            # Python依赖
├── .env.template              # 环境变量模板
└── run_baseline.py            # 主运行脚本
```

## 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.template .env
# 编辑 .env 填入 API keys
```

### 2. 生成测试集

```bash
python data/test_set_generator.py
```

生成100条测试问题，分布：
- 基础事实查询：40%
- 多条件查询：25%
- 文档总结：20%
- 推理分析：15%

### 3. 运行Baseline

```bash
# 完整流程（包含知识库构建）
python run_baseline.py

# 跳过知识库构建（使用已有KB）
python run_baseline.py --skip-ingestion
```

### 4. 查看结果

实验结果保存在 `experiments/baseline_YYYYMMDD_HHMMSS/` 目录：
- `metrics.json`：RAGAS指标 + Badcase统计
- `badcases.json`：详细错误分析
- `report.md`：可读性报告

## Baseline配置

当前配置（刻意选择"效果一般"的方案，便于后续对比优化效果）：

| 模块 | 配置 | 说明 |
|------|------|------|
| **Embedding** | BAAI/bge-base-zh-v1.5 | 基础中文embedding |
| **LLM** | DeepSeek | 通用大模型 |
| **Chunking** | 500 tokens, overlap 50 | 简单固定切块 |
| **Retrieval** | Dense Vector (FAISS) | 纯向量检索，top-k=5 |
| **优化空间** | 未启用 | 无Query Rewrite、Hybrid Search、Rerank |

## 评估体系

### RAGAS指标

| 指标 | 含义 | 说明 |
|------|------|------|
| **Faithfulness** | 忠实度 | 答案是否基于检索内容，无幻觉 |
| **Answer Relevancy** | 答案相关性 | 答案是否直接回答问题 |
| **Context Precision** | 上下文精确度 | 检索的文档是否相关 |
| **Context Recall** | 上下文召回率 | 检索是否覆盖答案所需信息 |

### Badcase分类

| 错误类型 | 说明 |
|----------|------|
| `retrieval_no_results` | 检索失败：未检索到文档 |
| `retrieval_wrong_docs` | 检索失败：检索到错误文档 |
| `generation_hallucination` | 生成问题：幻觉（不基于上下文） |
| `generation_irrelevant` | 生成问题：答非所问 |
| `generation_incomplete` | 生成问题：信息遗漏 |
| `document_processing` | 文档处理：解析错误 |

## 优化计划

后续将按以下顺序优化（遵循开闭原则）：

1. **切块优化**
   - 针对金融长文本、表格优化
   - 语义切块 vs 固定切块
   - Chunk大小实验

2. **检索优化**
   - Hybrid Search（Dense + Sparse）
   - Reranker引入
   - Embedding模型对比

3. **Query处理**
   - Query Rewrite
   - 意图识别
   - 关键词提取

4. **模型微调**
   - 金融领域Embedding微调
   - LLM针对金融问答微调

## 模块说明

### 摄入模块 (ingest/)

- **PDFProcessor**：支持pdfplumber（表格友好）和PyPDF2
- **TextChunker**：基于LangChain，支持tiktoken计数
- **KnowledgeBaseBuilder**：FAISS向量库构建

### 检索模块 (retrieval/)

- **DenseRetriever**：纯向量检索
- **RetrieverFactory**：工厂模式，便于扩展

### 生成模块 (generation/)

- **AnswerGenerator**：支持DeepSeek、OpenAI等
- 可自定义Prompt模板

### 评估模块 (evaluation/)

- **RAGASEvaluator**：集成RAGAS库
- **BadcaseAnalyzer**：自动分类错误
- **ExperimentManager**：实验版本管理

## 注意事项

### API Keys

需要配置：
- `DEEPSEEK_API_KEY`：用于LLM生成
- `OPENAI_API_KEY`：用于RAGAS评估（或配置其他兼容API）

### 硬件要求

- **CPU模式**：可运行，embedding较慢
- **GPU模式**：推荐，需CUDA环境

修改 `config/baseline.yaml` 中 `device: "cuda"` 或 `"cpu"`

### 数据要求

- PDF文档放在 `data/raw_pdfs/`
- 当前包含5份金融文档，计划扩展到50份

## 实验对比

```bash
# 生成多个实验的对比报告
python -c "
from evaluation.experiment_manager import ExperimentManager
manager = ExperimentManager('experiments')
manager.compare_experiments([
    'experiments/baseline_20260804_100000',
    'experiments/optimized_v1_20260805_100000'
], 'experiments/comparison.md')
"
```

## 多轮对话（待实现）

后续扩展：
- 长期记忆：跨会话知识
- 短期记忆：对话上下文管理
- 指代消解、上下文遗忘处理

## 技术栈

- **框架**：LangChain
- **向量库**：FAISS
- **Embedding**：sentence-transformers
- **评估**：RAGAS
- **LLM**：OpenAI-compatible API

## 贡献

遵循开闭原则设计，新增优化策略：
1. 在对应模块创建新策略类
2. 更新工厂方法支持新策略
3. 在配置文件中切换策略
4. 无需修改核心代码

## 许可

[根据项目需要填写]

---

**当前状态**：✅ Baseline系统已完成，可开始测试和优化
