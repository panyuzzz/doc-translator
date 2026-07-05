# src/parser/word_parser.py
# Word 文档解析器：提取段落、表格、样式、图片
# 使用 python-docx 库
# 负责人：同学C

import os
import tempfile
from docx import Document
from src.style_utils import extract_paragraph_style, extract_run_style
from utils import log
from errors import ParseError, get_error_message


def parse_docx(file_bytes):
    """
    解析 Word (.docx) 文件
    参数：
        file_bytes: 文件的二进制数据
    返回：
        {"elements": [...]} 包含所有段落、表格、图片的统一格式
    抛出：
        ParseError: 解析失败
    """
    elements = []

    # 将字节数据写入临时文件（python-docx 需要文件路径）
    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        doc = Document(tmp_path)
        elem_id = 0

        # ---------- 1. 提取段落 ----------
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                # 提取段落级样式（对齐、缩进、行距等）
                para_style = extract_paragraph_style(para)

                # 提取 Run 级样式（字体、字号、颜色、粗体等）
                # 如果一个段落有多个 Run，取第一个的样式（简化处理）
                run_style = {}
                if para.runs:
                    run_style = extract_run_style(para.runs[0])

                # 合并样式（段落级 + Run 级）
                combined_style = {**para_style, **run_style}

                elements.append({
                    "id": f"p_{elem_id}",
                    "type": "paragraph",
                    "content": text,
                    "style": combined_style
                })
                elem_id += 1

        # ---------- 2. 提取表格 ----------
        for table in doc.tables:
            if len(table.rows) == 0:
                continue

            rows_data = []
            for row in table.rows:
                # 提取每个单元格的文本
                rows_data.append([cell.text.strip() for cell in row.cells])

            elements.append({
                "id": f"t_{elem_id}",
                "type": "table",
                "rows": len(table.rows),
                "cols": len(table.rows[0].cells) if table.rows else 0,
                "content": rows_data,
                "style": {"has_header": True}  # 默认第一行为表头
            })
            elem_id += 1

        # ---------- 3. 提取图片（内联图片） ----------
        # 注意：这里只处理内联图片（inline shapes）
        # 浮动图片（floating shapes）较复杂，暂不处理
        for shape in doc.inline_shapes:
            if shape.type == 3:  # 图片类型
                try:
                    # 获取图片的二进制数据
                    # 通过 blip 引用获取图片数据
                    blip_id = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
                    image_part = doc.part.related_parts[blip_id]
                    image_data = image_part.blob
                except Exception:
                    image_data = None
                    log(f"图片 {elem_id} 数据提取失败", "WARNING")

                elements.append({
                    "id": f"img_{elem_id}",
                    "type": "image_placeholder",
                    "position": "paragraph",
                    "image_data": image_data,  # 二进制数据，生成时使用
                    "width": shape.width.inches if shape.width else None,
                    "height": shape.height.inches if shape.height else None,
                    "note": "图片已保留"
                })
                elem_id += 1

        log(f"Word解析完成：共 {len(elements)} 个元素")
        return {"elements": elements}

    except Exception as e:
        log(f"解析Word失败：{e}", "ERROR")
        raise ParseError(f"{get_error_message('parse_failed')}（Word：{str(e)}）")
    finally:
        # 清理临时文件
        os.unlink(tmp_path)