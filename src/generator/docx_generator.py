# src/generator/docx_generator.py
# Word 文档生成器：将翻译后的 JSON 重建为 .docx 文件
# 负责人：同学C
# 功能：
#   1. 还原段落样式（字体、字号、颜色、粗体、缩进等）
#   2. 还原表格
#   3. 插入图片

import os
import tempfile
from io import BytesIO
from docx import Document
from docx.shared import Inches, Pt
from src.style_utils import apply_paragraph_style, apply_run_style
from utils import log


def generate_docx(elements, original_filename):
    """
    从 elements 数组生成 Word 文档
    参数：
        elements: 翻译后的元素数组
        original_filename: 原始文件名
    返回：
        (file_bytes, new_filename)
    """
    doc = Document()

    for elem in elements:
        elem_type = elem.get("type")

        # ---------- 1. 段落 ----------
        if elem_type == "paragraph":
            content = elem.get("content", "")
            style_dict = elem.get("style", {})

            para = doc.add_paragraph()
            run = para.add_run(content)

            # 应用样式（Run级 + 段落级）
            apply_run_style(run, style_dict)
            apply_paragraph_style(para, style_dict)

        # ---------- 2. 表格 ----------
        elif elem_type == "table":
            rows = elem.get("rows", 0)
            cols = elem.get("cols", 0)
            content = elem.get("content", [])

            if rows == 0 or cols == 0:
                log(f"跳过空表格：{elem.get('id', 'unknown')}", "WARNING")
                continue

            table = doc.add_table(rows=rows, cols=cols)
            table.style = 'Table Grid'  # 添加边框

            for i, row_data in enumerate(content):
                for j, cell_text in enumerate(row_data):
                    if i < rows and j < cols:
                        table.cell(i, j).text = cell_text

        # ---------- 3. 图片 ----------
        elif elem_type == "image_placeholder":
            image_data = elem.get("image_data")

            if image_data:
                try:
                    width = elem.get("width", 2)    # 默认宽度 2 英寸
                    height = elem.get("height", 2)  # 默认高度 2 英寸
                    doc.add_picture(BytesIO(image_data), width=Inches(width), height=Inches(height))
                except Exception as e:
                    doc.add_paragraph(f"[图片插入失败：{e}]")
                    log(f"图片插入失败：{e}", "WARNING")
            else:
                doc.add_paragraph("[图片已保留（无数据）]")

        else:
            # 未知类型：忽略
            log(f"未知元素类型：{elem_type}，跳过", "WARNING")

    # ---------- 保存到临时文件 ----------
    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        doc.save(tmp.name)
        tmp.seek(0)
        file_data = tmp.read()
        os.unlink(tmp.name)

    new_filename = f"translated_{original_filename}"
    log(f"Word文档生成完成：{new_filename}")
    return file_data, new_filename