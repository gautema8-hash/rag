import os
import sys
import time

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)

from tqdm import tqdm  # 引入tqdm库
from pptx import Presentation
from llama_index.core import Document
from ragConfig import rag_config

class PptxReader:
    # 添加一个类变量来控制图片保存的目录
    image_save_dir = rag_config.output_dirs

    @classmethod
    def set_image_save_dir(cls, directory):
        """ 设置图片保存的目录 """
        cls.image_save_dir = directory
        os.makedirs(cls.image_save_dir, exist_ok=True)

    @staticmethod
    def load_data(input_dir, recursive=False, file_extensions=None, need_show_progress=False):
        documents = []
        file_extensions = file_extensions or ['.pptx']

        # 创建一个文件迭代器，并使用tqdm包装它以显示进度条
        file_iterator = tqdm(os.walk(input_dir), disable=not need_show_progress)

        for root, dirs, files in file_iterator:
            for file in files:
                if any(file.endswith(ext) for ext in file_extensions):
                    file_path = os.path.join(root, file)
                    documents.extend(PptxReader._load_pptx(file_path, file))
            if not recursive:
                break
        return documents

    @staticmethod
    def _load_pptx(file_path, file_name):
        presentation = Presentation(file_path)
        docs = []
        timestamp = str(int(time.time() * 1000))

        for slide_num, slide in enumerate(presentation.slides, start=1):
            text_runs = []
            page_info = {'text': '', 'images': [], 'file_name': file_name, 'page': slide_num}

            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        for run in paragraph.runs:
                            text_runs.append(run.text.strip())

                else:
                    if shape.shape_type == 13:  # Shape types: 13 is for picture
                        img_path = PptxReader._save_image(shape.image.blob, PptxReader.image_save_dir, timestamp)
                        if img_path:
                            page_info['images'].append({'path': img_path})

            slide_text = "".join(text_runs)
            if slide_text or page_info['images']:
                document = Document(text=slide_text, extra_info=page_info)
                docs.append(document)

        return docs

    @staticmethod
    def _save_image(image_blob, save_dir, timestamp):
        img_name = f"{save_dir}{timestamp}_{len(os.listdir(save_dir)) + 1}.png"
        with open(img_name, 'wb') as img_file:
            img_file.write(image_blob)
        return img_name
