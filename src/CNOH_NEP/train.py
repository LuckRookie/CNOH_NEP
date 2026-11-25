import os
from pathlib import Path
import attr
from omegaconf import ListConfig
from collections.abc import Iterable
import hydra
import omegaconf
import itertools
from ase.io import read, write

from CNOH_NEP.common import CNOHNEP_PROJECT_ROOT
from CNOH_NEP.filter.filter import ff_d_opt, filter_atoms
from CNOH_NEP.filter.pca import ff_pca
from CNOH_NEP.train.nep_train import (
    prep_nep_in,
    prep_test_data,
    prep_train_data,
    train_nep,
)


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
            return f"{len(list_mass)} " + "".join([mass + " " for mass in list_mass])
        elif isinstance(list_mass[0], int) or isinstance(list_mass[0], float):
            return "".join([str(mass) + " " for mass in list_mass])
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
    for key in [
        "type",
        "version",
        "cutoff",
        "n_max",
        "basis_size",
        "l_max",
        "neuron",
        "lambda_e",
        "lambda_f",
        "lambda_v",
        "batch",
        "population",
        "generation",
    ]:
        setattr(cfg_mess, key, list(nepin[key]))
    attributes = vars(cfg_mess)
    # 找出所有长度大于1的列表属性
    list_attributes = {}
    for key, value in attributes.items():
        # 检查是否为可迭代对象且长度大于1（排除字符串）
        if (
            isinstance(value, Iterable)
            and not isinstance(value, str)
            and len(value) > 1
        ):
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


class act_train:
    def __init__(
        self,
        max_iters,
        get_data_func,
        filter_func,
        cfg,
        resume=False,
        resume_path=None,
    ):
        self.work_path = Path.cwd()
        self.max_iters = max_iters
        self.get_data_func = get_data_func
        self.filter_func = filter_func
        self.resume = resume
        self.cfg = cfg
        self.iter_step = [0, 0]
        if resume:
            if not resume_path or not Path(resume_path).exists():
                raise ValueError("resume_path is required when resume is True")
            self.load_state(resume_path)
            if self.iter_step[1] not in [0, 1, 2]:
                raise ValueError("iter_step[1] 只能是 0, 1, 2")
            self.train_data_path = self.work_path / "train_data"
            self.test_data_path = self.work_path / "test_data"
            hydra.utils.log.info(f"恢复训练状态: 迭代 {self.iter_step}")
        else:
            self.train_data_path = cfg.train_data_path
            self.test_data_path = cfg.test_data_path
            hydra.utils.log.info("初始化训练运行")

    def load_state(self, resume_path):
        os.system(f"cp -r {resume_path}/* {self.work_path}/")
        with open(self.work_path / "iter_step", "r") as f:
            self.iter_step = [int(x) for x in f.readline().split()]

    def save_state(self):
        with open(self.work_path / "iter_step", "w") as f:
            f.write(" ".join([str(x) for x in self.iter_step]))

    def nep_train(self):
        nep_in = self.cfg.nepin
        all_configs = explode_config(nep_in)
        if len(all_configs) == 1:
            config = all_configs[0]
        else:
            raise ValueError("nep.in 中只能有一个配置")
        if self.cfg.filter_func == "model_devi" or self.cfg.filter_func == "md_pca":
            created_dirs = []
            for i in range(4):
                dir_name = f"iter{self.iter_step[0]}_train_{i:03d}"  # 格式化为3位数，如 config_001
                dir_path = self.work_path / dir_name
                dir_path.mkdir(parents=True, exist_ok=False)
                prep_nep_in(train_mes=config, out_path=dir_path)
                prep_train_data(self.train_data_path, format="xyz", out_path=dir_path)
                prep_test_data(self.test_data_path, format="xyz", out_path=dir_path)
                created_dirs.append(dir_path)
            nepcmds = [self.cfg.nep_cmd for _ in range(len(created_dirs))]
            train_nep(
                created_dirs, nepcmds, self.cfg.monitor_message, self.cfg.gpu_check
            )
        elif self.cfg.filter_func == "max_volume" or self.cfg.filter_func == "pca":
            pass

    def filter_label(self):
        pass

    def get_data_func_list(self):
        structures = read(f"{self.cfg.all_data}", index=":")  # 替换为你的文件名
        n_structures = len(structures)

        # 计算每份的大小
        n_per_chunk = n_structures // self.max_iters
        remainder = n_structures % self.max_iters

        # 分割结构列表
        chunks = []
        start = 0
        for i in range(self.max_iters):
            end = start + n_per_chunk + (1 if i < remainder else 0)
            chunks.append(structures[start:end])
            start = end

        # 将每个分块写入单独的extxyz文件
        dir_name = f"iter{self.iter_step[0]}_data"  # 格式化为3位数，如 config_001
        dir_path = self.work_path / dir_name
        dir_path.mkdir(parents=True, exist_ok=False)
        write(dir_path / f"data_{self.iter_step[0]}.xyz", chunks[self.iter_step[0]])

    def get_data_func_md(self):
        pass

    def filter_data(self):
        data_path = f"{self.work_path}/iter{self.iter_step[0]}_data/data_{self.iter_step[0]}.xyz"
        structs = read(data_path, index=":")
        if self.cfg.filter_func == "model_devi":

            class cfgdata:
                def __init__(self, filter_func, min_devi_f, max_devi_f):
                    self.filter_func = filter_func
                    self.min_devi_f = min_devi_f
                    self.max_devi_f = max_devi_f

            configs = cfgdata(
                self.filter_func, self.cfg.min_devi_f, self.cfg.max_devi_f
            )
            model_paths = []
            for i in range(4):
                model_paths.append(
                    f"{self.work_path}/iter{self.iter_step[0]}_train_{i:03d}/nep.txt"
                )

            atoms_list = read(
                f"{self.work_path}/iter{self.iter_step[0]}_data/data_{self.iter_step[0]}.xyz",
                index=":",
            )
            filtered_atoms = filter_atoms(atoms_list, model_paths, configs)
        elif self.cfg.filter_func == "md_pca":
            pass
        elif self.cfg.filter_func == "max_volume":
            nep_file = f"{self.work_path}/iter0_train_000/nep.txt"
            atoms_list = read(
                f"{self.work_path}/iter{self.iter_step[0]}_data/data_{self.iter_step[0]}.xyz",
                index=":",
            )
            filtered_atoms = ff_d_opt(nep_file, atoms_list, write_xyz=True)
        elif self.cfg.filter_func == "pca":
            nep_file = f"{self.work_path}/iter0_train_000/nep.txt"
            filtered_atoms = ff_pca(
                structs, nep_file, min_distance=self.cfg.pca_min_distance
            )
        else:
            raise ValueError(
                "filter_func only can be model_devi, md_pca, max_volume, pca"
            )
        write(
            self.work_path
            / f"iter{self.iter_step[0]}_data/data_filter{self.iter_step[0]}.xyz",
            filtered_atoms,
        )
        origin_data = self.cfg.train_data_path
        cat_cmd = f"cat {origin_data}"
        for i in range(self.iter_step[0] + 1):
            cat_cmd += f" {self.work_path}/iter{i}_data/data_filter{i}.xyz"
        cat_cmd += f" > {self.work_path}/train.xyz"
        os.system(cat_cmd)
        self.train_data_path = self.work_path / "train.xyz"

    def step(self):
        if self.iter_step[1] == 0:
            self.nep_train()
            self.iter_step[1] += 1
        elif self.iter_step[1] == 1:
            if self.get_data_func == "data_list":
                self.get_data_func_list()
                self.filter_data()
            elif self.get_data_func == "data_md":
                self.get_data_func_md()
                self.filter_data()
            self.iter_step[1] += 1
        elif self.iter_step[1] == 2:
            self.filter_label()
            self.iter_step[1] = 0
            self.iter_step[0] += 1
        else:
            raise ValueError("iter_step[1] 只能是 0, 1, 2")

    def run(self):
        while self.iter_step[0] < self.max_iters or (
            self.iter_step[0] == self.max_iters and self.iter_step[1] == 0
        ):
            self.step()
            if self.iter_step == [1, 1] and (
                self.cfg.filter_func == "max_volume" or self.cfg.filter_func == "pca"
            ):
                break
            self.save_state()


@hydra.main(
    version_base="1.1",
    config_path=str(CNOHNEP_PROJECT_ROOT / "conf"),
    config_name="train_default",
)
def main(cfg: omegaconf.DictConfig):
    act_task = act_train(
        cfg.max_iters,
        cfg.get_data_func,
        cfg.filter_func,
        cfg,
        resume=cfg.resume,
        resume_path=cfg.resume_path,
    )
    act_task.run()


if __name__ == "__main__":
    main()
