import os
import sys

# 获取当前脚本所在的绝对目录
current_dir = os.path.dirname(os.path.abspath(__file__))

# 获取父级目录
parent_dir = os.path.dirname(current_dir)

# 在Linux下不需要替换路径分隔符，直接使用
sys.path.append(parent_dir)

# 生产源文档存储路径
input_dirs = os.path.join(parent_dir, "common", "rag_data", "rag_file")

# 图片存储路径
output_dirs = os.path.join(parent_dir, "common", "rag_data", "rag_pic")

# 向量模型路径
embed_model = os.path.join(parent_dir, "ragConfig", "model", "baaiBge", "bgesmallzhv1.5")

# 句子向量模型路径
sentenceTransformerRerank_model = os.path.join(parent_dir, "ragConfig", "model", "baaiMsmarco", "msmarcoMiniLML6v2")

# 上传文件夹路径
UPLOAD_FOLDER = os.path.join(input_dirs, "upload_file")

# 下载文件夹路径
LOCAL_DOWNLOAD_FOLDER = os.path.join(input_dirs, "download_file")

