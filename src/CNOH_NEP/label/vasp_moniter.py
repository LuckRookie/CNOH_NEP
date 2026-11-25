"""
监控Vasp任务的类
仅负责监视Vasp任务，而不是提交任务
"""
from pathlib import Path
from sqlalchemy.orm import sessionmaker,Session
import logging
import os
from orchestrator.jobs import Job
import time
from .models import Task
# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('VaspMoniter')

VASP_ERROR = {
    'ZBRENT':"ZBRENT: fatal error in bracketing please rerun with smaller EDIFF, or copy CONTCAR to POSCAR and continue",
    "ERROR FEXCF: supplied exchange-correlation table":"ERROR FEXCF: supplied exchange-correlation table is too small, maximal index : 4460",
    "EDDDAV" : "Error EDDDAV: Call to ZHEGV failed"
}

class VaspMoniter:
    def __init__(
        self, 
        root_dir:Path, 
        pattern:str,
        Session:sessionmaker[Session],
        timeinterval:int = 60,
        Error_first:bool = True,
        ): 
        self.root_dir = root_dir
        self.VaspTasks = []
        self.pattern = pattern
        self.Sessions = Session
        self.timeinterval = timeinterval
        self.Error_first = Error_first
        self.initialize_vasp_tasks()
        self.check_job()
        
    def initialize_vasp_tasks(self):
        """初始化任务：扫描所有任务文件夹，添加到数据库"""
        logging.info("Start Scan Vasp Tasks")
        session = self.Sessions()
        
        # 扫描所有符合模式的文件夹
        task_dirs = [p for p in self.root_dir.rglob(self.pattern) if p.is_dir()]
        
        logger.info(f"Find {len(task_dirs)} Vasp Folders")
        
        # 1. 获取现有任务，用于后续清理不存在的文件夹
        existing_tasks = session.query(Task).all()
        folder_task_paths = set([str(task_dir.absolute()) for task_dir in task_dirs])

        # 2. 遍历并添加新任务
        for task_dir in task_dirs:
            task_path_str = str(task_dir.absolute())
            
            # [关键步骤 A]: 先检查该路径是否已经在数据库里
            # 如果路径已存在，说明这个任务以前加过，无论它叫什么ID，都跳过
            if session.query(Task).filter_by(path=task_path_str).first():
                continue

            # [关键步骤 B]: 确定 Task ID
            # 默认使用短名字 (例如: 01.HMX_269)
            candidate_id = task_dir.name
            
            # 检查这个短名字是否被【其他路径】占用了
            conflict_task = session.query(Task).filter_by(task_id=candidate_id).first()
            
            if conflict_task:
                # [冲突发生]: ID已存在，且路径肯定不相同（因为上面步骤A已经过滤了相同路径）
                # 切换为长名字策略: 结构名_父目录名 (例如: 01.HMX_269_encut850)
                final_task_id = f"{task_dir.name}_{task_dir.parent.name}"
                logger.warning(f"ID Conflict detected for '{candidate_id}'. Renaming to '{final_task_id}'")
            else:
                # [无冲突]: 保持短名字
                final_task_id = candidate_id

            # [关键步骤 C]: 添加到数据库
            # 为了防止极其罕见的二次冲突（比如长名字也重复了），再做一次最后检查
            if not session.query(Task).filter_by(task_id=final_task_id).first():
                task = Task(task_id=final_task_id, path=task_path_str, status='PENDING')
                session.add(task)
                logger.info(f"Add New Task: {final_task_id}")
            else:
                # 这种情况理论上不应该发生，除非你有两个完全一样的路径结构
                logger.error(f"Duplicate Task ID skipped even after renaming: {final_task_id}")

        # 3. 清理数据库中不存在的文件夹
        for task in existing_tasks:
            if task.path not in folder_task_paths:
                session.delete(task)
                logger.info(f"Delete Task: {task.path} (ID: {task.task_id})")

        try:
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database commit failed: {e}")
        finally:
            session.close()

    def check_job(self):
        """
        根据文件夹中的数据任务来定期检查任务状态,
        对于非常多的任务,
        可以使用多线程来并行检查任务状态
        """
        logging.info("Start Check Vasp Tasks Status")
        session = self.Sessions()
        all_task = session.query(Task).all()
        
        for task in all_task:
            reached,criterion = self.check_task_status(Path(task.path))
            if reached:
                status = 'FINISHED'
            else:
                if (criterion is not None) and ("error" in criterion.lower()):
                    status = 'FAILED'  
                else:
                    if task.status == "FINISHED":
                        status = "FINISHED"
                    if task.status in ('PENDING','UNKNOWN','RESUBMITTED','TERMINATED','UNSUBMITTED','STOPPING','QUEUEING','RUNNING'):
                        status = 'PENDING'
                    elif task.status == 'FAILED':
                        status = 'FAILED'
            task.reached = reached
            task.criterion = criterion
            task.status = status
            # task.update_time = datetime.now()
        session.commit()
        session.close()

    def update_running_tasks(self,job_collection:dict[str,Job]):
        """更新运行中任务的状态"""
        session = self.Sessions()

        task_ids = list(job_collection.keys())
        try:
            tasks = session.query(Task).filter(Task.task_id.in_(task_ids)).all()
            task_map = {t.task_id: t for t in tasks}
                    # 准备批量更新数据
            updates = []
            for key, job in job_collection.items():
                # if job.status.name == 'running' or job.status.name == 'finished':
                #     continue
                task = task_map.get(key)
                if task and not task.reached:
                    # 先收集更新数据，避免在循环中执行耗时操作
                    reached, criterion = self.check_task_status(Path(task.path))
                    updates.append({
                        'task': task,
                        'status': job.status.name, # 待商榷
                        'reached': reached,
                        'criterion': criterion
                    })
            # 批量更新
            for data in updates:
                data['task'].status = data['status']
                data['task'].reached = data['reached']
                data['task'].criterion = data['criterion']
                # data['task'].update_time = datetime.now()
            session.commit()
        finally:
            session.close()


    # 已经优化完的文件才能使用bz2压缩
    def check_task_status(self,task_path:Path):
        """检查任务状态"""
        if check_outcar_bz2(task_path) or check_log_bz2(task_path):
            return True,"reached required accuracy"
        if check_log(task_path):
            with open(task_path / 'vasp.log', 'r') as f:
                for line in f:
                    if 'reached required accuracy' in line:
                        return True,"reached required accuracy"

                    if "error" in line.lower():
                        return False,line
                # 根据Error_first判断是否优先返回False
                if self.Error_first:
                    return False,"no reached file"
                else:
                    return True,"calculation done"
                # 如果最后没有返回，既没有完成也没有Error
        else:
            return False,None

    def run(self):
        """运行监控"""
        self.initialize_vasp_tasks()
        self.check_job()
        while True:
            self.update_running_tasks()
            time.sleep(self.timeinterval)

def check_outcar(task_path:Path):
    """检查OUTCAR或OUTCAR.bz2文件是否存在"""
    outcar_path = os.path.join(task_path, 'OUTCAR')
    return os.path.exists(outcar_path)

def check_log(task_path:Path):
    """检查vasp.log文件是否存在"""
    log_path = os.path.join(task_path, 'vasp.log')
    return os.path.exists(log_path)

def check_outcar_bz2(task_path:Path):
    """检查OUTCAR.bz2文件是否存在"""
    outcar_bz2_path = os.path.join(task_path, 'OUTCAR.bz2')
    return os.path.exists(outcar_bz2_path)
    
def check_log_bz2(task_path:Path):
    """检查vasp.log.bz2文件是否存在"""
    log_path = os.path.join(task_path, 'vasp.log.bz2')
    return os.path.exists(log_path)

# class VaspTask:
#     def __init__(
#         self,
#         incar:Path,
#         poscar:Path,
#         potcar:Path,
#         kpoints:Path|None = None,
#         vasprun:Path|None = None,
#         outcar:Path | None = None,
#         log:Path | None = None,
#         is_done:bool=False,
#         error:str=None,
#         ):
#         self.path = incar.parent
#         self.incar = incar
#         self.poscar = poscar
#         self.potcar = potcar
#         self.kpoints = kpoints
#         self.vasprun = vasprun
#         self.outcar = outcar
#         self.log = log
#         self.is_done = is_done
#         self.error = error

#     @classmethod
#     def from_path(
#         cls,
#         path:Path|str,
#         ):
#         if type(path) == str:
#             path = Path(path)
            
#         files_list = [i for i in path.iterdir()]
        
#         incar = None
#         poscar = None
#         potcar = None
#         kpoints = None
#         vasprun = None
#         outcar = None
#         log = None
        
#         for files in files_list:
#             if files.name.startswith('INCAR'):
#                 incar = files
#             if files.name.startswith('POSCAR'):
#                 poscar = files
#             if files.name.startswith('POTCAR'):
#                 potcar = files
#             if files.name.startswith('KPOINTS'):
#                 kpoints = files
#             if files.name.startswith('vasprun.xml'):
#                 vasprun = files
#             if files.name.startswith('OUTCAR'):
#                 outcar = files
#             if files.name.startswith('vasp.log'):
#                 log = files
#         if not incar or not poscar or not potcar:
#             logger.error(f"INCAR,POSCAR,POTCAR not exists in {path}")
#             return None
        
#         if not outcar:
#             is_done = False
#             error = None
#         else:
#             is_done,error = cls.check_task_status(path)
#         return cls(incar,poscar,potcar,kpoints,vasprun,outcar,log,is_done,error)
        
#     def __str__(self):
#         return f"VaspTask({self.path})"
    
#     def __repr__(self):
#         return self.__str__()
        
#     # 已经成功优化的文件才能使用bz2压缩
#     @staticmethod
#     def check_task_status(task_path:Path):
#         """检查任务状态"""
#         if check_outcar_bz2(task_path) or check_log_bz2(task_path):
#             return True,"reached required accuracy"
#         if check_log(task_path):
#             with open(task_path / 'vasp.log', 'r') as f:
#                 for line in f:
#                     if 'reached required accuracy' in line:
#                         return True,None
#                     # 错误识别与处理这块还需要完善
#                     if "error" in line.lower():
#                         return False,line
                
#                 # 如果最后没有返回，既没有完成也没有Error
#                 return False,"no error and reached file"
#         else:
#             return False,None