# src/app.py
# 主程序入口：整合所有模块，提供完整的翻译服务
# 负责人：同学A
# 功能：文件上传 → 解析 → 翻译 → 生成 → 预览 → 下载

import sys
import os

# 自动将项目根目录添加到 Python 路径
# 这样无论从哪里运行，都能正确导入 src 包
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import streamlit as st
from src.utils import log, safe_call, format_file_size
from src.parser import parse_document
from src.translator import translate_elements
from src.generator import generate_document
from src.ui_components import (
    render_sidebar,
    render_upload_area,
    render_file_info,
    render_preview,
    render_language_detection_result,
)


def get_file_type(filename):
    """
    根据文件名后缀判断文件类型
    参数：
        filename: 文件名
    返回：
        "docx" 或 "pdf" 或 None
    """
    if filename.lower().endswith('.docx'):
        return "docx"
    elif filename.lower().endswith('.pdf'):
        return "pdf"
    else:
        return None


def extract_sample_text(elements, max_chars=500):
    """
    从元素数组中提取文本样本用于语言检测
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


def detect_language_with_api(text, api_key, api_url):
    """
    调用大模型检测语言
    参数：
        text: 待检测的文本
        api_key: API密钥
        api_url: API地址
    返回：
        语言名称，或 None
    """
    if not text or not api_key:
        return None
    try:
        from src.translator import detect_language
        return detect_language(text, api_key, api_url)
    except Exception as e:
        log(f"语言检测失败：{e}", "WARNING")
        return None


def main():
    """主程序入口"""
    # 页面配置
    st.set_page_config(page_title="文档翻译智能体", layout="wide")
    st.title("📄 格式保真式文档翻译智能体")
    st.markdown("上传Word或PDF文档，保持原格式翻译成目标语言")

    # 1. 渲染侧边栏（API设置 + 翻译设置）
    api_key, api_url, source_lang, target_lang, auto_detect = render_sidebar()

    # 2. 渲染上传区
    uploaded_file = render_upload_area()

    if uploaded_file is not None:
        file_bytes = uploaded_file.read()
        file_name = uploaded_file.name
        file_type = get_file_type(file_name)

        # 校验文件格式
        if file_type is None:
            st.error("不支持的文件格式，请上传 .docx 或 .pdf 文件")
            return

        # 显示文件信息
        render_file_info(uploaded_file)

        # 3. 翻译按钮
        if st.button("🚀 开始翻译", type="primary", use_container_width=True):
            # 检查 API Key
            if not api_key:
                st.error("❌ 请先在侧边栏填写API Key！")
                return

            # 状态显示
            status_placeholder = st.empty()
            progress_bar = st.progress(0)

            try:
                # ---- 步骤1：解析文档 ----
                status_placeholder.info("📖 步骤1/4：解析文档格式...")
                progress_bar.progress(10)

                parsed_result = safe_call(parse_document, file_bytes, file_type)
                if isinstance(parsed_result, dict) and "error" in parsed_result:
                    st.error(f"文档解析失败：{parsed_result['error']}")
                    return

                elements = parsed_result["elements"]
                st.info(f"✅ 解析完成：共 {len(elements)} 个元素（段落+表格+图片）")

                # ---- 语言检测（如果开启） ----
                if auto_detect and api_key:
                    status_placeholder.info("🔍 检测源语言...")
                    sample = extract_sample_text(elements)
                    if sample.strip():
                        detected = detect_language_with_api(sample, api_key, api_url)
                        if detected:
                            render_language_detection_result(detected)
                            source_lang = detected  # 用检测结果覆盖用户设置
                            log(f"检测到源语言：{detected}")

                # ---- 步骤2：翻译 ----
                status_placeholder.info("🌍 步骤2/4：调用AI翻译（含Agent术语识别）...")
                progress_bar.progress(40)

                translated_result = safe_call(
                    translate_elements,
                    elements,
                    source_lang,
                    target_lang,
                    api_key,
                    api_url
                )
                if isinstance(translated_result, dict) and "error" in translated_result:
                    st.error(f"翻译失败：{translated_result['error']}")
                    return

                translated_elements = translated_result
                st.info("✅ 翻译完成")

                # ---- 步骤3：生成文档 ----
                status_placeholder.info("📝 步骤3/4：生成翻译文档...")
                progress_bar.progress(70)

                gen_result = safe_call(generate_document, translated_elements, file_type, file_name)
                if isinstance(gen_result, dict) and "error" in gen_result:
                    st.error(f"文档生成失败：{gen_result['error']}")
                    return

                file_data, output_filename = gen_result
                st.info(f"✅ 文档生成完成：{output_filename}")

                # ---- 步骤4：预览 ----
                status_placeholder.info("👁️ 步骤4/4：生成预览...")
                progress_bar.progress(90)
                render_preview(elements, translated_elements)

                # ---- 完成 ----
                progress_bar.progress(100)
                status_placeholder.success("✅ 翻译完成！")

                # ---- 下载按钮 ----
                st.download_button(
                    label=f"📥 下载翻译后的文档",
                    data=file_data,
                    file_name=output_filename,
                    mime="application/octet-stream",
                    use_container_width=True
                )

            except Exception as e:
                st.error(f"处理过程中发生错误：{e}")
                log(f"主流程异常：{e}", "ERROR")
            finally:
                progress_bar.empty()

    else:
        st.info("👆 请上传一个Word或PDF文档开始翻译")

    # 页脚
    st.markdown("---")
    st.caption("📌 提示：翻译使用大模型API，首次调用可能需要几秒钟。")


if __name__ == "__main__":
    main()