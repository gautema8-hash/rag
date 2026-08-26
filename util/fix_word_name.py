import os
import sys
import re

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_dir = parent_dir.replace("\\", "/")
sys.path.append(parent_dir)


def sanitize_filename(filename):
    # 移除文件名中的空格和特殊符号
    sanitized = re.sub(r'[\\/*?:"<>|!@#\$%\^&\(\)\[\]\{\};:\',.<>\/\?]', '', filename.replace(' ', ''))
    return sanitized

def rename_files_in_folder(folder_path):
    extensions = ('.pdf', '.doc', '.docx', '.txt', '.chm', '.pptx','.csv')
    # 遍历目录及子目录下的所有文件
    for foldername, subfolders, filenames in os.walk(folder_path):
        for filename in filenames:
            name, ext = os.path.splitext(filename)
            if ext.lower() in extensions:
                old_path = os.path.join(foldername, filename)
                new_name = sanitize_filename(name) + ext
                new_path = os.path.join(foldername, new_name)
                # 如果新旧文件名不同，则重命名
                if old_path != new_path:
                    os.rename(old_path, new_path)