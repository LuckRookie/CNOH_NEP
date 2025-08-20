def set_mass(list_mass):
    if isinstance(list_mass, int):
        return str(list_mass)
    elif isinstance(list_mass, float):
        return str(list_mass)
    elif isinstance(list_mass, list):
        if isinstance(list_mass[0], str):
            return f"{len(list_mass)} "+"".join([mass+" " for mass in list_mass])
        elif isinstance(list_mass[0], int) or isinstance(list_mass[0], float):
            return "".join([str(mass)+" " for mass in list_mass])
        else:
            raise ValueError("list_mass must be int, float or list")
    else:
        raise ValueError("list_mass must be int, float or list")
a = [['C', 'N', 'O', 'H']]
b=a[0]
print(isinstance(b, list))
print(set_mass(b))