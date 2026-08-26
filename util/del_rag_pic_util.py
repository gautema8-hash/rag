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
def delete_duplicate_sized_files(directory_path):
    size_dict = {}
    deleted_count = 0

    try:
        # 确认目录存在
        if not os.path.exists(directory_path):
            LOG.info(f"目录 '{directory_path}' 不存在。")
            return deleted_count

        # 确认是目录
        if not os.path.isdir(directory_path):
            LOG.info(f"'{directory_path}' 不是一个有效的目录。")
            return deleted_count

        # 获取目录下所有的文件和子目录
        for item in os.listdir(directory_path):
            item_path = os.path.join(directory_path, item)

            # 判断是否为文件
            if os.path.isfile(item_path):
                file_size = os.path.getsize(item_path)
                # 如果文件大小不在字典中，添加它
                if file_size not in size_dict:
                    size_dict[file_size] = [item_path]
                else:
                    # 否则追加到对应大小的列表中
                    size_dict[file_size].append(item_path)

            # 如果是目录，则递归调用
            elif os.path.isdir(item_path):
                deleted_count += delete_duplicate_sized_files(item_path)

        # 对于每一个大小的文件列表，只保留第一个文件并删除其他文件
        for file_list in size_dict.values():
            if len(file_list) > 1:
                # 保留第一个文件
                keep_file = file_list[0]
                for duplicate in file_list[1:]:
                    os.remove(duplicate)
                    LOG.info(f"已删除重复大小的文件 '{duplicate}'。")
                    deleted_count += 1

    except PermissionError as e:
        LOG.info(f"权限错误: {e}")
    except FileNotFoundError as e:
        LOG.info(f"文件未找到错误: {e}")
    except Exception as e:
        LOG.info(f"发生未知错误: {e}")
    finally:
        return deleted_count

def delete_small_files_in_directory(directory_path, max_size=10240):  # 10KB
    deleted_count = 0
    try:
        # 确认目录存在
        if not os.path.exists(directory_path):
            LOG.info(f"目录 '{directory_path}' 不存在。")
            return deleted_count

        # 确认是目录
        if not os.path.isdir(directory_path):
            LOG.info(f"'{directory_path}' 不是一个有效的目录。")
            return deleted_count

        # 获取目录下所有的文件和子目录
        for item in os.listdir(directory_path):
            item_path = os.path.join(directory_path, item)

            # 判断是否为文件
            if os.path.isfile(item_path):
                # 检查文件大小
                if os.path.getsize(item_path) <= max_size:
                    # 删除文件
                    os.remove(item_path)
                    LOG.info(f"已删除小于等于10KB的文件 '{item_path}'。")
                    deleted_count += 1

            # 如果是目录，则递归调用
            elif os.path.isdir(item_path):
                deleted_count += delete_small_files_in_directory(item_path, max_size)

    except PermissionError as e:
        LOG.info(f"权限错误: {e}")
    except FileNotFoundError as e:
        LOG.info(f"文件未找到错误: {e}")
    except Exception as e:
        LOG.info(f"发生未知错误: {e}")
    finally:
        return deleted_count

def delete_files_in_directory(directory_path):
    try:
        # 确认目录存在
        if not os.path.exists(directory_path):
            LOG.info(f"目录 '{directory_path}' 不存在。")
            return

        # 确认是目录
        if not os.path.isdir(directory_path):
            LOG.info(f"'{directory_path}' 不是一个有效的目录。")
            return

        # 获取目录下所有的文件和子目录
        for item in os.listdir(directory_path):
            item_path = os.path.join(directory_path, item)

            # 判断是否为文件
            if os.path.isfile(item_path):
                # 检查文件大小
                # if os.path.getsize(item_path) == 0:
                #     LOG.info(f"文件 '{item_path}' 是空文件，将跳过删除。")
                #     continue

                # 删除文件
                os.remove(item_path)
                # LOG.info(f"已删除文件 '{item_path}'。")

            # 如果是目录，则递归调用
            elif os.path.isdir(item_path):
                delete_files_in_directory(item_path)

                # 检查子目录是否为空，如果为空则删除
                if not os.listdir(item_path):
                    os.rmdir(item_path)
                    # LOG.info(f"已删除空目录 '{item_path}'。")

    except PermissionError as e:
        LOG.info(f"文件权限错误: {e}")
    except FileNotFoundError as e:
        LOG.info(f"文件未找到错误: {e}")
    except Exception as e:
        LOG.info(f"删除文件发生未知错误: {e}")


# 使用示例
if __name__ == "__main__":
    directory_path = "D:/downLoad/rag_pic_test/"
    LOG.info("开始删除文件...")
    delete_files_in_directory(directory_path)
    LOG.info("文件删除完成。")