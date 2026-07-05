# src/style_utils.py
# 样式工具：提供 docx 样式与 JSON 样式之间的双向转换
# 负责：
#   1. 从 python-docx 对象提取样式 → JSON字典
#   2. 将 JSON 样式字典应用到 python-docx 对象
# 这样解析和生成模块可以共用一套样式逻辑

import re
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def extract_paragraph_style(paragraph):
    """
    从 docx 段落提取段落级样式
    参数：
        paragraph: docx 段落对象
    返回：
        样式字典，包含对齐、缩进、行距等
    """
    style_dict = {"alignment": "left"}  # 默认左对齐

    # 1. 对齐方式
    if paragraph.alignment is not None:
        align_map = {
            WD_ALIGN_PARAGRAPH.LEFT: "left",
            WD_ALIGN_PARAGRAPH.CENTER: "center",
            WD_ALIGN_PARAGRAPH.RIGHT: "right",
            WD_ALIGN_PARAGRAPH.JUSTIFY: "justify"
        }
        style_dict["alignment"] = align_map.get(paragraph.alignment, "left")

    # 2. 缩进和行距
    fmt = paragraph.paragraph_format
    if fmt.left_indent:
        style_dict["left_indent"] = fmt.left_indent.pt
    if fmt.right_indent:
        style_dict["right_indent"] = fmt.right_indent.pt
    if fmt.first_line_indent:
        style_dict["first_line_indent"] = fmt.first_line_indent.pt
    if fmt.line_spacing:
        style_dict["line_spacing"] = fmt.line_spacing
    if fmt.space_before:
        style_dict["space_before"] = fmt.space_before.pt
    if fmt.space_after:
        style_dict["space_after"] = fmt.space_after.pt

    return style_dict


def extract_run_style(run):
    """
    从 docx Run 提取字符级样式
    参数：
        run: docx Run 对象
    返回：
        样式字典，包含字体、字号、粗体、斜体、颜色等
    """
    style_dict = {}

    if run.font.name:
        style_dict["font_name"] = run.font.name
    if run.font.size:
        style_dict["font_size"] = run.font.size.pt
    if run.font.bold is not None:
        style_dict["bold"] = run.font.bold
    if run.font.italic is not None:
        style_dict["italic"] = run.font.italic
    if run.font.underline is not None:
        style_dict["underline"] = run.font.underline
    if run.font.color and run.font.color.rgb:
        # 颜色格式：如 "RGB(255,0,0)" 或 "#FF0000"
        style_dict["color"] = str(run.font.color.rgb)

    return style_dict


def apply_paragraph_style(paragraph, style_dict):
    """
    将样式字典应用到 docx 段落
    参数：
        paragraph: docx 段落对象
        style_dict: 样式字典
    """
    if not style_dict:
        return

    # 1. 对齐方式
    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY
    }
    if "alignment" in style_dict:
        paragraph.alignment = align_map.get(style_dict["alignment"], WD_ALIGN_PARAGRAPH.LEFT)

    # 2. 缩进和行距
    fmt = paragraph.paragraph_format
    if "left_indent" in style_dict:
        fmt.left_indent = Pt(style_dict["left_indent"])
    if "right_indent" in style_dict:
        fmt.right_indent = Pt(style_dict["right_indent"])
    if "first_line_indent" in style_dict:
        fmt.first_line_indent = Pt(style_dict["first_line_indent"])
    if "line_spacing" in style_dict:
        fmt.line_spacing = style_dict["line_spacing"]
    if "space_before" in style_dict:
        fmt.space_before = Pt(style_dict["space_before"])
    if "space_after" in style_dict:
        fmt.space_after = Pt(style_dict["space_after"])


def apply_run_style(run, style_dict):
    """
    将样式字典应用到 docx Run
    参数：
        run: docx Run 对象
        style_dict: 样式字典
    """
    if not style_dict:
        return

    if "font_name" in style_dict:
        run.font.name = style_dict["font_name"]
    if "font_size" in style_dict:
        run.font.size = Pt(style_dict["font_size"])
    if "bold" in style_dict:
        run.bold = style_dict["bold"]
    if "italic" in style_dict:
        run.italic = style_dict["italic"]
    if "underline" in style_dict:
        run.underline = style_dict["underline"]

    # 颜色处理：支持 "RGB(255,0,0)" 和 "#FF0000" 两种格式
    if "color" in style_dict:
        try:
            color_str = style_dict["color"]
            if color_str.startswith("RGB"):
                rgb = re.findall(r'\d+', color_str)
                if len(rgb) >= 3:
                    run.font.color.rgb = RGBColor(int(rgb[0]), int(rgb[1]), int(rgb[2]))
            else:
                run.font.color.rgb = RGBColor.from_string(color_str)
        except:
            pass  # 颜色解析失败时静默跳过