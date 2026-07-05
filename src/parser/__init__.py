# src/parser/__init__.py
# 解析模块入口：对外暴露 parse_document 函数
# 其他模块只需要 from src.parser import parse_document 即可使用

from .document_parser import parse_document

__all__ = ["parse_document"]