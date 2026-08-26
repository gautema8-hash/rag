import os
import sys
import logging
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)

import torch
from util.del_rag_pic_util import delete_files_in_directory
from typing import List
from llama_index.core import VectorStoreIndex, Document, Settings
from llama_index.core.postprocessor import SentenceTransformerRerank
from sentence_transformers import SentenceTransformer
from pymilvus import MilvusClient, connections
from tqdm import tqdm
from ragConfig import rag_config  # 导入配置文件
# 设置日志级别为DEBUG
logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)
from llama_index.llms.ollama import Ollama
llm = Ollama(model="qwen:1.8b", base_url="http://172.31.252.21:11434",request_timeout=60.0)

# 设置语义模型和llm模型
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
embed_model = HuggingFaceEmbedding(model_name=rag_config.embed_model)

Settings.embed_model = embed_model
Settings.llm = llm

# 初始化 Milvus 客户端
milvus_client = MilvusClient(uri="http://172.31.252.21:19530")  # 创建一个连接到指定地址的Milvus客户端
collection_name = "knowledgeBases"  # 使用集合名称

# 检查 GPU 是否可用
device = 'cuda' if torch.cuda.is_available() else 'cpu'  # 如果有GPU，则使用GPU；否则，使用CPU
embedding_model = SentenceTransformer(rag_config.embed_model).to(device)  # 加载模型并移动到指定设备（GPU/CPU）

# 定义计算嵌入函数
def emb_text(text):  # 计算文本的嵌入表示
    return embedding_model.encode([text], normalize_embeddings=True, device=device).tolist()[0]  # 返回嵌入列表形式

def del_documents_to_milvus():
    # 先构建一个索引,定义待读取的语料包
    input_dir = rag_config.input_dirs
    output_dir = rag_config.output_dirs

    # 删除所有的集合
    if milvus_client.has_collection(collection_name):
        LOG.info(f"Collection {collection_name} exists, dropping it.")
        try:
            # 删除所有的上传的本地文件
            delete_files_in_directory(input_dir)
            # 删除所有生成的图片
            delete_files_in_directory(output_dir)
            # 删除数据库数据
            milvus_client.drop_collection(collection_name)
            return "删除成功"
        except Exception as e:
            LOG.info(f"Error dropping collection {collection_name}: {e}")
            return f"Error dropping collection {collection_name}: {e}"
    else:
        LOG.info(f"Collection {collection_name} does not exist.")
        return f"Collection {collection_name} does not exist."


# 插入数据的函数
def insert_documents_to_milvus(documents: List[Document]):
    # 提取文档的文本列表
    sentences = [document.text.strip() for document in documents]
    # 计算第一个文本的嵌入，得到向量维度
    embedding_dim = len(emb_text(sentences[0]))  # 获取嵌入向量的维度
    LOG.info(f"Embedding dimension: {embedding_dim}")  # 打印嵌入维度信息

    # 检查集合是否存在，存在则删除
    if milvus_client.has_collection(collection_name):  # 检查集合是否存在
        LOG.info(f"Collection {collection_name} already exists, dropping it.")  # 提示集合已存在并删除
        milvus_client.drop_collection(collection_name)  # 删除集合
    # 创建集合
    milvus_client.create_collection(  # 创建一个新的集合
        collection_name=collection_name,
        dimension=embedding_dim,
        metric_type="L2",  # 内积距离
        consistency_level="Strong" # 强一致性级别
    )
    # 插入数据时分批处理
    batch_size = 100000  # 每次处理的行数
    for i in tqdm(range(0, len(sentences), batch_size), desc="Inserting data"):  # 进度条显示数据插入过程
        batch_data = []  # 临时存储一批数据
        for j in range(i, min(i + batch_size, len(sentences))):  # 遍历当前批次的数据
            vector = emb_text(sentences[j])  # 计算文本嵌入
            file_name = documents[j].extra_info.get('file_name', '')
            images_path = documents[j].extra_info.get('images_path', [])
            batch_data.append({"id": j, "vector": vector, "text": sentences[j],"file_name": file_name,"images_path": images_path})  # 存储ID、向量和文本,文件名和图片

        insert_res = milvus_client.insert(collection_name=collection_name, data=batch_data)
        LOG.info(f"Inserted {insert_res['insert_count']}.")


# 查询数据的函数
def query_milvus_datas(query):
    if milvus_client.has_collection(collection_name):  # 检查集合是否存在
        LOG.info(f"Collection: {collection_name} exist")
    else:
        LOG.info(f"Collection: {collection_name} does not exist.")
        # 如果集合不存在，可以选择返回 None 或者抛出异常
        raise Exception(f"知识库不存在，请上传文件构建。")

    documents = []
    # 1. 创建索引
    query_vector = emb_text(query)
        # 执行查询
    search_res = milvus_client.search(
        collection_name=collection_name,
        data=[query_vector],  # 将查询文本转换为嵌入向量
        limit=5,  # 返回前10个结果
        search_params={"metric_type": "L2", "params": {}},  # 使用余弦相似度
        output_fields=["text","file_name", "images_path"]  # 返回文本字段
    )
    # 输出查询结果
    for result in search_res:  # 遍历查询结果
        for re in result:
            LOG.info(re['entity']['text'])
            documents.append(Document(
                text=re['entity']['text'],
                extra_info={
                    "file_name": os.path.splitext(re['entity'].get('file_name', ''))[0],
                    "images_path": re['entity'].get('images_path', [])
                }
            ))
    # 构建索引
    loaded_index = VectorStoreIndex.from_documents(documents)
    # 创建 SentenceTransformerRerank 实例 重新排序的预训练模型rerank_llm获取相似度最相似的三个文档
    rerank_llm = SentenceTransformerRerank(model=rag_config.sentenceTransformerRerank_model, top_n=5)
    # 创建查询引擎并发起查询  并设置GLM （自然语言处理模型）查询引擎  similarity_top_k=5 表示初始文档检索。  交给
    query_engine = loaded_index.as_query_engine(similarity_top_k=5, node_postprocessor=[rerank_llm])
    # 添加语言提示
    question_with_lang_hint = f"中文回答：{query}"
    llm_result = ""
    try:
        # llm回答
        query_response = query_engine.query(question_with_lang_hint)
        llm_result = query_response.response
    except Exception as e:
        # 记录异常信息
        LOG.info(f"An error occurred during query execution: {str(e)}")
        llm_result="请检查大模型状态..."

    # 将LlamaIndexDocument对象转换为字典
    simple_list = []
    for doc in documents:
        simple_list.append({
            'text': doc.text,
            'extra_info': doc.extra_info,
        })

    # 输出为list
    #LOG.info(simple_list)
    return str(llm_result), simple_list