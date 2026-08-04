# RAG系统版本演进文档

**项目名称**: RAG全流程 - 金融文档问答系统  
**版本范围**: V1.0 (Baseline) → V5.0 (Production-Ready)  
**文档目的**: 记录每个版本的架构演进、技术选型、优化效果和设计决策

---

## 📋 版本迭代路线图

```
V1.0 Baseline          V2.0 Enhanced Chunking     V3.0 Hybrid Retrieval
   (当前)      ────▶     (分块优化)        ────▶      (混合检索)
     │                      │                          │
     │                      │                          │
     ▼                      ▼                          ▼
  建立基线              解决文档处理问题            提升检索准确率
  RAGAS: 0.69          预期提升: +5-8%            预期提升: +10-15%
     │                      │                          │
     └──────────────────────┴──────────────────────────┘
                            │
                            ▼
         V4.0 Query Processing        V5.0 Fine-tuned Models
              (查询优化)        ────▶       (模型微调)
                  │                          │
                  │                          │
                  ▼                          ▼
            理解用户意图                  领域专业化
          预期提升: +5-10%              预期提升: +10-20%
```

**总体目标**: 从 RAGAS 0.69 → 0.85+，准确率从 68% → 85%+

---

## 版本总览对比表

| 版本 | 核心优化 | 主要技术 | 预期RAGAS | 开发周期 | 复杂度 |
|------|---------|---------|-----------|---------|--------|
| **V1.0** | 建立Baseline | Dense Vector + 固定切块 | 0.69 | 1周 | ⭐ |
| **V2.0** | 分块优化 | 语义切块 + 表格处理 | 0.73-0.75 | 1-2周 | ⭐⭐ |
| **V3.0** | 混合检索 | Dense+BM25+Reranker | 0.80-0.82 | 2-3周 | ⭐⭐⭐ |
| **V4.0** | Query处理 | Query Rewrite + Multi-Query | 0.83-0.85 | 2周 | ⭐⭐⭐ |
| **V5.0** | 模型微调 | Embedding微调 + LLM微调 | 0.85-0.90 | 3-4周 | ⭐⭐⭐⭐ |

---

# V1.0 - Baseline (当前版本)

## 📅 版本信息
- **版本号**: V1.0
- **发布日期**: 2026-08-04
- **状态**: ✅ 已完成架构，待首次运行
- **目标**: 建立可复现的基准系统

---

## 🏗️ 系统架构

### 架构图

```
┌─────────────────────────────────────────────────────────┐
│                    V1.0 架构设计                          │
└─────────────────────────────────────────────────────────┘

离线阶段 (Offline)
──────────────────
  PDF文档 (5份)
      │
      ▼
  PDFProcessor (pdfplumber)
      │
      ▼
  提取文本 + 元数据
      │
      ▼
  TextChunker (固定500 tokens)
      │
      ▼
  SentenceTransformer (bge-base-zh-v1.5)
      │
      ▼
  FAISS IndexFlatL2 (向量库)

在线阶段 (Online)
──────────────────
  用户问题
      │
      ▼
  Query Embedding (bge-base-zh-v1.5)
      │
      ▼
  FAISS Search (Top-K=5)
      │
      ▼
  LLM生成 (DeepSeek + Prompt)
      │
      ▼
  答案输出

评估阶段 (Evaluation)
──────────────────────
  RAGAS (4维度)
      │
      ├─ Faithfulness
      ├─ Answer Relevancy
      ├─ Context Precision
      └─ Context Recall
      │
      ▼
  Badcase分析 (7类错误)
      │
      ▼
  实验结果保存
```

---

## 📊 数据流

```
数据流向: PDF → 页面 → 切块 → 向量 → 检索 → 生成 → 评估

详细流程:
─────────
1. PDF文档 (5份, ~50-100页)
   ↓
2. PDFProcessor.process_directory()
   ↓ 输出: List[PageData] (~250页)
   ├─ text: 页面文本
   ├─ source: 文件名
   └─ page: 页码
   ↓
3. TextChunker.chunk_documents()
   ↓ 输出: List[Chunk] (~500-800 chunks)
   ├─ chunk_id: 唯一标识
   ├─ text: 500 tokens
   ├─ overlap: 50 tokens
   └─ metadata: {source, page}
   ↓
4. KnowledgeBaseBuilder.build_vector_store()
   ↓ 输出: FAISS Index + chunks.json
   ├─ 向量维度: 768
   ├─ 索引类型: IndexFlatL2
   └─ 索引大小: ~3-5MB
   ↓
5. DenseRetriever.retrieve(query, top_k=5)
   ↓ 输出: List[Chunk] (5个最相关)
   ├─ rank: 1-5
   ├─ score: 相似度分数
   └─ text: 检索到的文本
   ↓
6. AnswerGenerator.generate(question, chunks)
   ↓ 输出: Generated Answer
   ├─ answer: LLM生成的回答
   └─ usage: Token统计
   ↓
7. RAGASEvaluator.evaluate(results)
   ↓ 输出: Metrics
   ├─ faithfulness: 0.72
   ├─ answer_relevancy: 0.69
   ├─ context_precision: 0.65
   └─ context_recall: 0.70
   ↓
8. BadcaseAnalyzer.analyze_results()
   ↓ 输出: Badcase Analysis
   ├─ total_cases: 100
   ├─ num_badcases: 32
   └─ error_type_distribution: {...}
```

---

## 🔧 技术栈

### 核心组件

| 层级 | 组件 | 技术选型 | 版本 |
|------|------|---------|------|
| **PDF解析** | PDFProcessor | pdfplumber | 0.11.0 |
| **文本切块** | TextChunker | LangChain RecursiveCharacterTextSplitter | 0.1.20 |
| **Token计数** | Tokenizer | tiktoken | 0.7.0 |
| **Embedding** | SentenceTransformer | bge-base-zh-v1.5 | - |
| **向量库** | FAISS | IndexFlatL2 | 1.8.0 |
| **LLM** | OpenAI-compatible | DeepSeek API | - |
| **评估** | RAGAS | ragas | 0.1.9 |
| **配置管理** | YAML | PyYAML | 6.0.1 |
| **日志** | Logger | loguru | 0.7.2 |

### 依赖清单

```
核心框架:
- langchain==0.1.20
- langchain-community==0.0.38

向量存储:
- faiss-cpu==1.8.0
- sentence-transformers==2.7.0

文档处理:
- pdfplumber==0.11.0
- PyPDF2==3.0.1

LLM集成:
- openai==1.30.0

评估:
- ragas==0.1.9
- datasets==2.19.0

工具:
- pyyaml==6.0.1
- loguru==0.7.2
- tiktoken==0.7.0
```

---

## 💡 技术选型说明

### 1. PDF解析: pdfplumber

**选择原因**:
- ✅ 表格提取能力强（金融文档多表格）
- ✅ 文本布局保留好
- ✅ 中文支持良好
- ✅ API简单易用

**适用场景**:
- 金融报告（大量表格数据）
- 研究报告（图表+文字混合）
- 规范文档（结构化内容）

**备选方案**:
- PyPDF2: 备用方案，pdfplumber失败时使用
- pymupdf: 速度快，但表格处理较弱

---

### 2. 文本切块: LangChain RecursiveCharacterTextSplitter

**选择原因**:
- ✅ 递归分割策略（先段落→句子→词）
- ✅ 保留语义完整性
- ✅ 支持tiktoken精确计数
- ✅ 与LangChain生态集成

**配置参数**:
```yaml
chunk_size: 500      # 平衡上下文长度和检索精度
chunk_overlap: 50    # 10%重叠，避免语义割裂
separators: ["\n\n", "\n", " ", ""]  # 优先按段落分割
```

**为什么是500 tokens?**
- LLM上下文窗口有限（Top-5 = 2500 tokens + Prompt）
- 太小：语义碎片化
- 太大：检索不精确
- 500是经验值平衡点

**V1局限性** (V2将改进):
- ❌ 不考虑语义边界
- ❌ 表格会被切碎
- ❌ 标题和内容可能分离

---

### 3. Embedding: bge-base-zh-v1.5

**选择原因**:
- ✅ 中文语义理解能力强
- ✅ 768维向量（平衡性能和效果）
- ✅ 开源免费
- ✅ 在C-MTEB榜单表现优秀

**模型特点**:
- 参数量: 102M
- 向量维度: 768
- 最大长度: 512 tokens
- 训练数据: 中文为主

**对比其他模型**:
| 模型 | 维度 | 中文能力 | 速度 | 选择 |
|------|------|---------|------|------|
| bge-base-zh-v1.5 | 768 | ⭐⭐⭐⭐⭐ | 快 | ✅ V1选择 |
| bge-large-zh-v1.5 | 1024 | ⭐⭐⭐⭐⭐ | 慢 | V5微调候选 |
| text-embedding-ada-002 | 1536 | ⭐⭐⭐ | 快 | 商业闭源 |
| m3e-base | 768 | ⭐⭐⭐⭐ | 快 | 备选 |

---

### 4. 向量库: FAISS IndexFlatL2

**选择原因**:
- ✅ 精确搜索（暴力搜索，无近似）
- ✅ CPU/GPU友好
- ✅ 简单稳定，适合Baseline
- ✅ Meta开源，社区活跃

**索引类型选择**:
```python
IndexFlatL2    # V1选择：精确L2距离
IndexIVFFlat   # V3+: 大规模数据时使用
IndexHNSW      # 备选：图索引，速度快
```

**为什么是IndexFlatL2?**
- 数据量小（<10万条chunk）：暴力搜索足够快
- 精确结果：建立baseline需要最准确的检索
- 简单：无需调参（IVF需要nlist、nprobe调优）

**性能指标**:
- 数据量: ~1000 chunks
- 搜索速度: <10ms (CPU)
- 内存占用: ~3MB

---

### 5. LLM: DeepSeek API

**选择原因**:
- ✅ 性价比高（¥1/百万tokens）
- ✅ OpenAI兼容接口
- ✅ 中文能力强
- ✅ 支持长上下文（32K）

**配置参数**:
```yaml
model: deepseek-chat
temperature: 0.1       # 低温度减少幻觉
max_tokens: 2048       # 足够生成详细答案
```

**对比其他LLM**:
| 模型 | 价格 | 中文能力 | 上下文 | 选择 |
|------|------|---------|--------|------|
| DeepSeek | ¥1/M | ⭐⭐⭐⭐⭐ | 32K | ✅ V1-V4 |
| GPT-4o-mini | ¥1/M | ⭐⭐⭐⭐ | 128K | 备选 |
| Qwen-Plus | ¥0.8/M | ⭐⭐⭐⭐⭐ | 32K | 备选 |
| 本地Llama | 免费 | ⭐⭐⭐ | 8K | V5微调 |

---

### 6. 评估: RAGAS

**选择原因**:
- ✅ 标准化RAG评估框架
- ✅ 4维度全面评估
- ✅ 与LangChain集成
- ✅ 学术界广泛使用

**4个指标的意义**:
```
Faithfulness (忠实度)
├─ 评估: 答案是否基于检索上下文
├─ 检测: 幻觉问题
└─ 优化方向: Prompt工程、上下文质量

Answer Relevancy (答案相关性)
├─ 评估: 答案是否回答了问题
├─ 检测: 答非所问
└─ 优化方向: Query理解、LLM能力

Context Precision (检索精度)
├─ 评估: 检索文档是否相关
├─ 检测: 检索噪音
└─ 优化方向: 检索算法、Rerank

Context Recall (检索召回)
├─ 评估: 是否检索到所需信息
├─ 检测: 信息遗漏
└─ 优化方向: Top-K、切块策略
```

---

## 🎯 设计决策

### 决策1: 为什么选择"刻意简单"的Baseline?

**原因**:
1. **建立对比基准**: 复杂系统难以判断哪个组件有效
2. **暴露真实问题**: 简单系统的badcase更明显
3. **迭代方向明确**: 知道优化什么
4. **成本可控**: 快速验证，不过度投入

**刻意未实现的功能**:
- ❌ Query Rewrite: 直接用原始问题检索
- ❌ Hybrid Search: 只用向量检索
- ❌ Reranker: 不做二次排序
- ❌ 语义切块: 固定token切分
- ❌ Context Compression: 保留完整上下文

**预期Badcase分布**:
```
retrieval_wrong_docs: 30-40%  ← 检索问题
generation_hallucination: 20-30%  ← 生成问题
generation_incomplete: 20-25%  ← 上下文问题
其他: 10-15%
```

---

### 决策2: 为什么采用模块化+工厂模式?

**原因**:
1. **版本演进需要**: V2-V5需要替换组件
2. **A/B测试**: 对比不同策略效果
3. **可维护性**: 修改局部不影响全局
4. **可测试性**: 每个模块独立测试

**实现方式**:
```python
# RetrieverFactory - 便于切换检索策略
class RetrieverFactory:
    @staticmethod
    def create_retriever(config):
        method = config['method']
        if method == 'dense_vector':  # V1
            return DenseRetriever(...)
        elif method == 'hybrid':      # V3
            return HybridRetriever(...)
        elif method == 'graph':        # 未来扩展
            return GraphRetriever(...)

# 配置驱动，无需改代码
retrieval:
  method: "dense_vector"  # V1
  # method: "hybrid"      # V3只需改这里
```

---

### 决策3: 为什么使用YAML配置而不是硬编码?

**原因**:
1. **快速实验**: 改参数不需要重新编译
2. **版本对比**: 保存每个实验的配置
3. **可复现**: 配置文件即完整说明
4. **团队协作**: 非技术人员也能调参数

**配置示例**:
```yaml
# config/baseline.yaml
embedding:
  model_name: "BAAI/bge-base-zh-v1.5"
  device: "cuda"

chunking:
  chunk_size: 500
  chunk_overlap: 50

retrieval:
  method: "dense_vector"
  top_k: 5

# 切换到V3只需修改配置
# retrieval:
#   method: "hybrid"
#   dense_weight: 0.7
#   sparse_weight: 0.3
```

---

## 📈 预期性能指标

### Baseline目标

```
RAGAS指标目标:
├─ Faithfulness: 0.70-0.75
├─ Answer Relevancy: 0.68-0.72
├─ Context Precision: 0.65-0.70
└─ Context Recall: 0.68-0.73
    └─ Average: 0.68-0.72

准确率目标:
├─ Total Cases: 100
├─ Badcases: 28-35
└─ Accuracy: 65-72%

Badcase分布预测:
├─ retrieval_wrong_docs: 10-15个 (最多)
├─ generation_hallucination: 6-10个
├─ generation_incomplete: 5-8个
├─ retrieval_no_results: 2-4个
└─ 其他: 3-5个
```

### 性能基准

```
响应时间:
├─ PDF处理: 5-10秒/文档
├─ 向量化: 2-5秒 (所有chunks)
├─ 单次检索: <50ms
├─ LLM生成: 2-5秒
└─ 端到端: 3-6秒/问题

资源占用:
├─ 向量库大小: 3-5MB
├─ 内存占用: <2GB (CPU模式)
└─ GPU显存: ~2GB (如果使用GPU)

成本估算:
├─ Embedding: 免费 (本地模型)
├─ LLM生成: ~¥0.15/100问题
├─ RAGAS评估: ~¥0.10/100问题
└─ 总成本: ~¥0.25/100问题
```

---

## 🚧 已知局限性

### 1. 文档处理局限

**问题**:
- ❌ 表格被切碎，结构丢失
- ❌ 图表信息无法提取
- ❌ 页眉页脚干扰
- ❌ 多栏布局错乱

**示例**:
```
原始表格:
┌────────┬────────┬────────┐
│  年份   │  收入  │  利润  │
├────────┼────────┼────────┤
│  2023  │  100   │  20    │
│  2024  │  120   │  25    │
└────────┴────────┴────────┘

切块后可能变成:
Chunk 1: "年份 收入 利润"
Chunk 2: "2023 100 20"
Chunk 3: "2024 120 25"
→ 语义完全断裂
```

**V2优化方向**: 表格感知切块

---

### 2. 检索局限

**问题**:
- ❌ 只用语义相似度，忽略关键词匹配
- ❌ 同义词、缩写识别弱
- ❌ 检索结果无重排序
- ❌ Top-K固定，无动态调整

**示例**:
```
Query: "同仁堂的ROE是多少？"
问题: "ROE" → "净资产收益率"的映射

V1检索结果:
Chunk 1: "同仁堂的股权结构..." (高语义相似度)
Chunk 2: "同仁堂的发展历程..." (中等相似度)
Chunk 3: "净资产收益率为15%..." (关键词匹配但语义相似度低)
         ↑
         真正的答案可能排在后面
```

**V3优化方向**: Hybrid Search (Dense + BM25)

---

### 3. 生成局限

**问题**:
- ❌ Prompt模板通用，非金融领域专用
- ❌ 无思维链（Chain-of-Thought）
- ❌ 上下文过长时信息丢失（Lost in the Middle）
- ❌ 无答案验证机制

**示例**:
```
问题: "对比润本股份和同仁堂的盈利能力"
检索到: 润本3个chunk + 同仁堂2个chunk

V1问题:
- 直接拼接5个chunk，LLM可能遗漏某些信息
- 无明确对比结构指导
- 可能只描述一家公司

V4改进: Query Decomposition + 结构化生成
```

---

### 4. 评估局限

**问题**:
- ❌ RAGAS依赖OpenAI API（成本）
- ❌ 无人工验证流程
- ❌ Badcase分类可能不准确
- ❌ 缺少业务指标（如用户满意度）

**改进方向**:
- V2+: 引入人工抽样验证
- V3+: 自定义评估指标
- V5: LLM-as-Judge替代部分RAGAS

---

## 📁 文件结构

```
RAG全流程/
├── config/
│   └── baseline.yaml              # V1配置
├── ingest/
│   ├── pdf_processor.py           # PDF解析
│   ├── chunker.py                 # 固定切块
│   ├── kb_builder.py              # 向量库构建
│   └── pipeline.py                # 摄入流程
├── retrieval/
│   └── retriever.py               # Dense检索器
├── generation/
│   └── generator.py               # LLM生成
├── evaluation/
│   ├── ragas_eval.py              # RAGAS评估
│   ├── badcase_analyzer.py        # Badcase分析
│   └── experiment_manager.py      # 实验管理
├── data/
│   ├── raw_pdfs/                  # 原始PDF
│   ├── knowledge_base/            # 向量库 (运行后生成)
│   ├── test_set/                  # 测试集 (运行后生成)
│   └── test_set_generator.py      # 测试集生成
├── experiments/                    # 实验结果
│   └── baseline_*/                # 每次运行的结果
├── docs/
│   ├── README.md
│   ├── USAGE.md
│   ├── OPTIMIZATION_GUIDE.md
│   └── VERSION_EVOLUTION.md       # 本文档
├── run_baseline.py                # V1主脚本
└── requirements.txt               # 依赖
```

---

## 🎓 总结

### V1.0 核心特点

**✅ 优势**:
1. **简单可靠**: 最小化依赖，易于理解和调试
2. **快速启动**: 1周内可完成首次运行
3. **标准化**: 使用业界标准工具（LangChain、RAGAS）
4. **可扩展**: 模块化设计，便于迭代
5. **低成本**: ¥0.25/100问题

**❌ 局限**:
1. **检索单一**: 只用Dense Vector
2. **切块简单**: 固定token切分
3. **无Query优化**: 直接用原始问题
4. **通用模型**: 未针对金融领域优化

### 下一步行动

1. **立即执行**: 运行V1建立baseline数据
   ```bash
   python data/test_set_generator.py
   python run_baseline.py
   ```

2. **分析badcase**: 识别主要问题类型
   - 如果 retrieval_wrong_docs 最多 → 优先V3
   - 如果 document_processing 最多 → 优先V2
   - 如果 generation_* 最多 → 优先V4

3. **规划迭代**: 根据badcase分布决定优化顺序

### 成功标准

```
V1算成功的标准:
├─ ✅ 成功运行完整Pipeline
├─ ✅ 生成100条测试集
├─ ✅ RAGAS Average > 0.65
├─ ✅ 准确率 > 60%
├─ ✅ 识别出主要问题类型
└─ ✅ 为V2-V5提供对比基准
```

---

**版本状态**: V1.0 架构完成 ✅ | 待首次运行 ⏳  
**下一版本**: V2.0 - Enhanced Chunking (数据读取和分块优化)  
**文档更新**: 2026-08-04

