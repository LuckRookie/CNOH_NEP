import os
import hydra
import omegaconf
import numpy as np
from CNOH_NEP.common import CNOHNEEP_PROJECT_ROOT


@hydra.main(
    version_base="1.1",
    config_path=str(CNOHNEEP_PROJECT_ROOT / "conf"),
    config_name="train_default",
)
def main(cfg: omegaconf.DictConfig):
    # 将命令行输入的功能列表转换为函数名称列表
    selected_function = cfg.task
    hydra.utils.log.info(f"your task is {selected_function}")
    # 创建 Functionality 实例并执行所选功能
    functionality = molsabc(cfg)
    functionality.execute(selected_function)

if __name__ == "__main__":
    main()
