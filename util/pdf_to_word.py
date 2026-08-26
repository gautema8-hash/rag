import os
import sys
import logging
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)
# 设置日志级别为DEBUG
logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)
import time
import pdf2docx
from util.fix_word_name import rename_files_in_folder

def convert_pdf_to_word(pdf_path):

    try:
        # 构建Word文件的路径
        word_path = os.path.splitext(pdf_path)[0] + ".docx"

        # 检查Word文件是否已经存在
        if os.path.exists(word_path):
            LOG.info(f"Word文件已存在: {word_path}, 跳过转换.")
            return

        # 转换PDF到Word
        pdf2docx.parse(pdf_path, word_path, start=0, end=None)

        LOG.info(f"转换完成: {pdf_path} -> {word_path}")

    except Exception as e:
        LOG.info(f"处理文件 {pdf_path} 时发生错误: {e}, 跳过此文件.")

def delete_file_with_retry(file_path, max_retries=3, delay=2):

    for attempt in range(max_retries + 1):
        try:
            os.remove(file_path)
            LOG.info(f"已删除原始文件: {file_path}")
            return
        except PermissionError:
            if attempt < max_retries:
                LOG.info(f"尝试删除文件 {file_path} 失败，正在重试 ({attempt + 1}/{max_retries})...")
                time.sleep(delay)
            else:
                LOG.info(f"尝试删除文件 {file_path} 失败，请确保没有程序正在使用该文件。")
                break

def pdf_to_word_utils(root_directory):
    # 确保指定的目录存在
    if not os.path.exists(root_directory):
        LOG.info(f"指定的目录 '{root_directory}' 不存在。")
        return

    LOG.info("将所有的文档去除空格和特殊符号。。。")
    rename_files_in_folder(root_directory)

    # 递归遍历目录及其子目录
    for root, dirs, files in os.walk(root_directory):
        for file in files:
            if file.endswith('.pdf'):
                pdf_path = os.path.join(root, file)
                convert_pdf_to_word(pdf_path)