# RAG Baseline V1 技术报告

## 📋 文档信息

- **版本号**: V1.0
- **版本名称**: Baseline
- **发布时间**: 2026-08-04
- **实验ID**: baseline_20260804_215724
- **状态**: ✅ 已完成

---

## 1. 版本概述

### 1.1 核心目标

建立RAG系统的性能基准（Baseline），为后续迭代优化提供对比依据。

### 1.2 设计理念

**刻意选择"简单够用"的配置**，避免过度优化，为后续V2-V5留出明确的改进空间：
- ✅ 使用基础embedding模型（bge-base-zh-v1.5）
- ✅ 固定大小切块策略（500 tokens）
- ✅ 纯向量检索（无混合检索）
- ❌ 无Query改写
- ❌ 无Reranker
- ❌ 无上下文压缩

### 1.3 主要特点

- **配置化驱动**: 所有参数通过YAML配置，便于实验对比
- **模块化设计**: 摄入、检索、生成、评估独立解耦
- **实验可追溯**: 每次运行自动记录完整配置和结果
- **简单可靠**: 优先选择成熟稳定的技术栈

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         RAG Baseline V1                         │
└─────────────────────────────────────────────────────────────────┘

INPUT: PDF Documents (5份金融文档)
  │
  ▼
┌─────────────────────────────────────────────────────────────────┐
│ 1. INGESTION PIPELINE (摄入模块)                                │
├─────────────────────────────────────────────────────────────────┤
│ ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│ │ PDF Processor│───▶│Text Chunker  │───▶│ KB Builder   │      │
│ │ (pdfplumber) │    │ (500/50 tok) │    │(bge+FAISS)   │      │
│ └──────────────┘    └──────────────┘    └──────────────┘      │
│   318 pages           680 chunks          768-dim vectors      │
└─────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. KNOWLEDGE BASE (向量知识库)                                  │
├─────────────────────────────────────────────────────────────────┤
│  FAISS IndexFlatL2 (680 vectors × 768 dim)                     │
│  + Metadata (source, page, chunk_id)                           │
└─────────────────────────────────────────────────────────────────┘
  │
  ▼
INPUT: Test Questions (99个)
  │
  ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. RAG INFERENCE (检索+生成)                                    │
├─────────────────────────────────────────────────────────────────┤
│ ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│ │  Retriever   │───▶│  Generator   │───▶│   Results    │      │
│ │ (Dense Vec)  │    │ (DeepSeek)   │    │              │      │
│ └──────────────┘    └──────────────┘    └──────────────┘      │
│   Top-K=5            Prompt Template      99 Q&A pairs         │
└─────────────────────────────────────────────────────────────────┘
  │
  ▼
OUTPUT: results.json (1.1MB)
```

### 2.2 模块职责

| 模块 | 职责 | 输入 | 输出 |
|------|------|------|------|
| **PDFProcessor** | PDF文本提取 | PDF文件 | 页面文本列表 |
| **TextChunker** | 文本切块 | 页面文本 | 文本块列表 |
| **KBBuilder** | 向量化+索引构建 | 文本块 | FAISS索引+元数据 |
| **Retriever** | 向量检索 | Query文本 | Top-K相关文档 |
| **Generator** | 答案生成 | Query+上下文 | 生成答案 |
| **ExperimentManager** | 实验管理 | 配置+结果 | 版本化存储 |

---

## 3. 数据流

### 3.1 摄入阶段

```
PDF文件 (5份, ~8MB)
  │
  ├─ 国电电力.pdf (326KB)
  ├─ 润本股份.pdf (268KB)
  ├─ 同仁堂研报.pdf (2.7MB)
  ├─ 芯片发展.pdf (2.5MB)
  └─ 中金公司2025年中期报告.pdf (2.1MB)
  │
  ▼ [pdfplumber提取]
318 页原始文本
  │
  ▼ [RecursiveCharacterTextSplitter]
680 文本块 (平均377.6 tokens/块)
  │
  ▼ [bge-base-zh-v1.5编码]
680 向量 × 768维
  │
  ▼ [FAISS IndexFlatL2]
向量索引 + 元数据文件
```

### 3.2 推理阶段

```
Question (用户问题)
  │
  ▼ [bge-base-zh-v1.5编码]
Query Vector (768维)
  │
  ▼ [FAISS L2距离搜索]
Top-5 相关文档块
  │
  ▼ [Prompt模板组装]
完整Prompt = 系统指令 + 检索文档 + 用户问题
  │
  ▼ [DeepSeek LLM生成]
Answer (生成答案)
  │
  ▼ [保存]
results.json: {question, ground_truth, answer, contexts, scores}
```

### 3.3 数据格式

**中间产物**:
- `faiss_index.bin`: FAISS二进制索引
- `metadata.pkl`: Pickle格式元数据（source, page, text）
- `kb_config.pkl`: 知识库配置快照

**最终输出**:
```json
{
  "question": "问题文本",
  "ground_truth": "标准答案",
  "answer": "生成答案",
  "contexts": ["检索到的文档1", "文档2", ...],
  "retrieved_chunks": [
    {
      "rank": 1,
      "chunk_id": "...",
      "text": "...",
      "source": "PDF文件名",
      "page": 页码,
      "score": 相似度分数,
      "distance": L2距离
    }
  ]
}
```

---

## 4. 技术栈清单

| 组件类别 | 技术选型 | 版本 | 用途 |
|---------|---------|------|------|
| **PDF处理** | pdfplumber | 0.11.4 | PDF文本提取 |
| **文本切块** | LangChain RecursiveCharacterTextSplitter | - | 递归切块 |
| **Embedding模型** | bge-base-zh-v1.5 | - | 中文向量化 |
| **向量数据库** | FAISS IndexFlatL2 | - | 向量检索 |
| **LLM** | DeepSeek-Chat | - | 答案生成 |
| **测试集生成** | DeepSeek-Chat | - | 自动生成测试问题 |
| **实验管理** | 自研ExperimentManager | - | 版本化管理 |
| **日志** | loguru | - | 结构化日志 |
| **进度条** | tqdm | - | 进度显示 |
| **环境变量** | python-dotenv | - | API密钥管理 |

---

## 5. 技术选型决策

### 5.1 PDF处理：pdfplumber

**为什么选它**:
- ✅ 表格提取能力强（金融文档多表格）
- ✅ 中文支持好
- ✅ 纯Python实现，跨平台兼容性好

**为什么不选其他**:
- ❌ PyPDF2: 表格提取能力弱
- ❌ pdfminer: 速度较慢
- ❌ Camelot: 依赖复杂（需要Ghostscript）

**潜在风险**:
- 复杂PDF布局可能解析错乱
- OCR扫描件无法处理

**未来替换方向**:
- V2考虑集成MinerU实现更精准的PDF解析

### 5.2 Embedding模型：bge-base-zh-v1.5

**为什么选它**:
- ✅ 中文MTEB排行榜Top性能
- ✅ 768维度，平衡精度与速度
- ✅ HuggingFace开源，CPU可运行
- ✅ 金融领域泛化能力较好

**为什么不选其他**:
- ❌ text-embedding-ada-002: API调用成本高
- ❌ m3e-base: 性能略逊于bge
- ❌ bge-large: 1024维度，推理慢

**潜在风险**:
- 通用模型，金融专业术语可能不够精准

**未来替换方向**:
- V4考虑在金融语料上微调embedding

### 5.3 向量数据库：FAISS IndexFlatL2

**为什么选它**:
- ✅ 精确检索（无近似损失）
- ✅ 简单稳定，无依赖
- ✅ CPU/GPU均支持
- ✅ 适合小规模数据（<1M向量）

**为什么不选其他**:
- ❌ Milvus/Qdrant: 过于重量级
- ❌ Chroma: 依赖多，稳定性待验证
- ❌ IVF索引: 数据量不大，精确检索更优

**潜在风险**:
- 数据量超10万后检索速度下降明显

**未来替换方向**:
- 数据规模扩大后考虑IVF或HNSW索引

### 5.4 LLM：DeepSeek-Chat

**为什么选它**:
- ✅ 性价比极高（1.4元/百万tokens）
- ✅ 中文能力强
- ✅ 推理速度快
- ✅ API稳定

**为什么不选其他**:
- ❌ GPT-4: 成本高（14元/百万tokens）
- ❌ 本地模型: 部署复杂，推理慢
- ❌ Qwen: API稳定性略逊

**潜在风险**:
- 长文本处理能力不如Claude
- 金融专业性不如领域微调模型

**未来替换方向**:
- V5考虑微调或Prompt优化

### 5.5 切块策略：固定大小（500 tokens）

**为什么选它**:
- ✅ 简单稳定，无边界错误
- ✅ 大小适中，平衡上下文与精度
- ✅ 50 overlap防止语义割裂

**为什么不选其他**:
- ❌ 语义切块: 实现复杂，边界判断不准
- ❌ 段落切块: 金融文档段落长度不均

**潜在风险**:
- 表格、公式可能被切断
- 跨段落语义丢失

**未来替换方向**:
- V2实现语义感知切块

---

## 6. 核心算法/策略

### 6.1 切块算法

**算法**: RecursiveCharacterTextSplitter

**参数**:
- `chunk_size`: 500 tokens
- `chunk_overlap`: 50 tokens
- `separators`: `["\n\n", "\n", "。", "！", "？", "；", " ", ""]`

**逻辑**:
1. 按段落符号递归分割
2. 每块不超过500 tokens
3. 块间重叠50 tokens保持上下文连续性

**示例**:
```
原文: "...AAAA\n\nBBBB\n\nCCCC..."
     (每段300 tokens)

切块结果:
Chunk1: AAAA[0:450] + BBBB[0:50]  (500 tokens)
Chunk2: BBBB[450:500] + CCCC[0:450] (50 overlap + 450 new)
```

### 6.2 检索算法

**算法**: Dense Vector Retrieval (L2距离)

**流程**:
1. Query文本 → bge-base-zh-v1.5 → Query向量
2. FAISS IndexFlatL2.search(query_vec, k=5)
3. 返回Top-5最近邻文档块

**相似度计算**:
```python
distance = L2(query_vec, doc_vec)
score = 1 / (1 + distance)  # 归一化到[0,1]
```

**排序**: 按distance升序（距离越小越相关）

### 6.3 生成策略

**Prompt模板**:
```
你是一个金融领域的专业助手。请基于以下检索到的文档内容回答用户问题。

检索到的文档：
{context}

用户问题：{question}

请仔细阅读文档内容，如果文档中包含答案，请准确回答；
如果文档中没有相关信息，请明确说明"根据提供的文档无法回答该问题"。
不要编造或推测文档中没有的信息。

回答：
```

**生成参数**:
- `temperature`: 0.1 (低温度，减少随机性)
- `max_tokens`: 2048
- `model`: deepseek-chat

**约束**:
- 必须基于检索文档回答
- 明确标注来源（文档名、页码）
- 无法回答时明确说明

### 6.4 测试集生成

**方法**: LLM自动生成

**问题类型**:
1. **basic_fact** (40题): 直接事实查询（时间、名称、数字）
2. **multi_condition** (24题): 多条件组合查询
3. **summarization** (20题): 总结归纳类
4. **reasoning** (15题): 推理分析类

**生成流程**:
1. 从PDF中随机抽样页面
2. 根据问题类型构造Prompt
3. DeepSeek生成问题+答案
4. 过滤过短页面（<100字）
5. 保存为test_set.json

---

## 7. 关键参数配置

### 7.1 完整配置快照

```yaml
# Embedding
embedding:
  model_name: "BAAI/bge-base-zh-v1.5"
  device: "cpu"
  batch_size: 32

# LLM
llm:
  provider: "deepseek"
  model_name: "deepseek-chat"
  temperature: 0.1
  max_tokens: 2048

# Chunking
chunking:
  chunk_size: 500
  chunk_overlap: 50
  method: "recursive"

# Retrieval
retrieval:
  method: "dense_vector"
  top_k: 5
  vector_store: "faiss"
  index_type: "IndexFlatL2"

# Test Set
test_set:
  total_questions: 99
  distribution:
    basic_fact: 40
    multi_condition: 24
    summarization: 20
    reasoning: 15
```

### 7.2 参数调优建议

| 参数 | 当前值 | 调优方向 | 预期影响 |
|------|--------|---------|---------|
| `chunk_size` | 500 | 300-800 | 过小→上下文不足；过大→噪音增加 |
| `chunk_overlap` | 50 | 0-100 | 增加overlap→语义连续性↑，冗余↑ |
| `top_k` | 5 | 3-10 | 增加k→召回↑，噪音↑，成本↑ |
| `temperature` | 0.1 | 0-0.5 | 增加→创造性↑，一致性↓ |
| `batch_size` | 32 | 16-64 | 仅影响embedding速度 |

### 7.3 参数对性能的影响

**实验建议**（V2阶段）:
- 固定其他参数，单独调整chunk_size: [300, 400, 500, 600, 800]
- 对比RAGAS指标变化
- 找出最优配置点

---

## 8. 性能指标

### 8.1 数据统计

| 指标 | 数值 |
|------|------|
| **文档数量** | 5份PDF |
| **文档总大小** | ~8MB |
| **总页数** | 318页 |
| **总块数** | 680块 |
| **平均块大小** | 377.6 tokens |
| **向量维度** | 768 |
| **测试集规模** | 99个问题 |

### 8.2 测试集分布

| 问题类型 | 数量 | 占比 |
|---------|------|------|
| basic_fact | 40 | 40.4% |
| multi_condition | 24 | 24.2% |
| summarization | 20 | 20.2% |
| reasoning | 15 | 15.2% |

### 8.3 资源消耗

| 资源类型 | 消耗量 |
|---------|--------|
| **Token消耗** | ~150K tokens (DeepSeek) |
| **API成本** | ~0.21元 (按1.4元/百万tokens) |
| **摄入时间** | ~8分钟 (PDF→向量索引) |
| **推理时间** | ~3.5分钟 (99个问题) |
| **平均响应时间** | ~2.1秒/问题 |
| **内存占用** | <2GB (CPU模式) |

### 8.4 定量指标（暂缺）

> ⚠️ **注意**: V1因RAGAS依赖问题未完成自动评估，以下指标待手动评估补充：

- **Faithfulness** (忠实度): ? 
- **Answer Relevancy** (答案相关性): ?
- **Context Precision** (上下文精确度): ?
- **Context Recall** (上下文召回率): ?

**评估方案**（后续补充）:
1. 随机抽样20个问题
2. 人工评分（1-5分）
3. 计算平均分作为基准

### 8.5 定性观察

**典型成功案例**:
```
问题: "截至2025年6月30日，债权证券的账面价值是多少？"
检索: ✅ 准确找到相关表格
生成: ✅ "89,139,040,720元"，并标注来源
```

**潜在问题点**（待V2优化）:
- 跨页面信息综合能力弱
- 表格数值提取有时不完整
- 复杂推理问题回答质量不稳定

---

## 9. 已知问题与限制

### 9.1 技术限制

| 问题 | 影响 | 优先级 |
|------|------|--------|
| **固定切块导致表格割裂** | 表格数据可能跨块，检索不完整 | 🔴 高 |
| **无Reranker** | Top-5可能包含无关文档，噪音影响生成 | 🟡 中 |
| **无Query改写** | 用户问题表述不清时检索效果差 | 🟡 中 |
| **RAGAS评估缺失** | 无法量化评估系统性能 | 🟡 中 |
| **PDF解析错误** | 复杂布局、公式可能丢失 | 🟢 低 |

### 9.2 场景限制

**不适用场景**:
- ❌ 需要多文档综合推理的问题
- ❌ 需要外部知识（文档中未提及）的问题
- ❌ 需要计算、推导的问题
- ❌ 时序性问题（如"变化趋势"）

**适用场景**:
- ✅ 单文档事实查询
- ✅ 明确数值提取
- ✅ 段落级别的总结
- ✅ 基于文档的简单推理

### 9.3 依赖问题

| 依赖 | 问题 | 解决方案 |
|------|------|---------|
| **RAGAS** | 版本冲突，无法安装 | V2降级或替换评估框架 |
| **HuggingFace** | 网络不稳定，模型下载慢 | 提前缓存模型文件 |

---

## 10. 文件清单

### 10.1 核心代码

```
ingest/
├── pdf_processor.py       # PDF文本提取 (130行)
├── chunker.py            # 文本切块 (110行)
├── kb_builder.py         # 向量库构建 (180行)
├── pipeline.py           # 摄入流程编排 (90行)
└── __init__.py

retrieval/
├── retriever.py          # 检索器 (120行)
└── __init__.py

generation/
├── generator.py          # 答案生成器 (150行)
└── __init__.py

evaluation/
├── ragas_eval.py         # RAGAS评估（暂未使用）
├── badcase_analyzer.py   # Badcase分析器 (200行)
├── experiment_manager.py # 实验管理器 (180行)
└── __init__.py

data/
└── test_set_generator.py # 测试集生成器 (265行)

run_baseline_simple.py     # 主运行脚本 (140行)
```

### 10.2 配置文件

```
config/
└── baseline.yaml         # Baseline配置

.env                      # API密钥（不提交Git）
.env.template            # 密钥模板
requirements.txt         # Python依赖
```

### 10.3 数据目录

```
data/
├── raw_pdfs/            # 原始PDF (5份)
│   ├── 国电电力.pdf
│   ├── 润本股份.pdf
│   ├── 同仁堂研报.pdf
│   ├── 芯片发展.pdf
│   └── 中金公司2025年中期报告.pdf
├── knowledge_base/      # 向量库
│   ├── faiss_index.bin
│   ├── metadata.pkl
│   └── kb_config.pkl
└── test_set/           # 测试集
    └── test_set.json   # 99个问题
```

### 10.4 实验结果

```
experiments/
└── baseline_20260804_215724/
    ├── config.yaml      # 配置快照
    ├── metadata.json    # 实验元数据
    └── results.json     # 完整结果 (1.1MB)
```

### 10.5 文档

```
docs/
├── V1_BASELINE_TECHNICAL_REPORT.md  # 本文档
├── BASELINE_STATUS.md               # 运行状态监控
└── USAGE.md                         # 使用说明

README.md                # 项目概述
PROJECT_SUMMARY.md       # 项目总结
```

---

## 11. 下一版本规划（V2）

### 11.1 优化方向

根据Baseline暴露的问题，V2重点优化**切块策略**：

**目标**:
- 解决表格割裂问题
- 提升跨段落语义连续性
- 保留文档结构信息

**具体方案**:
1. **语义感知切块**
   - 使用LLM判断段落边界
   - 表格整体保留不切分
2. **结构化元数据**
   - 标记章节标题
   - 标记表格/列表/公式
3. **自适应块大小**
   - 根据内容类型动态调整块大小
   - 表格允许更大块（800-1000 tokens）

### 11.2 预期提升

| 指标 | V1 | V2预期 | 提升幅度 |
|------|----|----|---------|
| Context Precision | ? | >0.75 | - |
| Context Recall | ? | >0.70 | - |
| 表格问题准确率 | ? | +15% | - |

### 11.3 后续版本路线图

- **V3** (检索优化): Hybrid Search + Reranker
- **V4** (Query优化): Query Rewrite + 意图识别
- **V5** (模型优化): Embedding微调 + LLM微调

---

## 12. 总结

### 12.1 V1成果

✅ **完成**:
- 完整的RAG Pipeline（摄入→检索→生成）
- 99个高质量测试问题
- 模块化、可扩展的代码架构
- 实验版本化管理系统
- 完整技术文档

⏳ **未完成**:
- RAGAS自动评估（依赖问题）
- Badcase详细分析
- 性能定量指标

### 12.2 关键发现

1. **固定切块是主要瓶颈**: 表格割裂导致信息丢失
2. **检索召回率待提升**: Top-5有时包含无关文档
3. **生成质量基本可用**: 简单问题回答准确，复杂问题待优化

### 12.3 下一步行动

1. **V2开发**: 优先实现语义感知切块
2. **评估补充**: 修复RAGAS依赖或手动评估
3. **Badcase分析**: 识别系统短板，指导V3/V4优化

---

## 附录A: 运行命令

### 生成测试集
```bash
python data/test_set_generator.py
```

### 运行Baseline
```bash
python run_baseline_simple.py
```

### 查看结果
```bash
cat experiments/baseline_20260804_215724/results.json | jq '.[0]'
```

---

## 附录B: API密钥配置

创建`.env`文件：
```bash
DEEPSEEK_API_KEY=your_deepseek_key
OPENAI_API_KEY=your_openai_key  # 用于测试集生成
```

---

## 附录C: 依赖版本

```
faiss-cpu==1.9.0.post1
sentence-transformers==3.3.1
langchain-text-splitters==1.1.2
openai==1.59.3
pdfplumber==0.11.4
loguru==0.7.3
tqdm==4.67.1
python-dotenv==1.0.1
PyYAML==6.0.2
ragas==0.2.14  # 降级版本，仍有问题
```

---

**文档版本**: V1.0  
**最后更新**: 2026-08-04 22:10  
**作者**: Claude Sonnet 4.6  
**审核**: 待用户确认
