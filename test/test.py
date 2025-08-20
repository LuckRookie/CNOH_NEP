import numpy as np

a=np.array([[[1,2,3]],[[4,5,6]]])
b=a[:,0,:]
print(b)
mean_force=np.mean(b, axis=0)
print(mean_force)
deviations = b - mean_force
print(deviations)
atom_devi = [np.sqrt(np.sum([deviations[ll][atoms_num]**2 for ll in range(2)]) / 3) for atoms_num in range(3)]
print(atom_devi)
max_devi_f = np.max(atom_devi)
print(max_devi_f)