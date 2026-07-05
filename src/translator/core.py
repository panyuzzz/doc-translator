# src/translator/core.py
# 翻译核心逻辑：分段翻译、表格翻译、主入口
# 负责人：同学B
# 功能：
#   1. 判断文档领域（Agent）
#   2. 加载对应术语表
#   3. 逐段/逐格翻译
#   4. 控制翻译长度（适应排版）

import re
from errors import call_llm_api, retry_on_error, TranslationError, APIKeyError, get_error_message
from .language import detect_domain
from .term_manager import load_term_dict, apply_term_constraints
from utils import log


def split_long_text(text, max_length=500):
    """
    将长文本拆分成多个片段，每段长度不超过 max_length
    优先按句号、问号、感叹号、换行拆分
    参数：
        text: 待拆分文本
        max_length: 每段最大字符数
    返回：
        文本片段列表
    """
    if len(text) <= max_length:
        return [text]

    # 按句子边界拆分（中英文标点）
    sentences = re.split(r'(?<=[。！？\n.?!])', text)
    segments = []
    current = ""

    for sent in sentences:
        if len(current) + len(sent) <= max_length:
            current += sent
        else:
            if current:
                segments.append(current.strip())
            current = sent

    if current:
        segments.append(current.strip())

    # 如果拆分后为空，直接截断
    return segments if segments else [text[:max_length]]


def extract_sample_text(elements, max_chars=500):
    """
    从元素数组中提取文本样本用于领域判断
    参数：
        elements: 元素数组
        max_chars: 最大字符数
    返回：
        文本样本
    """
    sample = ""
    for elem in elements:
        if elem.get("type") == "paragraph":
            sample += elem.get("content", "") + "\n"
        elif elem.get("type") == "table":
            for row in elem.get("content", []):
                sample += " ".join(row) + "\n"
        if len(sample) >= max_chars:
            break
    return sample[:max_chars]


@retry_on_error(max_retries=2, delay=3)
def translate_text(text, source_lang, target_lang, api_key, api_url, term_dict=None):
    """
    翻译单段文本（带自动重试）
    参数：
        text: 待翻译文本
        source_lang: 源语言（如"中文"、"英文"、None表示自动检测）
        target_lang: 目标语言
        api_key: API密钥
        api_url: API地址
        term_dict: 术语字典（可选）
    返回：
        翻译后的文本
    """
    if not text or len(text.strip()) == 0:
        return text

    # ---- 计算长度比例目标 ----
    # 不同语言对有不同的长度变化率
    # 中文→英文：通常变长 1.3~1.5 倍
    # 英文→中文：通常变短 0.7~0.8 倍
    if source_lang and source_lang in ["中文", "Chinese"] and target_lang in ["英文", "English"]:
        length_ratio = 1.5
    elif source_lang in ["英文", "English"] and target_lang in ["中文", "Chinese"]:
        length_ratio = 0.8
    else:
        length_ratio = 1.3

    # ---- 构建系统提示 ----
    system_prompt = f"你是一个专业的翻译助手。请将内容翻译成{target_lang}。只输出翻译结果，不要添加任何解释。"

    # ---- 构建用户提示（含术语约束 + 长度约束） ----
    if term_dict:
        user_content = apply_term_constraints(text, term_dict)
    else:
        user_content = text

    if source_lang and source_lang != "自动检测":
        prompt = f"请将以下{source_lang}内容翻译成{target_lang}。注意：翻译后的文本长度（字符数）应尽量不超过原文的 {length_ratio*100:.0f}%。\n\n{user_content}"
    else:
        prompt = f"请将以下内容翻译成{target_lang}。注意：翻译后的文本长度（字符数）应尽量不超过原文的 {length_ratio*100:.0f}%。\n\n{user_content}"

    return call_llm_api(prompt, api_key, api_url, system_prompt=system_prompt)


def translate_elements(elements, source_lang, target_lang, api_key, api_url):
    """
    翻译整个 elements 数组（主入口）
    参数：
        elements: 解析阶段输出的元素数组
        source_lang: 源语言
        target_lang: 目标语言
        api_key: API密钥
        api_url: API地址
    返回：
        翻译后的 elements 数组（结构与输入完全一致）
    """
    # ---- 参数校验 ----
    if not api_key or api_key.strip() == "":
        raise APIKeyError(get_error_message("missing_key"))
    if not api_url or api_url.strip() == "":
        raise TranslationError(get_error_message("empty_url"))

    log(f"开始翻译，源语言：{source_lang}，目标语言：{target_lang}")

    # ---- 1. 提取样本并判断领域（Agent） ----
    sample_text = extract_sample_text(elements)
    domain = "通用"

    if sample_text.strip():
        try:
            domain = detect_domain(sample_text, api_key, api_url)
            log(f"Agent判断文档领域：{domain}")
        except Exception as e:
            log(f"领域判断失败，使用默认：{e}", "WARNING")

    # ---- 2. 加载术语表 ----
    term_dict = load_term_dict(domain)
    log(f"加载术语表：{len(term_dict)} 条（领域：{domain}）")

    # ---- 3. 逐个元素翻译 ----
    translated = []
    total = len(elements)

    for idx, elem in enumerate(elements):
        log(f"翻译进度：{idx+1}/{total}")
        elem_type = elem.get("type")

        if elem_type == "paragraph":
            content = elem.get("content", "")
            if content.strip():
                # 长文本分段翻译
                segments = split_long_text(content, 500)
                translated_segments = [
                    translate_text(seg, source_lang, target_lang, api_key, api_url, term_dict)
                    for seg in segments
                ]
                new_content = "".join(translated_segments)
            else:
                new_content = content

            new_elem = elem.copy()
            new_elem["content"] = new_content
            translated.append(new_elem)

        elif elem_type == "table":
            # 表格逐格翻译
            new_content = []
            for row in elem.get("content", []):
                new_row = [
                    translate_text(cell, source_lang, target_lang, api_key, api_url, term_dict)
                    if cell.strip() else ""
                    for cell in row
                ]
                new_content.append(new_row)

            new_elem = elem.copy()
            new_elem["content"] = new_content
            translated.append(new_elem)

        else:
            # 图片等元素直接复制
            translated.append(elem.copy())

    log(f"翻译完成，共处理 {len(translated)} 个元素")
    return translated