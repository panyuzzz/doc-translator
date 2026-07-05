# src/generator/__init__.py
# 生成模块入口：对外暴露 generate_document 函数
# 其他模块只需要 from src.generator import generate_document 即可使用

from .generator import generate_document

__all__ = ["generate_document"]