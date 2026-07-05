# src/translator/language.py
# 语言检测与领域判断模块
# 负责人：同学B
# 功能：
#   1. detect_language: 检测文本语言（用于自动检测源语言）
#   2. detect_domain: 检测文档领域（用于术语表自动加载）

from errors import call_llm_api, retry_on_error


@retry_on_error(max_retries=2, delay=2)
def detect_language(text, api_key, api_url):
    """
    检测文本语言
    参数：
        text: 待检测的文本
        api_key: API密钥
        api_url: API地址
    返回：
        语言名称，如 "中文"、"英文"、"日文"，失败返回 "未知"
    """
    if not text or len(text.strip()) == 0:
        return "未知"

    system_prompt = "你是一个语言识别专家。"
    prompt = f"请检测以下文本的语言，只输出语言名称（如：中文、英文、日文等），不要输出其他内容：\n{text[:300]}"

    result = call_llm_api(prompt, api_key, api_url, system_prompt=system_prompt, temperature=0.1)

    # 清理返回结果
    result = result.strip()
    result = result.replace('"', '').replace("'", "").replace("。", "")

    return result


@retry_on_error(max_retries=2, delay=2)
def detect_domain(text, api_key, api_url):
    """
    检测文档领域（用于术语表加载）
    参数：
        text: 文本样本（建议前500字）
        api_key: API密钥
        api_url: API地址
    返回：
        领域名称："医学" / "计算机" / "金融" / "法律" / "通用"
    """
    if not text or len(text.strip()) == 0:
        return "通用"

    valid_domains = ["医学", "计算机", "金融", "法律", "通用"]

    prompt = f"""
请判断以下文本属于哪个领域。选项有：医学、计算机、金融、法律、通用。
只输出一个领域名称，不要输出其他内容。

文本内容：
{text[:500]}
"""

    result = call_llm_api(prompt, api_key, api_url, temperature=0.1)
    result = result.strip()

    # 匹配有效领域
    for d in valid_domains:
        if d in result:
            return d

    return "通用"