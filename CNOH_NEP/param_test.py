import itertools
import hydra
import omegaconf
from omegaconf import ListConfig
from CNOH_NEP.common import CNOHNEP_PROJECT_ROOT
import itertools
from collections.abc import Iterable
import copy
import attr
from pathlib import Path
import shutil
from CNOH_NEP.train.nep_train import prep_nep_in,prep_train_data,prep_test_data,train_nep
from CNOH_NEP.common import print_with_time

@attr.s
class train_mess:
    type = attr.ib(default="4 C N O H")
    version = attr.ib(default="4")
    cutoff = attr.ib(default="8 4")
    n_max = attr.ib(default="4 4")
    basis_size = attr.ib(default="8 8")
    l_max = attr.ib(default="4 2 0")
    neuron = attr.ib(default="30")
    lambda_e = attr.ib(default="1.0")
    lambda_f = attr.ib(default="1.0")
    lambda_v = attr.ib(default="0.1")
    batch = attr.ib(default="1000")
    population = attr.ib(default="50")
    generation = attr.ib(default="100000")

def set_mass(list_mass):
    if isinstance(list_mass, int):
        return str(list_mass)
    elif isinstance(list_mass, float):
        return str(list_mass)
    elif isinstance(list_mass, ListConfig):
        if isinstance(list_mass[0], str):
            return f"{len(list_mass)} "+"".join([mass+" " for mass in list_mass])
        elif isinstance(list_mass[0], int) or isinstance(list_mass[0], float):
            return "".join([str(mass)+" " for mass in list_mass])
        else:
            raise ValueError("list_mass must be int, float or list")
    else:
        raise ValueError("list_mass must be int, float or list")

def explode_config(nepin):
    """
    拆解配置对象，生成所有可能的组合
    
    参数:
        cfg: 配置对象，包含多个列表属性
        
    返回:
        list: 所有可能的配置组合列表
    """
    # 获取所有属性
    cfg_mess = train_mess()
    for key in ["type", "version", "cutoff", "n_max", "basis_size", "l_max", "neuron", "lambda_e", "lambda_f", "lambda_v", "batch", "population", "generation"]:
        setattr(cfg_mess, key, list(nepin[key]))
    attributes = vars(cfg_mess)
    # 找出所有长度大于1的列表属性
    list_attributes = {}
    for key, value in attributes.items():
        # 检查是否为可迭代对象且长度大于1（排除字符串）
        if (isinstance(value, Iterable) and 
            not isinstance(value, str) and 
            len(value) > 1):
            list_attributes[key] = value
    
    # 如果没有需要拆解的属性，直接返回原始配置
    if not list_attributes:
        train_mass_one = train_mess()
        for key, value in list_attributes.items():
            setattr(train_mass_one, key, set_mass(value[0]))
        return [train_mass_one]
    
    # 生成所有可能的组合
    keys = list(list_attributes.keys())
    value_lists = list(list_attributes.values())
    combinations = list(itertools.product(*value_lists))
    
    # 为每个组合创建一个新的配置对象
    all_train_mess = []
    for combo in combinations:
        # 创建配置对象的副本
        train_mass_one = train_mess()
        
        # 复制所有属性
        for attr_name, attr_value in attributes.items():
            if attr_name in list_attributes:
                # 对于需要拆解的属性，使用组合中的值
                idx = keys.index(attr_name)
                setattr(train_mass_one, attr_name, set_mass(combo[idx]))
            else:
                # 对于其他属性，直接复制
                setattr(train_mass_one, attr_name, set_mass(attr_value[0]))
        
        all_train_mess.append(train_mass_one)
    
    return all_train_mess



@hydra.main(
    version_base="1.1",
    config_path=str(CNOHNEP_PROJECT_ROOT / "conf"),
    config_name="test_default",
)
def main(cfg: omegaconf.DictConfig):
    nep_in = cfg.nepin
    all_configs = explode_config(nep_in)

    base_path = Path.cwd()
    created_dirs = []
    
    for i,train_mess in enumerate(all_configs,1):
        # 创建文件夹名称
        dir_name = f"train_test_{i:03d}"  # 格式化为3位数，如 config_001
        dir_path = base_path / dir_name

        dir_path.mkdir(parents=True, exist_ok=False)
        print_with_time(f"创建文件夹: {dir_path}")
        
        prep_nep_in(train_mes=train_mess, out_path=dir_path)
        prep_train_data(data_path=cfg.train_data_path, format="xyz", out_path=dir_path)
        prep_test_data(data_path=cfg.test_data_path, format="xyz", out_path=dir_path)

        print_with_time(f"在 {dir_path} 中创建了 nep.in, train.xyz, test.xyz 文件")
        created_dirs.append(dir_path)

    nepcmds = [cfg.nep_cmd for _ in range(len(created_dirs))]
    train_nep(created_dirs, nepcmds, cfg.monitor_message, cfg.gpu_check)


if __name__ == "__main__":
    main()