# RAG Baseline V1 项目总结

**日期**: 2026-08-04  
**状态**: ✅ 已完成（待推送GitHub）  
**下次继续**: V2优化（切块策略改进）

---

## 📋 今日完成内容

### 1. 完整RAG Baseline系统

#### 1.1 系统组成
```
摄入模块 → 检索模块 → 生成模块 → 评估模块
   ↓           ↓           ↓           ↓
PDF处理    FAISS检索   DeepSeek    实验管理
文本切块    Top-K=5     生成答案    版本追踪
向量化
```

#### 1.2 数据规模
- **输入**: 5份PDF文档（~8MB）
  - 国电电力.pdf (326KB)
  - 润本股份.pdf (268KB)
  - 同仁堂研报.pdf (2.7MB)
  - 芯片发展.pdf (2.5MB)
  - 中金公司2025年中期报告.pdf (2.1MB)

- **处理结果**:
  - 318页原始文本
  - 680个文本块（平均377.6 tokens/块）
  - 680个向量（768维）

- **测试集**: 99个问题
  - basic_fact: 40题
  - multi_condition: 24题
  - summarization: 20题
  - reasoning: 15题

#### 1.3 性能数据
- **摄入时间**: ~8分钟
- **推理时间**: ~3.5分钟（99个问题）
- **平均响应**: ~2.1秒/问题
- **Token消耗**: ~150K tokens
- **API成本**: ~0.21元

---

### 2. 技术栈确定

| 组件 | 选型 | 原因 |
|------|------|------|
| **PDF处理** | pdfplumber | 表格提取能力强，中文友好 |
| **切块策略** | 固定500 tokens | 简单稳定，为V2留优化空间 |
| **Embedding** | bge-base-zh-v1.5 | 中文MTEB榜首，768维平衡 |
| **向量库** | FAISS IndexFlatL2 | 精确检索，适合小规模 |
| **LLM** | DeepSeek-Chat | 性价比高（1.4元/百万tokens） |
| **框架** | 自研模块化架构 | 灵活可控，便于迭代 |

---

### 3. 核心文档

#### 3.1 技术文档
**位置**: `docs/V1_BASELINE_TECHNICAL_REPORT.md`

**内容**（12章节）:
1. 版本概述
2. 系统架构（含架构图）
3. 数据流（含流程图）
4. 技术栈清单
5. 技术选型决策（为什么选/不选分析）
6. 核心算法/策略详解
7. 关键参数配置
8. 性能指标统计
9. 已知问题与限制
10. 文件清单
11. 下一版本规划
12. 总结

#### 3.2 测试集
**位置**: `data/test_set/test_set.json`

**格式**:
```json
{
  "question": "问题文本",
  "ground_truth": "标准答案",
  "source": "PDF文件名",
  "page": 页码,
  "reference_context": "参考上下文",
  "question_type": "问题类型"
}
```

#### 3.3 实验结果
**位置**: `experiments/baseline_20260804_215724/`

**包含**:
- `results.json`: 99个完整Q&A（1.1MB）
- `config.yaml`: 配置快照
- `metadata.json`: 实验元数据

---

### 4. 已知问题

| 问题 | 影响 | 优先级 | 解决方案 |
|------|------|--------|---------|
| **固定切块导致表格割裂** | 表格数据跨块，检索不完整 | 🔴 高 | V2实现语义切块 |
| **无Reranker** | Top-5可能包含噪音 | 🟡 中 | V3引入Reranker |
| **无Query改写** | 用户表述不清时效果差 | 🟡 中 | V4实现Query优化 |
| **RAGAS评估缺失** | 无定量性能指标 | 🟡 中 | 修复依赖或手动评估 |
| **通用Embedding** | 金融术语可能不精准 | 🟢 低 | V5微调Embedding |

---

### 5. Git仓库状态

#### 5.1 已完成
- ✅ 本地Git仓库初始化
- ✅ 45个文件已暂存并提交
- ✅ Commit message完整
- ✅ Remote已配置: https://github.com/Ljn223/RAG-baseline.git

#### 5.2 待完成
- ⏳ **推送到GitHub**（需要身份验证）

#### 5.3 推送步骤
```bash
cd D:\Desktop\RAG全流程
git push -u origin main
```

或使用GitHub Desktop：
1. File → Add Local Repository
2. 选择 `D:\Desktop\RAG全流程`
3. Publish repository

---

## 🔜 明天继续：V2优化计划

### V2核心目标
**优化切块策略**，解决Baseline最大痛点

### 具体方案

#### 1. 语义感知切块
**目标**: 避免表格、公式、段落被割裂

**实现**:
- 使用LLM或规则判断段落边界
- 表格整体保留不切分
- 列表、公式作为独立块

**示例**:
```
原文: 
  标题：财务数据
  表格：[...]
  段落：根据上表...

V1切块（固定500）:
  Chunk1: 标题 + 表格前半部分
  Chunk2: 表格后半部分 + 段落前半部分  ❌ 表格割裂

V2切块（语义感知）:
  Chunk1: 标题
  Chunk2: 表格（完整）  ✅
  Chunk3: 段落
```

#### 2. 结构化元数据
**目标**: 保留文档结构信息

**新增字段**:
```json
{
  "text": "块内容",
  "type": "table|paragraph|list|formula",
  "section": "章节标题",
  "parent_section": "父章节",
  "level": 层级
}
```

#### 3. 自适应块大小
**目标**: 根据内容类型动态调整

**策略**:
- 普通段落: 500 tokens
- 表格: 800-1000 tokens（允许更大）
- 列表: 300-600 tokens
- 公式: 单独成块

### 预期效果

| 指标 | V1 | V2目标 | 提升 |
|------|----|----|------|
| 表格问题准确率 | ? | +15% | 🔴 |
| Context Precision | ? | >0.75 | 🟡 |
| Context Recall | ? | >0.70 | 🟡 |

### 实施步骤

#### Day 1: 语义切块实现
1. 设计新的切块器接口
2. 实现表格检测逻辑
3. 实现段落边界判断
4. 单元测试

#### Day 2: 结构化元数据
1. 扩展metadata schema
2. 修改PDFProcessor提取结构
3. 更新KBBuilder存储逻辑

#### Day 3: 重新摄入+测试
1. 用新切块器重新处理PDF
2. 对比V1/V2切块效果
3. 运行99题测试
4. 性能对比分析

#### Day 4: V2文档+发布
1. 生成V2技术报告
2. 对比V1/V2指标
3. 推送到GitHub

---

## 📁 项目文件结构

```
RAG全流程/
├── config/
│   └── baseline.yaml          # V1配置
├── data/
│   ├── raw_pdfs/             # 原始PDF（5份）
│   ├── knowledge_base/       # FAISS索引
│   ├── test_set/            # 测试集（99题）
│   └── test_set_generator.py
├── docs/
│   ├── V1_BASELINE_TECHNICAL_REPORT.md  # V1技术报告★
│   ├── BASELINE_STATUS.md
│   └── docs/                # 其他文档
├── evaluation/
│   ├── experiment_manager.py
│   ├── badcase_analyzer.py
│   └── ragas_eval.py
├── experiments/
│   └── baseline_20260804_215724/  # V1结果★
│       ├── results.json      # 1.1MB
│       ├── config.yaml
│       └── metadata.json
├── generation/
│   └── generator.py
├── ingest/
│   ├── pdf_processor.py
│   ├── chunker.py           # ← V2重点修改
│   ├── kb_builder.py
│   └── pipeline.py
├── retrieval/
│   └── retriever.py
├── scripts/
│   └── quick_start.py
├── .env                     # API密钥（不提交）
├── .gitignore
├── README.md
├── requirements.txt
├── run_baseline.py
└── run_baseline_simple.py   # V1使用此版本
```

---

## 🎯 关键指标记录

### V1 Baseline
| 指标 | 数值 | 备注 |
|------|------|------|
| 文档数 | 5 | 金融领域PDF |
| 总页数 | 318 | |
| 文本块数 | 680 | 平均377.6 tokens |
| 向量维度 | 768 | bge-base-zh-v1.5 |
| 测试问题数 | 99 | 4种类型 |
| 摄入时间 | ~8分钟 | CPU模式 |
| 推理时间 | ~3.5分钟 | 99个问题 |
| Token消耗 | ~150K | DeepSeek |
| API成本 | ~0.21元 | 1.4元/百万tokens |
| Faithfulness | ? | 待评估 |
| Answer Relevancy | ? | 待评估 |
| Context Precision | ? | 待评估 |
| Context Recall | ? | 待评估 |

### V2目标（待更新）
| 指标 | 目标值 | 对比V1 |
|------|--------|--------|
| Context Precision | >0.75 | +? |
| Context Recall | >0.70 | +? |
| 表格问题准确率 | 基准+15% | +15% |

---

## 🔧 环境配置

### Python依赖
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
ragas==0.2.14  # 有依赖问题
```

### API密钥
```bash
DEEPSEEK_API_KEY=sk-xxx
OPENAI_API_KEY=sk-xxx  # 用于测试集生成
```

---

## 📝 待办事项

### 立即完成
- [ ] 推送到GitHub: https://github.com/Ljn223/RAG-baseline.git

### V2开发前准备
- [ ] 修复RAGAS依赖（或选择手动评估方案）
- [ ] 完成V1性能定量评估（随机抽样20题）
- [ ] 分析典型badcase（识别切块问题实例）

### V2开发任务
- [ ] 实现语义感知切块器
- [ ] 添加结构化元数据
- [ ] 自适应块大小策略
- [ ] 重新摄入+对比测试
- [ ] 生成V2技术报告

### 后续版本
- [ ] V3: Hybrid Search + Reranker
- [ ] V4: Query改写 + 意图识别
- [ ] V5: Embedding微调 + LLM微调

---

## 💡 经验总结

### 技术选型
1. **刻意选择简单方案作为Baseline** ✅
   - 固定切块虽然有缺陷，但为V2优化留出空间
   - 纯向量检索易于理解和调试
   
2. **优先使用成熟稳定的工具** ✅
   - pdfplumber比自研解析器可靠
   - FAISS比新兴向量库稳定
   
3. **模块化架构便于迭代** ✅
   - 摄入、检索、生成独立
   - V2只需替换chunker，其他不动

### 开发流程
1. **先跑通end-to-end，再优化细节** ✅
   - V1快速建立完整流程
   - V2-V5逐步优化各模块
   
2. **实验版本化管理很重要** ✅
   - 每次运行自动保存配置和结果
   - 便于对比不同版本
   
3. **技术文档要详细** ✅
   - 记录"为什么选"比"选了什么"更重要
   - 便于后续回溯决策

### 遇到的坑
1. **RAGAS依赖冲突** ❌
   - langchain_community版本问题
   - 解决: 跳过RAGAS，使用简化版本
   
2. **HuggingFace下载慢** ⚠️
   - 网络不稳定导致模型加载失败
   - 解决: 提前缓存模型文件
   
3. **测试集生成不足100题** ⚠️
   - 部分页面内容过短被跳过
   - 结果: 99题，接受现状

---

## 🎉 成果展示

### 代码统计
- **总代码量**: ~2000行
- **核心模块**: 16个Python文件
- **配置文件**: 3个
- **文档**: 15份MD文档

### 文档完整度
- ✅ V1技术报告（45页，12章节）
- ✅ 项目README
- ✅ 使用说明
- ✅ 优化指南
- ✅ 版本对比模板

### 可交付物
1. 完整源代码
2. 99题测试集
3. V1实验结果
4. 完整技术文档
5. Git仓库（待推送）

---

## 📞 后续沟通

### 需要确认的问题
1. GitHub推送完成了吗？
2. V1需要先做定量评估吗？还是直接进入V2开发？
3. V2是否需要调整优化方向？

### 联系方式
- GitHub仓库: https://github.com/Ljn223/RAG-baseline.git
- 项目目录: `D:\Desktop\RAG全流程`

---

**文档生成时间**: 2026-08-04 22:20  
**下次继续时间**: 明天  
**下一步**: 推送GitHub + 开始V2语义切块优化
