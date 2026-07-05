# src/ui_components.py
# UI组件模块：定义Streamlit界面中的各个部分
# 负责人：同学A
# 功能：侧边栏、上传区、文件信息、预览、语言检测结果

import streamlit as st
from utils import format_file_size


def render_sidebar():
    """
    渲染侧边栏，包含API设置和翻译选项
    返回：
        api_key: 用户输入的API密钥
        api_url: 根据提供商自动生成或用户自定义的API地址
        source_lang: 源语言（用户选择或"自动检测"）
        target_lang: 目标语言
        auto_detect: 是否自动检测源语言
    """
    with st.sidebar:
        st.header("🔑 API 设置")

        # API Key 输入（密码模式）
        api_key = st.text_input(
            "请输入你的 API Key",
            type="password",
            placeholder="sk-...",
            help="支持阿里云百炼、DeepSeek、智谱等平台的API Key。密钥仅在本会话中使用。"
        )

        # API 提供商选择（自动切换 URL）
        api_provider = st.selectbox(
            "选择API提供商",
            ["阿里云百炼", "DeepSeek", "智谱AI", "自定义"]
        )
        if api_provider == "阿里云百炼":
            default_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        elif api_provider == "DeepSeek":
            default_url = "https://api.deepseek.com/v1/chat/completions"
        elif api_provider == "智谱AI":
            default_url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        else:
            default_url = ""
        api_url = st.text_input("API 地址", value=default_url)

        st.caption("🔒 你的API Key仅用于本次翻译，不会被保存。")

        if not api_key:
            st.warning("⚠️ 请先输入API Key")

        st.markdown("---")
        st.header("🌍 翻译设置")

        # 源语言选择（含"自动检测"选项）
        source_lang = st.selectbox(
            "源语言（待翻译的语言）",
            ["自动检测", "中文", "英文", "日文", "韩文", "法文", "德文", "西班牙文", "俄文"]
        )

        # 目标语言选择
        target_lang = st.selectbox(
            "目标语言（翻译成的语言）",
            ["英文", "中文", "日文", "韩文", "法文", "德文", "西班牙文", "俄文"]
        )

        # 判断是否自动检测
        auto_detect = (source_lang == "自动检测")

        # 显示当前翻译方向
        if auto_detect:
            st.caption(f"📌 翻译方向：自动检测 → {target_lang}")
        else:
            st.caption(f"📌 翻译方向：{source_lang} → {target_lang}")

    return api_key, api_url, source_lang, target_lang, auto_detect


def render_upload_area():
    """
    渲染文件上传区域
    返回：
        uploaded_file: 用户上传的文件对象
    """
    return st.file_uploader(
        "📤 上传文档",
        type=["docx", "pdf"],
        help="支持Word (.docx) 和 PDF (.pdf) 格式"
    )


def render_file_info(uploaded_file):
    """
    显示上传文件的基本信息
    参数：
        uploaded_file: 上传的文件对象
    """
    if uploaded_file:
        st.success(f"✅ 已上传：{uploaded_file.name}")
        st.info(f"📌 文件大小：{format_file_size(uploaded_file.size)}")


def render_preview(original_elements, translated_elements):
    """
    渲染原文和译文的预览对比（左右分栏）
    参数：
        original_elements: 原始元素数组
        translated_elements: 翻译后的元素数组
    """
    if not original_elements or not translated_elements:
        return

    st.subheader("📋 翻译预览")
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**📄 原文预览**")
        # 取前10个段落
        text = ""
        count = 0
        for elem in original_elements:
            if elem.get("type") == "paragraph":
                text += elem.get("content", "") + "\n\n"
                count += 1
                if count >= 10:
                    break
        st.text(text[:1000] or "（无文本内容）")

    with col2:
        st.markdown("**🌍 译文预览**")
        text = ""
        count = 0
        for elem in translated_elements:
            if elem.get("type") == "paragraph":
                text += elem.get("content", "") + "\n\n"
                count += 1
                if count >= 10:
                    break
        st.text(text[:1000] or "（无文本内容）")


def render_language_detection_result(detected_lang):
    """
    显示语言检测结果
    参数：
        detected_lang: 检测到的语言名称
    """
    if detected_lang:
        st.info(f"🌐 检测到源语言：{detected_lang}")