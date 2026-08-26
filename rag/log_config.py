import logging
import os


class Logger:
    def __init__(self, name, log_level=logging.INFO, log_file=None):
        """
        初始化日志记录器

        :param name: 日志记录器的名字
        :param log_level: 日志记录级别，默认为INFO
        :param log_file: 日志文件的路径，默认为None表示不写入文件
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(log_level)

        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

        # 如果指定了日志文件，则添加一个FileHandler
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

        # 添加一个StreamHandler来控制台输出日志
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        self.logger.addHandler(stream_handler)

    def info(self, msg, *args, **kwargs):
        self.logger.info(msg, *args, **kwargs)

    def warning(self, msg, *args, **kwargs):
        self.logger.warning(msg, *args, **kwargs)

    def error(self, msg, *args, **kwargs):
        self.logger.error(msg, *args, **kwargs)

    def critical(self, msg, *args, **kwargs):
        self.logger.critical(msg, *args, **kwargs)

    def debug(self, msg, *args, **kwargs):
        self.logger.debug(msg, *args, **kwargs)

# 示例使用
if __name__ == '__main__':
    log = Logger('example_logger', log_file='/path/to/logfile.log')
    log.info('This is an info message.')
    log.warning('This is a warning message.')
    log.error('This is an error message.')
    log.critical('This is a critical message.')
    log.debug('This is a debug message.')