# src/translator/__init__.py
# 翻译模块入口：对外暴露翻译相关函数
# 其他模块只需要 from src.translator import translate_elements 即可使用

from .core import translate_elements
from .language import detect_language, detect_domain
from .term_manager import load_term_dict, save_term_dict

__all__ = [
    "translate_elements",
    "detect_language",
    "detect_domain",
    "load_term_dict",
    "save_term_dict",
]