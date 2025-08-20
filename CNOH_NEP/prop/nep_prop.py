import ase
from pynep.calculate import NEP as MLP

def get_forces(NEP_model_path, atoms):
    """
    获取模型对给定原子构型的力预测
    
    参数:
    model: 已加载的模型对象
    atoms: ASE的Atoms对象,表示要计算的原子构型
    
    返回:
    numpy.ndarray: 形状为(num_atoms, 3)的数组,表示每个原子的力预测
    """
    # 确保模型支持力预测
    calc = MLP(NEP_model_path)
    atoms.calc = calc
    forces = atoms.get_forces()
    
    return forces

def get_energy(NEP_model_path, atoms):
    """
    获取模型对给定原子构型的能量预测
    
    参数:
    model: 已加载的模型对象
    atoms: ASE的Atoms对象,表示要计算的原子构型
    
    返回:
    float: 预测的能量值
    """
    # 确保模型支持能量预测
    calc = MLP(NEP_model_path)
    atoms.calc = calc
    energy = atoms.get_potential_energy()
    
    return energy

def get_stress(NEP_model_path, atoms):
    """
    获取模型对给定原子构型的应力预测
    
    参数:
    model: 已加载的模型对象
    atoms: ASE的Atoms对象,表示要计算的原子构型
    
    返回:
    numpy.ndarray: 形状为(3, 3)的数组,表示应力张量
    """
    # 确保模型支持应力预测
    calc = MLP(NEP_model_path)
    atoms.calc = calc
    stress = atoms.get_stress()
    
    return stress

