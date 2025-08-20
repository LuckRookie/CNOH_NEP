from CNOH_NEP.prop.nep_prop import get_forces
from ase.io import write
from pynep.io import load_nep, dump_nep
from tools import get_B_projections, get_active_set


def fil_mask(all_atoms,mask):
    new_atoms_list=[]
    for i in range(len(all_atoms)):
        if mask[i]:
            new_atoms_list.append(all_atoms[i])
    return new_atoms_list

def filter_atoms(all_atoms, model_paths, configs):
    """
    Filter atoms based on a custom function.

    Parameters:
    all_atoms (list of ase.Atoms): The atomic structures to filter.
    filter_func (callable): A function that takes an ase.Atoms object and returns True if the atom should be kept, False otherwise.

    Returns:
    ase.Atoms: A new list of atomic structures with only the atoms that pass the filter.
    """
    # Create a mask of atoms that pass the filter
    if configs.filter_func == "model_devi":
        mask = [ff_model_d(atoms, model_paths, configs) for atoms in all_atoms]
    elif configs.filter_func == "d_opt":
        mask = [ff_d_opt(atoms, model_paths, configs) for atoms in all_atoms]
    else:
        raise ValueError("filter_func must be 'model_devi' or 'd_opt'")

    # Create a new atomic structure with only the atoms that pass the filter
    filtered_atoms = fil_mask(all_atoms,mask)

    return filtered_atoms

def ff_model_d(atoms, model_paths, configs):
    max_devi_f, avg_devi_f, atom_devi = calculate_f_devi(atoms, model_paths)
    if configs.min_devi_f < max_devi_f < configs.max_devi_f:
        return True
    else:
        return False

def calculate_f_devi(atoms: Atoms, models: list) -> tuple:
    """
    计算4个模型对给定ASE Atoms对象的力偏差(f_devi)
    
    参数:
        atoms: ASE的Atoms对象,表示要计算的原子构型
        models: 包含4个已加载模型的列表,每个模型都应有一个get_forces()方法
        
    返回:
        max_devi_f: 最大原子力偏差(eV/Å)
        avg_devi_f: 平均原子力偏差(eV/Å)
        atom_devi: 每个原子的力偏差数组
        
    注意:
        1. 假设models列表包含4个模型
        2. 每个模型应有get_forces(atoms)方法
        3. 计算公式遵循DP-GEN的标准方法
    """
    if len(models) != 4:
        raise ValueError("此函数需要恰好4个模型")
    
    num_atoms = len(atoms)
    # 存储每个模型预测的所有原子力 (4, num_atoms, 3)
    all_forces = []
    
    # 从每个模型获取力预测
    for model in models:
        forces = get_forces(model,atoms)
        all_forces.append(forces)
    
    # 转换为numpy数组
    all_forces = np.array(all_forces)  # 形状 (4, num_atoms, 3)
    
    # 计算每个原子的力偏差
    atom_devi = np.zeros(num_atoms)
    
    for i in range(num_atoms):
        # 获取当前原子在4个模型中的力预测 (4, 3)
        atom_forces = all_forces[:, i, :]
        
        # 计算平均力 (3,)
        mean_force = np.mean(atom_forces, axis=0)
        
        # 计算每个模型与平均力的偏差 (4, 3)
        deviations = atom_forces - mean_force

        # 计算当前原子的力偏差 (公式: sqrt(∑(f_i - <f>)^2 / (N-1)))
        atom_devi = [np.sqrt(np.sum([deviations[ll][xyz]**2 for ll in range(len(models))]) / (len(models)-1)) for xyz in range(3)]
    
    # 计算最大和平均力偏差
    max_devi_f = np.max(atom_devi)
    avg_devi_f = np.mean(atom_devi)
    
    return max_devi_f, avg_devi_f, atom_devi
    

def ff_d_opt(nep_file,traj,write_xyz=False):
    '''
    nep_file = "nep.txt"
    traj = load_nep("train.xyz")
    '''

    B_projections, B_projections_struct_index = get_B_projections(traj, nep_file)
    active_set_inv, active_set_struct = get_active_set(
        B_projections, B_projections_struct_index
    )

    out_traj = [traj[i] for i in active_set_struct]
    if write_xyz:
        try:
            dump_nep("active_set.xyz", out_traj)
        except:
            write("active_set.xyz", out_traj)
    return out_traj
