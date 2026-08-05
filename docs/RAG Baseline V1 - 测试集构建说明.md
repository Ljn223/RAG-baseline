# RAG Baseline V1 - 测试集构建说明

## 📁 测试集文件位置

- **生成代码**: `data/test_set_generator.py`
- **配置文件**: `config/baseline.yaml`
- **测试集数据**: `data/test_set/test_set.json`
- **评估结果**: `experiments/baseline_20260804_215724/results.json`

---

## 📊 测试集概况

### 基本统计

| 指标 | 数值 |
|------|------|
| **总题数** | 99题 |
| **数据源** | 金融PDF文档（半年度报告等） |
| **生成模型** | DeepSeek-Chat |
| **生成时间** | 2025年8月4日 |

### 题型分布

| 题型 | 数量 | 占比 | 说明 |
|------|------|------|------|
| **基础事实查询** (basic_fact) | 40题 | 40.4% | 直接事实查询，答案可从文档中直接提取 |
| **多条件查询** (multi_condition) | 24题 | 24.2% | 需要综合多处信息才能回答 |
| **文档总结** (summarization) | 20题 | 20.2% | 需要归纳总结文档内容 |
| **推理分析** (reasoning) | 15题 | 15.2% | 需要基于文档信息进行推理 |

---

## 🔧 测试集生成流程

### 1. 文档准备

```
原始PDF文档 (data/raw_pdfs/)
    ↓
PDF解析 (PDFPlumber)
    ↓
页面文本提取
```

- 使用 `PDFProcessor` 提取PDF文本
- 保留页码和源文件信息
- 筛选有效页面（文本长度>100字符）

### 2. 问题生成

```
选择页面
    ↓
根据题型构造prompt
    ↓
调用DeepSeek API生成
    ↓
解析JSON响应
    ↓
添加元数据
```

**生成参数**：
- **模型**: deepseek-chat
- **Temperature**: 0.7（保证多样性）
- **Max tokens**: 1500

### 3. 题型定义与Prompt

#### 基础事实查询 (basic_fact)

**目标**: 测试RAG系统的基础检索能力

**Prompt模板**:
```
基于以下金融文档内容，生成N个基础事实查询问题。
这些问题应该能从文档中直接找到明确答案，如：时间、名称、数字、具体规定等。

文档内容：
{text}

请以JSON格式输出，包含question（问题）和answer（答案）字段。
```

**示例题目**:
- 截至2025年6月30日，对公贷记值投资账户变动计入其他综合收益的金融工具中，债权证券的账面价值是多少？
- 答案：89,139,040,720.00元

#### 多条件查询 (multi_condition)

**目标**: 测试RAG系统的多信息综合能力

**Prompt模板**:
```
基于以下金融文档内容，生成N个多条件查询问题。
这些问题需要综合文档中多处信息才能回答，如：对比、筛选、条件组合等。

文档内容：
{text}
```

**特点**:
- 需要检索多个相关chunk
- 需要信息综合和对比
- 考察context precision

#### 文档总结 (summarization)

**目标**: 测试RAG系统的总结归纳能力

**Prompt模板**:
```
基于以下金融文档内容，生成N个文档总结类问题。
这些问题要求对内容进行归纳总结，如：核心观点、主要内容、关键发现等。

文档内容：
{text}
```

**特点**:
- 需要理解全局信息
- 需要归纳提炼能力
- 考察answer relevancy

#### 推理分析 (reasoning)

**目标**: 测试RAG系统的推理能力

**Prompt模板**:
```
基于以下金融文档内容，生成N个推理分析类问题。
这些问题需要基于文档信息进行推理和分析，如：趋势判断、影响分析、原因推测等。

文档内容：
{text}
```

**特点**:
- 需要基于事实推理
- 考察LLM的分析能力
- 难度最高

---

## 📋 测试集数据格式

### JSON结构

每个测试问题包含以下字段：

```json
{
  "question": "问题文本",
  "ground_truth": "标准答案",
  "source": "来源PDF文件名",
  "page": 页码,
  "reference_context": "原始上下文文本",
  "question_type": "题型标签"
}
```

### 字段说明

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `question` | string | 问题文本 | "截至2025年6月30日..." |
| `ground_truth` | string | 标准答案（用于评估） | "89,139,040,720.00元" |
| `source` | string | 来源文档 | "2025年半年度报告.pdf" |
| `page` | int | 页码 | 45 |
| `reference_context` | string | 生成问题时的原始文本 | "...完整的页面文本..." |
| `question_type` | string | 题型分类 | "basic_fact" |

---

## 🔍 质量控制

### 生成质量保证

1. **文本长度过滤**
   - 跳过文本长度<100字符的页面
   - 确保问题有足够上下文

2. **JSON格式验证**
   - 自动解析markdown代码块
   - 处理格式错误，失败则跳过

3. **问题去重**
   - 基于页面随机采样
   - 避免重复生成相同问题

4. **人工抽查**
   - 建议对生成结果进行抽查
   - 确保问题质量和答案准确性

### 已知限制

1. **答案质量依赖生成模型**
   - ground_truth由DeepSeek生成
   - 可能存在不准确情况
   - 影响context_recall评估

2. **题型分布不完全均衡**
   - 基础事实题占比最高（40%）
   - 推理题相对较少（15%）
   - 反映了文档特性

3. **上下文局限性**
   - 仅基于单页面生成
   - 可能缺少跨页面问题
   - 影响测试覆盖度

---

## 🚀 如何使用测试集

### 生成新测试集

```bash
cd data
python test_set_generator.py
```

或在Python中：

```python
from data.test_set_generator import TestSetGenerator

generator = TestSetGenerator()
test_set = generator.generate_test_set(
    pdf_dir='data/raw_pdfs',
    distribution={
        'basic_fact': 40,
        'multi_condition': 24,
        'summarization': 20,
        'reasoning': 15
    },
    output_path='data/test_set/test_set.json'
)
```

### 加载测试集

```python
import json

with open('data/test_set/test_set.json', 'r', encoding='utf-8') as f:
    test_set = json.load(f)

print(f"Total questions: {len(test_set)}")

# 按题型筛选
basic_questions = [q for q in test_set if q['question_type'] == 'basic_fact']
```

### 运行评估

```bash
# 使用测试集评估RAG系统
python rag/run_rag.py --test-set data/test_set/test_set.json --output results.json

# 使用RAGAS评估
python evaluation/ragas_eval_v2.py --results results.json
```

---

## 📈 评估结果分析

根据V1 Baseline评估：

### 各题型表现（推测）

| 题型 | 难度 | 预期表现 |
|------|------|----------|
| basic_fact | ⭐ 简单 | 最好（单点检索） |
| multi_condition | ⭐⭐ 中等 | 中等（多点综合） |
| summarization | ⭐⭐⭐ 中等 | 中等（需要总结能力） |
| reasoning | ⭐⭐⭐⭐ 困难 | 相对较差（需要推理） |

**总体表现**（V1 Baseline）：
- Faithfulness: 0.8264 - 优秀
- Answer Relevancy: 0.5561 - 中等
- Context Precision: 0.6036 - 中等
- Context Recall: 0.6090 - 中等

---

## 🔄 测试集迭代计划

### V2改进方向

1. **增加跨页面问题**
   - 测试长上下文理解
   - 评估跨chunk检索能力

2. **平衡题型分布**
   - 增加推理题比例
   - 添加更多多条件查询

3. **提升答案质量**
   - 人工审核ground_truth
   - 或使用更强模型生成

4. **添加难度标注**
   - 标记题目难度等级
   - 支持分层评估

5. **领域特定测试**
   - 针对金融术语
   - 针对表格数据
   - 针对计算问题

---

## 📝 总结

**V1测试集特点**：
- ✅ 自动生成，效率高
- ✅ 题型多样，覆盖全面
- ✅ 包含元数据，便于分析
- ⚠️ ground_truth质量依赖生成模型
- ⚠️ 缺少人工审核环节
- ⚠️ 单页面生成，缺少跨页面问题

**测试集作用**：
1. 提供统一的评估基准
2. 支持不同版本对比
3. 识别系统弱点
4. 指导优化方向

**下一步**：在V2中改进测试集质量，添加更多边界case和难题。
