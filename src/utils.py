# src/utils.py
# 公共工具函数：日志、文件大小格式化、安全调用、JSON读写
# 所有模块都可以使用这些函数

import time
import json


def log(message, level="INFO"):
    """
    统一日志输出函数
    参数：
        message: 日志内容
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
    用法：
        log("解析完成，共10个元素")
        log("API调用失败", "ERROR")
    """
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")


def format_file_size(size_bytes):
    """
    将字节数格式化为可读的文件大小
    参数：
        size_bytes: 文件大小（字节）
    返回：
        字符串，如 "1.5 MB"
    用法：
        format_file_size(1024) -> "1.0 KB"
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def safe_call(func, *args, **kwargs):
    """
    安全调用函数，捕获任何异常并返回包含错误信息的字典
    用于主流程中，避免一个模块崩溃导致整个程序崩溃
    参数：
        func: 要调用的函数
        *args, **kwargs: 传递给函数的参数
    返回：
        如果成功，返回函数的返回值；
        如果失败，返回 {"error": "错误信息"}
    用法：
        result = safe_call(parse_document, file_bytes, "docx")
        if isinstance(result, dict) and "error" in result:
            # 处理错误
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        log(f"函数 {func.__name__} 执行失败：{e}", "ERROR")
        return {"error": str(e)}


def load_json_file(file_path):
    """
    加载JSON文件，如果文件不存在或格式错误则返回None
    参数：
        file_path: JSON文件路径
    返回：
        解析后的数据，或 None
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        log(f"文件不存在：{file_path}", "WARNING")
        return None
    except json.JSONDecodeError as e:
        log(f"JSON解析失败：{file_path} - {e}", "ERROR")
        return None


def save_json_file(file_path, data):
    """
    保存数据为JSON文件
    参数：
        file_path: 要保存的文件路径
        data: 要保存的数据（字典或列表）
    返回：
        True 表示成功，False 表示失败
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        log(f"JSON已保存：{file_path}")
        return True
    except Exception as e:
        log(f"保存JSON失败：{file_path} - {e}", "ERROR")
        return False