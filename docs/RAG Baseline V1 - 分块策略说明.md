# RAG Baseline V1 - 分块策略说明

## 📁 分块文件位置

- **代码文件**: `ingest/chunker.py`
- **数据存储**: `data/knowledge_base/`
  - `metadata.pkl` - 所有chunk的元数据和文本
  - `faiss_index.bin` - FAISS向量索引
  - `kb_config.pkl` - 知识库配置

---

## 🔧 分块策略详解

### 核心参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `chunk_size` | 500 tokens | 每个chunk的最大token数 |
| `chunk_overlap` | 50 tokens | chunk之间的重叠token数（10%重叠率） |
| `encoding` | cl100k_base | 使用tiktoken的OpenAI编码器 |

### 分块算法

使用 **LangChain RecursiveCharacterTextSplitter** 递归字符分割器：

#### 分割优先级（从高到低）

1. `\n\n` - 段落分隔符（双换行）
2. `\n` - 行分隔符（单换行）
3. `。` - 句号（中文句子结束）
4. `；` - 分号（中文句子分隔）
5. `，` - 逗号（中文短语分隔）
6. ` ` - 空格（词语分隔）
7. `""` - 字符级别（最后手段）

**策略说明**：
- 优先保持段落完整性
- 其次保持句子完整性
- 最后保持短语完整性
- 尽量避免在词语中间切分

---

## 📊 分块元数据结构

每个chunk包含以下元数据：

```python
{
    'text': str,                    # chunk文本内容
    'source': str,                  # 来源PDF文件名
    'page': int,                    # 页码
    'chunk_id': str,                # 唯一标识符（格式：文件名_p页码_c序号）
    'chunk_index': int,             # 在当前页面中的chunk序号
    'total_chunks_in_page': int,    # 当前页面的总chunk数
    'token_count': int              # 当前chunk的token数量
}
```

**示例**：
```python
{
    'text': '截至2025年6月30日，对公贷记值投资账户...',
    'source': '2025年半年度报告.pdf',
    'page': 45,
    'chunk_id': '2025年半年度报告.pdf_p45_c2',
    'chunk_index': 2,
    'total_chunks_in_page': 5,
    'token_count': 485
}
```

---

## 🔄 分块处理流程

```
PDF文档 → PDF解析器 → 页面文本 → 文本分块器 → Chunks
                                    ↓
                              向量化（bge-large-zh-v1.5）
                                    ↓
                              存储到FAISS索引
```

### 详细步骤

1. **PDF提取** (`ingest/pdf_processor.py`)
   - 逐页提取文本
   - 保留页码和源文件信息

2. **文本分块** (`ingest/chunker.py`)
   - 按500 token切分
   - 50 token重叠
   - 保留元数据

3. **向量化** (`rag/embedder.py`)
   - 使用`BAAI/bge-large-zh-v1.5`模型
   - 生成1024维向量

4. **索引构建** (`rag/vector_store.py`)
   - 使用FAISS构建向量索引
   - 支持高效相似度搜索

---

## 📈 分块统计信息

根据实际处理结果：

- **总页面数**: 取决于PDF文档数量
- **总chunk数**: 根据文本长度动态生成
- **平均chunk大小**: ~450-500 tokens
- **chunk重叠率**: 10% (50/500)

**统计示例**（来自实际运行日志）：
```
Created 1247 chunks from 156 pages
Average chunk size: 478.3 tokens
```

---

## ⚠️ 当前分块策略的局限性

### 已知问题

1. **表格割裂问题**
   - 表格内容可能被切分到多个chunk
   - 影响表格数据的完整性理解
   - **评估结果影响**: Context Precision/Recall偏低（~60%）

2. **跨页内容断裂**
   - 页面边界处的内容可能被强制切分
   - 缺少跨页面的上下文连续性

3. **固定chunk_size限制**
   - 对于短段落可能造成过度分割
   - 对于长段落可能截断语义单元

### 改进方向（V2计划）

1. **智能表格识别**
   - 检测表格结构
   - 保持表格完整性
   - 或提取表格为结构化数据

2. **语义感知分块**
   - 基于语义边界切分
   - 动态调整chunk大小
   - 保持主题完整性

3. **层次化分块**
   - 大chunk（段落级）+ 小chunk（句子级）
   - 支持多粒度检索

---

## 🔍 如何查看分块数据

### 方法1: 使用Python读取

```python
import pickle

# 读取metadata
with open('data/knowledge_base/metadata.pkl', 'rb') as f:
    chunks = pickle.load(f)

# 查看第一个chunk
print(chunks[0])

# 统计信息
print(f"Total chunks: {len(chunks)}")
print(f"Avg token count: {sum(c['token_count'] for c in chunks) / len(chunks):.1f}")
```

### 方法2: 使用分块工具

```python
from ingest.chunker import TextChunker

# 初始化分块器
chunker = TextChunker(chunk_size=500, chunk_overlap=50)

# 查看配置
print(f"Chunk size: {chunker.chunk_size}")
print(f"Overlap: {chunker.chunk_overlap}")
```

---

## 📝 总结

**V1 Baseline分块策略特点**：
- ✅ 简单稳定，易于实现
- ✅ token级别精确控制
- ✅ 重叠机制保证上下文连续性
- ⚠️ 对表格和结构化内容处理不佳
- ⚠️ 缺少语义感知能力

**评估结果关联**：
- Context Precision: 0.6036 - 受分块质量影响
- Context Recall: 0.6090 - 受分块完整性影响
- 这两个指标是V2优化的重点

**下一步**：在V2中实现智能分块，提升检索质量和上下文完整性。
