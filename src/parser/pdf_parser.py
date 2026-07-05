# src/parser/pdf_parser.py
# PDF 文档解析器：提取文本、表格、图片，支持双栏分页
# 使用 pdfplumber（文本/表格）+ PyMuPDF（图片）
# 负责人：同学C

import os
import tempfile
import pdfplumber
from src.parser.pdf_image_utils import extract_images_from_pdf
from utils import log
from errors import ParseError, get_error_message


def group_text_by_columns(page, threshold_ratio=0.5):
    """
    根据文字块的X坐标，将文本分组到左栏和右栏
    用于处理双栏排版的学术论文
    参数：
        page: pdfplumber 页面对象
        threshold_ratio: 分界比例（默认50%，即页面宽度的一半）
    返回：
        {"left": "左栏合并文本", "right": "右栏合并文本"}
    """
    # 提取页面上的所有文字块及其坐标
    words = page.extract_words(x_tolerance=3, y_tolerance=3)
    if not words:
        return {"left": "", "right": ""}

    page_width = page.width
    mid_x = page_width * threshold_ratio

    left_words = []
    right_words = []

    # 按 Y 坐标排序（从上到下），保证阅读顺序
    words_sorted = sorted(words, key=lambda w: (w['top'], w['x0']))

    for word in words_sorted:
        if word['x0'] < mid_x:
            left_words.append(word['text'])
        else:
            right_words.append(word['text'])

    # 合并为文本
    left_text = " ".join(left_words)
    right_text = " ".join(right_words)

    return {"left": left_text, "right": right_text}


def parse_pdf(file_bytes):
    """
    解析 PDF 文件
    参数：
        file_bytes: 文件的二进制数据
    返回：
        {"elements": [...], "image_dir": 图片目录路径}
    抛出：
        ParseError: 解析失败
    """
    elements = []

    # ---------- 1. 提取图片 ----------
    # 使用 PyMuPDF (fitz) 提取图片，保存到临时目录
    image_output_dir = tempfile.mkdtemp(prefix="pdf_images_")
    images, img_dir = extract_images_from_pdf(file_bytes, image_output_dir)

    for img in images:
        elements.append({
            "id": f"img_{len(elements)}",
            "type": "image_placeholder",
            "position": f"page_{img['page']}",
            "image_path": img["path"],   # 图片文件路径
            "width": img["width"],
            "height": img["height"],
            "note": "图片已保留"
        })

    # ---------- 2. 提取文本和表格（使用 pdfplumber） ----------
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        with pdfplumber.open(tmp_path) as pdf:
            elem_id = len(elements)

            for page_num, page in enumerate(pdf.pages, start=1):
                # ---- 2a. 双栏文本提取 ----
                # 检测页面是否分栏，按左/右分组读取
                columns = group_text_by_columns(page, threshold_ratio=0.5)

                for col_name in ["left", "right"]:
                    text = columns.get(col_name, "")
                    if text.strip():
                        # 按行拆分（保留自然分段）
                        for line in text.split('\n'):
                            line = line.strip()
                            if line:
                                elements.append({
                                    "id": f"p_{elem_id}",
                                    "type": "paragraph",
                                    "content": line,
                                    "style": {
                                        "font_name": "宋体",
                                        "font_size": 12,
                                        "alignment": "left"
                                    },
                                    "page": page_num,
                                    "column": col_name  # 标记属于哪一栏
                                })
                                elem_id += 1

                # ---- 2b. 表格提取 ----
                tables = page.extract_tables()
                for table in tables:
                    if not table:
                        continue

                    rows_data = []
                    for row in table:
                        # 将 None 转为空字符串
                        rows_data.append([str(cell) if cell else "" for cell in row])

                    elements.append({
                        "id": f"t_{elem_id}",
                        "type": "table",
                        "rows": len(rows_data),
                        "cols": len(rows_data[0]) if rows_data else 0,
                        "content": rows_data,
                        "style": {"has_header": True},
                        "page": page_num
                    })
                    elem_id += 1

        log(f"PDF解析完成：共 {len(elements)} 个元素（含 {len(images)} 张图片）")
        return {"elements": elements, "image_dir": img_dir}

    except Exception as e:
        log(f"解析PDF失败：{e}", "ERROR")
        raise ParseError(f"{get_error_message('parse_failed')}（PDF：{str(e)}）")
    finally:
        os.unlink(tmp_path)