# src/translator/term_manager.py
# 术语表管理模块
# 负责人：同学B
# 功能：
#   1. load_term_dict: 根据领域加载术语表
#   2. save_term_dict: 保存术语表（用于动态扩充）
#   3. apply_term_constraints: 构建带术语约束的翻译提示

from utils import log, load_json_file, save_json_file


def load_term_dict(domain):
    """
    根据领域加载对应的术语表
    参数：
        domain: 领域名称，如 "医学"、"计算机"、"金融"、"法律"、"通用"
    返回：
        术语字典 {"英文术语": "中文术语", ...}
    """
    # 从 config 目录加载术语表
    all_terms = load_json_file("config/term_dict.json")

    if all_terms is None:
        log("术语表文件 config/term_dict.json 不存在，使用空术语表", "WARNING")
        return {}

    return all_terms.get(domain, {})


def save_term_dict(domain, term_dict):
    """
    保存术语表到配置文件（用于动态扩充）
    参数：
        domain: 领域名称
        term_dict: 术语字典
    """
    all_terms = load_json_file("config/term_dict.json") or {}
    all_terms[domain] = term_dict
    save_json_file("config/term_dict.json", all_terms)


def apply_term_constraints(text, term_dict):
    """
    根据术语表构建带约束的翻译提示
    参数：
        text: 待翻译文本
        term_dict: 术语字典
    返回：
        包含术语约束的文本（作为用户提示的一部分）
    """
    if not term_dict:
        return text

    # 生成术语约束列表
    constraints = "\n".join([f"- {eng} 必须翻译为 {chn}" for eng, chn in term_dict.items()])

    return f"请遵守以下术语翻译规则：\n{constraints}\n\n待翻译文本：\n{text}"