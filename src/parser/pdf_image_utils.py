# src/parser/pdf_image_utils.py
# PDF 图片提取工具：使用 PyMuPDF (fitz) 从PDF中提取所有图片
# 独立函数，供 pdf_parser.py 调用

import os
import tempfile
from utils import log
import fitz  # PyMuPDF


def extract_images_from_pdf(file_bytes, output_dir=None):
    """
    从 PDF 文件中提取所有图片，保存为临时文件
    参数：
        file_bytes: PDF 文件的二进制数据
        output_dir: 图片输出目录（如果不指定，自动创建临时目录）
    返回：
        (image_infos, output_dir)
        image_infos: 图片信息列表，每个包含：
            - path: 图片文件路径
            - page: 所在页码
            - width: 图片宽度
            - height: 图片高度
            - ext: 图片格式（png, jpeg, etc.）
        output_dir: 图片存放目录
    """
    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="pdf_images_")

    image_infos = []

    # 从字节流打开 PDF
    doc = fitz.open(stream=file_bytes, filetype="pdf")

    for page_num in range(len(doc)):
        page = doc[page_num]

        # 获取当前页所有图片的引用列表
        images = page.get_images(full=True)

        for img_index, img in enumerate(images):
            xref = img[0]  # 图片对象的引用 ID

            try:
                # 提取图片数据
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image["ext"]  # 图片格式

                # 生成文件名并保存
                filename = f"img_p{page_num+1}_idx{img_index}.{ext}"
                filepath = os.path.join(output_dir, filename)

                with open(filepath, "wb") as f:
                    f.write(image_bytes)

                image_infos.append({
                    "path": filepath,
                    "page": page_num + 1,
                    "width": base_image.get("width", 0),
                    "height": base_image.get("height", 0),
                    "ext": ext
                })

                log(f"✅ 提取图片：第 {page_num+1} 页，{filename}")

            except Exception as e:
                log(f"⚠️ 图片提取失败 (页{page_num+1}, xref{xref}): {e}", "WARNING")

    doc.close()
    log(f"PDF图片提取完成：共 {len(image_infos)} 张")
    return image_infos, output_dir