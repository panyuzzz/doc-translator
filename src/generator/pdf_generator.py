# src/generator/pdf_generator.py
# PDF 文档生成器：将翻译后的 JSON 重建为 .pdf 文件
# 功能：
#   1. 还原基本样式（字体、字号、对齐）
#   2. 还原表格（带边框）
#   3. 插入图片
#   4. 尽量保持段落不分页（KeepTogether）

import os
import tempfile
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    KeepTogether
)
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
from utils import log


def register_chinese_font():
    """
    尝试注册中文字体，返回可用字体名称
    如果注册失败，返回 'Helvetica'（可能无法显示中文）
    支持 Windows / Mac / Linux 常见字体路径
    """
    font_paths = [
        # Windows
        'C:/Windows/Fonts/simsun.ttc',
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/msyh.ttc',
        # Mac
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/PingFang.ttc',
        # Linux
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
    ]

    for path in font_paths:
        if os.path.exists(path):
            try:
                base_name = os.path.splitext(os.path.basename(path))[0]
                pdfmetrics.registerFont(TTFont(base_name, path))
                log(f"成功注册字体：{base_name}")
                return base_name
            except Exception as e:
                log(f"注册字体失败 {path}：{e}", "WARNING")
                continue

    log("未找到中文字体，将使用默认字体（可能无法显示中文）", "WARNING")
    return 'Helvetica'


def generate_pdf(elements, original_filename):
    """
    从 elements 数组生成 PDF 文档
    参数：
        elements: 翻译后的元素数组
        original_filename: 原始文件名
    返回：
        (file_bytes, new_filename)
    """
    # ---------- 1. 创建临时PDF文件 ----------
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        pdf_path = tmp.name

    # ---------- 2. 创建PDF文档对象 ----------
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )
    story = []  # 内容流

    # ---------- 3. 注册字体 ----------
    font_name = register_chinese_font()
    styles = getSampleStyleSheet()

    # ---------- 4. 定义样式 ----------
    # 正文样式
    normal_style = ParagraphStyle(
        'NormalCN',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=12,
        leading=14,
        alignment=0  # 0=左对齐
    )

    # 标题样式（用于短句、无标点的段落）
    heading_style = ParagraphStyle(
        'HeadingCN',
        parent=styles['Heading2'],
        fontName=font_name,
        fontSize=14,
        leading=16,
        alignment=0
    )

    # 表格单元格样式
    cell_style = ParagraphStyle(
        'CellCN',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=10,
        leading=12,
        alignment=1  # 1=居中
    )

    # ---------- 5. 遍历元素添加到 story ----------
    for elem in elements:
        elem_type = elem.get("type")
        content = elem.get("content", "")

        # ---- 5a. 段落 ----
        if elem_type == "paragraph":
            if content.strip():
                # 转义特殊字符（reportlab 要求）
                safe_text = content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

                # 简单判断是否为标题（长度<20且没有句号）
                is_heading = len(content) < 20 and '。' not in content and '，' not in content

                p = Paragraph(safe_text, heading_style if is_heading else normal_style)
                story.append(KeepTogether(p))  # 尽量保持段落不分页
                story.append(Spacer(1, 0.15*cm))

        # ---- 5b. 表格 ----
        elif elem_type == "table":
            table_data = content
            if not table_data:
                continue

            # 将单元格文本转为 Paragraph（支持换行）
            table_paragraphs = []
            for row in table_data:
                new_row = []
                for cell in row:
                    safe_cell = cell.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    new_row.append(Paragraph(safe_cell, cell_style))
                table_paragraphs.append(new_row)

            # 创建表格
            t = Table(table_paragraphs, colWidths=None, rowHeights=None)
            t.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),  # 表头灰色背景
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('PADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(KeepTogether(t))  # 尽量保持表格不分页
            story.append(Spacer(1, 0.5*cm))

        # ---- 5c. 图片 ----
        elif elem_type == "image_placeholder":
            img_path = elem.get("image_path")

            if img_path and os.path.exists(img_path):
                try:
                    # 用 PIL 获取图片尺寸
                    with PILImage.open(img_path) as pil_img:
                        img_width, img_height = pil_img.size

                    # 限制图片最大宽度为 400 pt（约 5.5 英寸）
                    max_width = 400
                    if img_width > max_width:
                        ratio = max_width / img_width
                        img_width = max_width
                        img_height = img_height * ratio

                    # 插入图片
                    story.append(Image(img_path, width=img_width, height=img_height))
                    story.append(Spacer(1, 0.2*cm))

                except Exception as e:
                    story.append(Paragraph(f"[图片插入失败：{e}]", normal_style))
                    log(f"PDF图片插入失败：{e}", "WARNING")
            else:
                story.append(Paragraph("[图片已保留（文件丢失）]", normal_style))

        else:
            log(f"未知元素类型：{elem_type}，跳过", "WARNING")

    # ---------- 6. 构建PDF ----------
    doc.build(story)

    # ---------- 7. 读取二进制数据并清理 ----------
    with open(pdf_path, "rb") as f:
        file_data = f.read()
    os.unlink(pdf_path)

    # ---------- 8. 生成新文件名 ----------
    base_name = os.path.splitext(original_filename)[0]
    new_filename = f"translated_{base_name}.pdf"

    log(f"PDF文档生成完成：{new_filename}")
    return file_data, new_filename