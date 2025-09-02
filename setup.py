from setuptools import find_packages, setup

setup(
    name='CNOH_NEP',
    version='0.1',
    packages=find_packages(),
    install_requires=[
        "ase",
        "PyNEP",
        "dpdispatcher",
        "hydra-core",
        "omegaconf",
        "attrs==21.4.0",
        "scikit-learn",
        "matplotlib",
        "psutil",
    ],
    package_data = {
        '':['*.yaml','*.csv','*.xyz','*.txt','*.ckpt']
    }
)
