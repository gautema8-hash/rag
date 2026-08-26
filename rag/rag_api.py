import logging
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)

from ragConfig.rag_config import UPLOAD_FOLDER, LOCAL_DOWNLOAD_FOLDER
import uuid
import requests
from flask import Flask, request, jsonify
from ragConfig import rag_config
from util.llamaIndex_rag_util import build_indexs
from util.milvus_util import query_milvus_datas, del_documents_to_milvus
# 设置日志
logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)

app = Flask(__name__)



ALLOWED_EXTENSIONS = {'txt', 'pdf', 'pptx', 'chm', 'doc', 'docx'}  # 允许的文件扩展名
def allowed_file(filename):
    """检查文件扩展名是否在允许的范围内"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


"""
功能：查询接口
参数：请求查询问题的字符串
请求方式：POST
请求地址：http://127.0.0.1:5000/ragSearchQA
"""
@app.route('/ragSearchQA', methods=['POST'])
def rag_api():
    try:
        query_info = request.json.get('queryInfo')

        if not query_info.strip():

            return jsonify({"response": "请输入问题！"})

        # 使用RAG系统处理查询
        llm_result, retrieval_results = query_milvus_datas(query_info)
        return jsonify({
            "queryResult": retrieval_results,
            "llmResult": llm_result
        })
    except Exception as e:
        return jsonify({"检索失败！": str(e)}), 500


"""
功能：构建索引
参数：无 
请求方式：POST
请求参数：无
"""
@app.route('/buildIndex', methods=['POST'])
def build_index_api():
    try:
        """测试用例"""
        # 先构建一个索引,定义待读取的语料包
        input_dir = rag_config.input_dirs
        output_dir = rag_config.output_dirs
        is_recursive = True
        # 是否显示进度条
        need_show_progress = True
        # 构建索引
        build_indexs(input_dir, is_recursive, need_show_progress, output_dir)

        return jsonify({"message": "success"})

    except Exception as e:
        LOG.info(e)
        return jsonify({"message": "请上传文档"}), 500

@app.route('/delData', methods=['POST'])
def del_data_api():
    try:
        """测试用例"""
        result = del_documents_to_milvus()
        return jsonify({"result": result})
    except Exception as e:
        LOG.info(e)
        return jsonify({"message": str(e)}), 500

@app.route('/batchUploadFile', methods=['POST'])
def upload_files():

    files = request.files.getlist('file')
    if not files:
        return jsonify({"error": "未收到文件"}), 400

    # 创建目录如果不存在
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    # 创建本地目录如果不存在
    if not os.path.exists(LOCAL_DOWNLOAD_FOLDER):
        os.makedirs(LOCAL_DOWNLOAD_FOLDER)

    successful_uploads = []
    skipped_uploads = []
    failed_uploads = []

    for file in files:
        if file.filename == '':
            failed_uploads.append(file.filename)
            continue

        if not allowed_file(file.filename):
            failed_uploads.append(f"非法文件类型: {file.filename}")
            LOG.info(f"非法文件类型: {file.filename}")
            continue

        original_filename = file.filename
        file_path = os.path.join(UPLOAD_FOLDER, original_filename)

        # 检查文件是否已存在
        if os.path.exists(file_path):
            # 跳过重复文件
            skipped_uploads.append(f"文件已存在，跳过上传: {original_filename}")
            LOG.info(f"文件已存在，跳过上传: {original_filename}")
            continue

        try:
            file.save(file_path)
            successful_uploads.append(original_filename)
        except Exception as e:
            failed_uploads.append(f"保存文件时出错: {original_filename}, 错误: {e}")
            LOG.info(f"保存文件时出错: {original_filename}, 错误: {e}")

    response = {
        "success": successful_uploads,
        "skipped": skipped_uploads,
        "errors": failed_uploads
    }

    return jsonify(response)


@app.route('/batchDownloadFile', methods=['POST'])
def batch_download_and_save():
    data = request.json
    if not data or 'urls' not in data:
        return jsonify({"error": "缺少URLs参数"}), 400

    urls = data['urls']
    results = []

    for url in urls:
        # 获取文件名和扩展名
        original_filename = os.path.basename(url)
        name, ext = os.path.splitext(original_filename)

        # 清洗文件名
        safe_name = ''.join(c for c in name if c.isalnum() or c in ('.', '_'))
        if not safe_name:
            safe_name = str(uuid.uuid4())

        # 重建安全的文件名
        safe_filename = safe_name + ext

        local_file_path = os.path.join(LOCAL_DOWNLOAD_FOLDER, safe_filename)

        # 检查文件是否已存在
        if os.path.exists(local_file_path):
            results.append({
                "filename": safe_filename,
                "status": "skipped",
                "message": f"文件已存在，跳过上传: {safe_filename}"
            })
            continue

        try:
            response = requests.get(url, stream=True)
            if response.status_code == 200:
                with open(local_file_path, 'wb') as file:
                    for chunk in response.iter_content(chunk_size=1024):
                        if chunk:
                            file.write(chunk)
                results.append({
                    "filename": safe_filename,
                    "status": "success",
                    "message": f"文件下载并保存成功: {safe_filename}"
                })
            else:
                results.append({
                    "filename": safe_filename,
                    "status": "failed",
                    "message": f"下载文件失败，状态码: {response.status_code}"
                })
        except Exception as e:
            results.append({
                "filename": safe_filename,
                "status": "failed",
                "message": f"下载文件时出错: {str(e)}"
            })

    return jsonify(results), 200

if __name__ == '__main__':
    # app.run(debug=True)
    app.run(host='0.0.0.0', port=5000, debug=True)