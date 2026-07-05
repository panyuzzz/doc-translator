# src/parser/document_parser.py
# 文档解析路由入口：根据文件类型调用对应的解析器
# 这是一个"路由"文件，不直接处理解析逻辑，只做分发

from .word_parser import parse_docx
from .pdf_parser import parse_pdf
from errors import ParseError, get_error_message


def parse_document(file_bytes, file_type):
    """
    文档解析主入口
    参数：
        file_bytes: 文件的二进制数据
        file_type: "docx" 或 "pdf"
    返回：
        {"elements": [...]}  统一格式的JSON结构
    抛出：
        ParseError: 不支持的文件类型或解析失败
    """
    if file_type == "docx":
        return parse_docx(file_bytes)
    elif file_type == "pdf":
        return parse_pdf(file_bytes)
    else:
        raise ParseError(get_error_message("unsupported_format"))