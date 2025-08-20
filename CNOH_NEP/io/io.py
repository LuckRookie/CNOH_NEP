import json
from collections.abc import Mapping


class Config:
    """参数配置类，支持点操作符访问嵌套属性"""
    def __init__(self, config_dict):
        for key, value in config_dict.items():
            if isinstance(value, Mapping):  # 处理嵌套字典
                setattr(self, key, Config(value))
            elif isinstance(value, list):   # 处理列表中的字典
                setattr(self, key, [
                    Config(item) if isinstance(item, Mapping) else item 
                    for item in value
                ])
            else:
                setattr(self, key, value)
    
    def __repr__(self):
        """显示配置对象的可读表示"""
        items = [f"{k}={v!r}" for k, v in self.__dict__.items()]
        return f"Config({', '.join(items)})"

def load_config(file_path):
    """
    从JSON文件加载配置
    
    :param file_path: JSON文件路径
    :return: Config对象
    :raises: FileNotFoundError, JSONDecodeError
    """
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        return Config(data)
    except FileNotFoundError:
        raise FileNotFoundError(f"配置文件不存在: {file_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON解析错误: {e}")