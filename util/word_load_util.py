import os
import sys
import time
import logging
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)

# 设置日志级别为DEBUG
logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)
from tqdm import tqdm
from docx import Document
from docx2txt import process as process_doc
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Pt
from llama_index.core import Document as LlamaIndexDocument
from concurrent.futures import ThreadPoolExecutor, as_completed


# 定义分割文本的方法
_NON_WHITESPACE_SEMANTIC_SPLITTERS = (
    '。\n\n', '。\n', '。', '？', '！',
    '；', '\n', '\r', '）', '”', '’', '】', '……',
    '?', '!', '*',  # Sentence terminators.
    ';', '，', '(', ')', '[', ']', "“", "”", '‘', '’', "'", '"', '`',  # Clause separators.
    ':', '—', '…',  # Sentence interrupters.
    '/', '\\', '–', '&', '-'  # Word joiners.
)

def split_text(text, chunk_size=512, overlap_size=0):
    for splitter in _NON_WHITESPACE_SEMANTIC_SPLITTERS:
        if splitter:
            parts = text.split(splitter)
            chunks = []
            current_chunk = ''
            for index, part in enumerate(parts):
                # 只有在不是最后一个部分时才添加 splitter
                if index < len(parts) - 1:
                    current_chunk += part + splitter
                else:
                    current_chunk += part

                if len(current_chunk) > chunk_size:
                    # 如果当前 chunk 大于 chunk_size，则需要进一步分割当前 chunk
                    sub_chunks = [current_chunk[i:i + chunk_size] for i in range(0, len(current_chunk), chunk_size-overlap_size)]
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1]

            if current_chunk:
                chunks.append(current_chunk.strip())

            # 如果所有 chunk 都小于或等于 chunk_size，则返回
            if all(len(chunk) <= chunk_size for chunk in chunks):
                return chunks

    # 如果没有任何合适的分割符，则按字符分割
    sub_chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size-overlap_size)]
    return sub_chunks

def is_heading(paragraph):
    if paragraph.style.type == WD_STYLE_TYPE.PARAGRAPH:
        if 'Heading' in paragraph.style.name:
            return int(paragraph.style.name[-1])  # 返回标题级别
    for run in paragraph.runs:
        if run.font and run.font.size and run.font.size >= Pt(14):
            return 1  # 默认为一级标题
    return None


class DocxReader:

    @classmethod
    def set_image_save_dir(cls, directory):
        cls.image_save_dir = directory
        os.makedirs(cls.image_save_dir, exist_ok=True)

    @staticmethod
    def load_data(input_dir, output_dir, recursive=False, need_show_progress=False):
        documents = []
        DocxReader.set_image_save_dir(output_dir)
        file_extensions = ['.doc', '.docx']

        # 创建一个线程池
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            total_files = 0
            for root, dirs, files in os.walk(input_dir):
                for file in files:
                    if any(file.endswith(ext) for ext in file_extensions):
                        file_path = os.path.join(root, file)
                        future = executor.submit(DocxReader._load_document, file_path, file)
                        futures.append(future)
                        total_files += 1
                if not recursive:
                    break

            # 创建一个总进度条
            progress_bar = tqdm(total=len(futures), disable=not need_show_progress)

            error_files = []  # 存储处理失败的文件路径
            for future in as_completed(futures):
                try:
                    result = future.result()
                    documents.extend(result)
                except Exception as e:
                    # 记录报错的文件路径
                    LOG.info(f"Error processing: {e}")
                finally:
                    progress_bar.update(1)

            progress_bar.close()

        return documents, error_files

    @staticmethod
    def _load_document(file_path, file_name):
        try:
            if file_name.endswith('.doc'):
                return DocxReader._load_doc(file_path, file_name)
            elif file_name.endswith('.docx'):
                return DocxReader._load_docx(file_path, file_name)
        except Exception as e:
            raise e from None  # 抛出异常以便捕获

    @staticmethod
    def _load_doc(file_path, file_name):
        text, images = process_doc(file_path)
        images_paths = [DocxReader._save_image(img, DocxReader.image_save_dir, str(int(time.time() * 1000))) for img in
                        images]
        doc = LlamaIndexDocument(text=text, extra_info={'images': images_paths, 'file_name': file_name})
        return [doc]

    @staticmethod
    def _load_docx(file_path, file_name):
        document = Document(file_path)
        docs = []
        heading_stack = []
        current_text = ""

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                heading_level = is_heading(paragraph)
                if heading_level is not None:
                    if current_text:
                        chunks = split_text(current_text)
                        for chunk in chunks:
                            docs.append(LlamaIndexDocument(text=chunk, extra_info={'heading': heading_stack[:],
                                                                                   'file_name': file_name}))
                        current_text = ""
                    while heading_stack and heading_stack[-1] >= heading_level:
                        heading_stack.pop()
                    heading_stack.append(heading_level)
                    current_text += f"#{heading_level} {text}\n"
                else:
                    current_text += text + "\n"

        if current_text:
            chunks = split_text(current_text)
            for chunk in chunks:
                docs.append(
                    LlamaIndexDocument(text=chunk, extra_info={'heading': heading_stack[:], 'file_name': file_name}))

        return docs

    @staticmethod
    def _save_image(image_blob, save_dir, timestamp):
        img_name = f"{save_dir}{timestamp}_{len(os.listdir(save_dir)) + 1}.png"
        with open(img_name, 'wb') as img_file:
            img_file.write(image_blob)
        return img_name
