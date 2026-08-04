"""Evaluation package for RAG assessment"""

# 延迟导入RAGAS以避免依赖问题
# from .ragas_eval import RAGASEvaluator, HumanEvaluator
from .badcase_analyzer import BadcaseAnalyzer, ERROR_TYPE_DESCRIPTIONS

__all__ = [
    # 'RAGASEvaluator',
    # 'HumanEvaluator',
    'BadcaseAnalyzer',
    'ERROR_TYPE_DESCRIPTIONS'
]
