import os
import sys
import logging
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)

import warnings
import datetime
from llama_index.core import SimpleDirectoryReader
from util.del_rag_pic_util import delete_files_in_directory
from util.fix_word_name import rename_files_in_folder
from util.milvus_util import insert_documents_to_milvus
from util.pdf_to_word import pdf_to_word_utils
from util.ppt_util import PptxReader
from util.word_load_util import DocxReader

warnings.filterwarnings('ignore')
# 设置日志级别为DEBUG
logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)
# 寻找指定扩展名的文件
def find_txt_files(directory):
    return any(file.endswith('.txt') for root, _, files in os.walk(directory) for file in files)

def find_txt_files_count(directory):
    # 使用列表推导式找到所有的.txt文件，并计算数量
    return sum(1 for root, _, files in os.walk(directory) for file in files if file.endswith('.txt'))

def build_indexs(input_dir=None, is_recursive=None, need_show_progress=None, output_dir=None):

    LOG.info("将所有的文档去除空格和特殊符号。。。")
    rename_files_in_folder(input_dir)
    LOG.info("pdf_to_word 开始。。。")
    pdf_to_word_utils(input_dir)
    LOG.info("转换成功！！！ 准备删除临时图片文件...")
    delete_files_in_directory(output_dir)
    LOG.info("删除临时图片文件成功！！！")

    documents = []
    txt = find_txt_files(input_dir)
    if txt:
        LOG.info("开始加载txt...")
        reader = SimpleDirectoryReader(  # 加载文档  SimpleDirectoryReader加载数据
            input_dir=input_dir,  # 目标目录
            recursive=is_recursive,  # 是否递归遍历子目录
            required_exts= ['.txt'] # (可选)只读取指定后缀的文件
        )
        documents_txt = reader.load_data(show_progress=need_show_progress)  # 从目录加载文件
        # 获取当前日期和时间
        now = datetime.datetime.now()
        # 打印当前日期和时间
        LOG.info(f"{now} - 开始加载txt...")
        documents.extend(documents_txt)

    # 使用PptxReader来处理.pptx文件
    documents_ppts = PptxReader.load_data(input_dir=input_dir, recursive=is_recursive,need_show_progress=need_show_progress)
    # 获取当前日期和时间
    now = datetime.datetime.now()
    # 打印当前日期和时间
    LOG.info(f"{now} - ppt 加载完毕，开始加载pdf_and_word...")
    documents.extend(documents_ppts)

    now = datetime.datetime.now()
    LOG.info(f"{now} - word—pdf加载开始！！！")
    documents_words, error_files = DocxReader.load_data(input_dir, output_dir,recursive= is_recursive, need_show_progress=True)

    if error_files:
        LOG.info("Documents with Errors:")
        for file in error_files:
            LOG.info(file)

    now = datetime.datetime.now()
    LOG.info(f"{now} - word-pdf加载结束！！！")
    documents.extend(documents_words)

    insert_documents_to_milvus(documents)

