# src/errors.py
# 全局异常定义、错误信息映射、API调用包装、重试装饰器
# 所有模块都可以导入使用

import time
import requests
import json
from utils import log


# ---------- 自定义异常（所有模块通用） ----------
class AppError(Exception):
    """应用层所有自定义异常的基类"""
    pass


class ConfigError(AppError):
    """配置错误（API Key、URL 等）"""
    pass


class APIKeyError(ConfigError):
    """API Key 无效或缺失"""
    pass


class APICreditError(ConfigError):
    """API 额度不足"""
    pass


class APITimeoutError(AppError):
    """API 请求超时"""
    pass


class APINetworkError(AppError):
    """网络连接错误"""
    pass


class ParseError(AppError):
    """文档解析错误"""
    pass


class GenerateError(AppError):
    """文档生成错误"""
    pass


class TranslationError(AppError):
    """翻译错误"""
    pass


# ---------- 错误信息映射 ----------
ERROR_MESSAGES = {
    "missing_key": "❌ API Key 未填写，请在侧边栏输入有效的 API Key",
    "invalid_key": "❌ API Key 无效或已过期，请检查并重新输入",
    "no_credit": "❌ API 额度不足，请充值或更换 API Key",
    "rate_limit": "❌ API 请求频率过高，请稍后再试",
    "server_error": "❌ 服务器内部错误，请稍后再试或更换 API 提供商",
    "timeout": "❌ API 请求超时（60秒），请检查网络或稍后再试",
    "network_error": "❌ 网络连接失败，请检查网络或 API 地址是否正确",
    "empty_url": "❌ API 地址未填写，请在侧边栏选择或输入有效的 API 地址",
    "parse_failed": "❌ 文档解析失败，请检查文件是否损坏或格式是否正确",
    "generate_failed": "❌ 文档生成失败，请检查文件格式是否支持",
    "unsupported_format": "❌ 不支持的文件格式，请上传 .docx 或 .pdf 文件",
}


def get_error_message(key, default=None):
    """
    获取错误信息
    参数：
        key: 错误信息键名
        default: 默认值，如果 key 不存在则返回 default
    返回：
        错误信息字符串
    """
    if default is None:
        default = f"❌ 未知错误：{key}"
    return ERROR_MESSAGES.get(key, default)


# ---------- 重试装饰器 ----------
def retry_on_error(max_retries=2, delay=3):
    """
    自动重试装饰器，对网络超时等临时错误自动重试
    参数：
        max_retries: 最大重试次数
        delay: 重试间隔（秒）
    用法：
        @retry_on_error(max_retries=2, delay=3)
        def my_function():
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except (APITimeoutError, APINetworkError) as e:
                    last_error = e
                    if attempt < max_retries:
                        log(f"请求失败，{delay}秒后重试（第 {attempt+1}/{max_retries} 次）：{e}", "WARNING")
                        time.sleep(delay)
                    else:
                        raise
                except (APIKeyError, APICreditError, ConfigError):
                    # 配置类错误不重试，直接抛出
                    raise
                except Exception as e:
                    # 其他未预期的错误，记录日志后抛出
                    log(f"未预期的错误：{e}", "ERROR")
                    raise
            raise last_error
        return wrapper
    return decorator


# ---------- API 调用包装（带错误分类） ----------
def call_llm_api(prompt, api_key, api_url, system_prompt=None, model="qwen-plus", temperature=0.3):
    """
    调用大模型API，包含完整的错误分类处理
    所有模块需要调用大模型的地方都用这个函数
    参数：
        prompt: 用户提示
        api_key: API密钥
        api_url: API地址
        system_prompt: 系统提示（可选）
        model: 模型名称
        temperature: 温度参数（0-1）
    返回：
        模型输出的文本
    抛出：
        APIKeyError: API Key 无效或缺失
        APICreditError: API 额度不足
        APITimeoutError: 请求超时
        APINetworkError: 网络连接错误
        AppError: 其他错误
    """
    # 参数校验
    if not api_key or api_key.strip() == "":
        raise APIKeyError(get_error_message("missing_key"))
    if not api_url or api_url.strip() == "":
        raise ConfigError(get_error_message("empty_url"))

    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json"
    }

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    data = {
        "model": model,
        "messages": messages,
        "temperature": temperature
    }

    try:
        log(f"正在调用 API：{api_url}")
        response = requests.post(api_url, headers=headers, json=data, timeout=60)

        # HTTP 状态码分类处理
        if response.status_code == 401:
            raise APIKeyError(get_error_message("invalid_key"))
        elif response.status_code == 402:
            raise APICreditError(get_error_message("no_credit"))
        elif response.status_code == 429:
            raise AppError(get_error_message("rate_limit"))
        elif response.status_code >= 500:
            raise AppError(get_error_message("server_error") + f"（HTTP {response.status_code}）")
        elif response.status_code >= 400:
            try:
                error_json = response.json()
                error_msg = error_json.get("error", {}).get("message", response.text)
            except:
                error_msg = response.text
            raise AppError(f"❌ API 请求失败（HTTP {response.status_code}）：{error_msg}")

        # 解析响应
        try:
            result = response.json()
        except json.JSONDecodeError:
            raise AppError(f"❌ API 返回了非 JSON 格式数据：{response.text[:200]}")

        if "choices" not in result or len(result["choices"]) == 0:
            raise AppError(f"❌ API 返回数据结构异常：{result}")

        return result["choices"][0]["message"]["content"].strip()

    except requests.exceptions.Timeout:
        raise APITimeoutError(get_error_message("timeout"))
    except requests.exceptions.ConnectionError:
        raise APINetworkError(get_error_message("network_error"))
    except requests.exceptions.RequestException as e:
        raise APINetworkError(f"❌ 网络请求异常：{str(e)}")