# src/generator/generator.py
# 文档生成路由入口：根据文件类型调用对应的生成器
# 这是一个"路由"文件，不直接处理生成逻辑，只做分发

from utils import log
from .docx_generator import generate_docx
from .pdf_generator import generate_pdf


def generate_document(elements, file_type, original_filename):
    """
    文档生成主入口
    参数：
        elements: 翻译后的元素数组（JSON格式）
        file_type: "docx" 或 "pdf"
        original_filename: 原始文件名（用于生成新文件名）
    返回：
        (file_bytes, new_filename)  文件二进制数据和文件名
    抛出：
        ValueError: 不支持的文件类型
    """
    if file_type == "docx":
        return generate_docx(elements, original_filename)
    elif file_type == "pdf":
        return generate_pdf(elements, original_filename)
    else:
        raise ValueError(f"不支持的文件类型：{file_type}")