import shutil
from pathlib import Path
from ase.io import write
from ase.io.vasp import read_vasp_out
from CNOH_NEP.train.local_sub import NEPMonitor
from CNOH_NEP.train.local_gpu import GPUTask, GPUTaskScheduler
from CNOH_NEP.common import print_with_time

def copy_file(source_path,out_path=None):
    """
    使用 pathlib.Path 将指定路径的文件复制到当前目录
    
    参数:
        source_path (str|Path): 要复制的文件路径
        
    返回:
        Path: 复制后的文件路径,如果失败返回None
    """
    try:
        src = Path(source_path)
        
        # 检查源文件是否存在
        if not src.exists():
            print_with_time(f"错误：源文件 '{src}' 不存在")
            return None
        if not src.is_file():
            print_with_time(f"错误：'{src}' 不是文件")
            return None
        
        # 获取目标路径
        if out_path is None:
            dst = Path.cwd() / src.name
        else:
            dst = Path(out_path) / src.name
        
        # 检查目标文件是否已存在
        if dst.exists():
            print_with_time(f"警告：目标文件 '{dst.name}' 已存在，将被覆盖")
        
        # 执行复制
        shutil.copy2(src, dst)
        print_with_time(f"文件 '{src.name}' 已成功复制到当前目录")
        return dst
        
    except PermissionError:
        print_with_time(f"错误：没有权限访问文件 '{src}'")
    except Exception as e:
        print_with_time(f"复制文件时出错: {str(e)}")
    return None

def train_nep(folders, nep_cmds, monitor_message, gpu_check):
    with GPUTaskScheduler(gpu_check, check_interval=30) as scheduler:

        tasks=[]

        for folder, nep_cmd in zip(folders, nep_cmds):

            monitor = NEPMonitor(
                folder, 
                nep_cmd, 
                monitor_message.check_interval, 
                monitor_message.convergence_threshold, 
                monitor_message.min_intervals, 
                monitor_message.check_time
            )
            tasks.append(
                GPUTask(
                    id=folder,
                    func=monitor.start,
                    callback=None
                )
            )

        for task in tasks:
            scheduler.add_task(task)

        # 启动调度器
        scheduler.start()
        print_with_time("所有任务已完成")
    
def prep_train_data(data_path, format="xyz", out_path=Path.cwd()):
    data_path = Path(data_path)
    if format == "vasp":
        vasp_outcar_files = list(data_path.glob("**/OUTCAR"))
        for outcar_file in vasp_outcar_files:
            trajectory = read_vasp_out(outcar_file, index=':')  # 读取所有结构
            write(f"{out_path}/train.xyz", trajectory, format="extxyz",append=True)
    elif format == "xyz":
        shutil.copyfile(data_path, out_path / "train.xyz")

def prep_test_data(data_path, format="xyz", out_path=Path.cwd()):
    data_path = Path(data_path)
    if format == "vasp":
        vasp_outcar_files = list(data_path.glob("**/OUTCAR"))
        for outcar_file in vasp_outcar_files:
            trajectory = read_vasp_out(outcar_file, index=':')  # 读取所有结构
            write(f"{out_path}/test.xyz", trajectory, format="extxyz",append=True)
    elif format == "xyz":
        shutil.copyfile(data_path, out_path / "test.xyz")

def prep_nep_in(nep_in_path=None, train_mes=None, out_path="./"):
    if nep_in_path == None and train_mes is not None:

        lines = [
        f"type          {train_mes.type}",
        f"version       {train_mes.version}",
        f"cutoff        {train_mes.cutoff}",
        f"n_max         {train_mes.n_max}",
        f"basis_size    {train_mes.basis_size}",
        f"l_max         {train_mes.l_max}",
        f"neuron        {train_mes.neuron}",
        f"lambda_e      {train_mes.lambda_e}",
        f"lambda_f      {train_mes.lambda_f}",
        f"lambda_v      {train_mes.lambda_v}",
        f"batch         {train_mes.batch}",
        f"population    {train_mes.population}",
        f"generation    {train_mes.generation}"
        ]
        with open(out_path / 'nep.in', 'w') as f:
            for line in lines:
                f.write(line + '\n')

    elif nep_in_path is not None and train_mes is None:
        copy_file(nep_in_path, out_path)

    elif nep_in_path is None and train_mes is None:
        print_with_time("nep_in_path and elements are None, use default nep.in")
        lines = [
        "type          4 C N O H # default",
        "version       4         # default",
        "cutoff        8 4       # default",
        "n_max         4 4       # default",
        "basis_size    8 8       # default",
        "l_max         4 2 0     # default",
        "neuron        30        # default",
        "lambda_e      1.0       # default",
        "lambda_f      1.0       # default",
        "lambda_v      0.1       # default",
        "batch         1000      # default",
        "population    50        # default",
        "generation    500000    # default"
        ]
        with open(out_path / 'nep.in', 'w') as f:
            for line in lines:
                f.write(line + '\n')
        
    else:
        raise ValueError("only provide one or all be None")