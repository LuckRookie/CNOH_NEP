from sqlalchemy import create_engine, Column, String, Integer, Text, Boolean, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy import event
from orchestrator.jobs import Job
from pathlib import Path
from datetime import datetime
import bz2
import os
Base = declarative_base()

class Task(Base):
    __tablename__ = 'tasks'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(50), unique=True, nullable=False)  # 例如: mp-123-prim
    path = Column(Text, nullable=False)  # 任务文件夹路径
    reached = Column(Boolean, default=False)
    status = Column(String(20), default='pending', nullable=False)  # pending, finished, failed
    criterion = Column(Text, nullable=True) # 判断当前状态的原因，vasp任务中是OUTCAR的内容
    update_time = Column(DateTime, default=datetime.now, nullable=False)
    create_time = Column(DateTime, default=datetime.now, nullable=False)

    def __repr__(self):
        return f"<Task(task_id='{self.task_id}', status='{self.status}')>"
    def transform_job(self,job_config):
        path = Path(self.path)
        job = Job(
            name = self.task_id,
            local_root = str(path.absolute().parent),
            local_work_dir = str(path.name),
            remote_work_dir = self.task_id,
            **job_config
        )
        return job
    
# class VASP(Base):
#     __tablename__ = 'vasp'
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     task_id = Column(String(50), unique=True, nullable=False)  # 例如: mp-123-prim
#     path = Column(Text, nullable=False)  # 任务文件夹路径
#     have_mag = Column(Boolean, default=False, nullable=False)
#     elapsed_time = Column(Float, default=False, nullable=False)
#     step = Column(Integer, nullable=False)
#     criterion = Column(Text, nullable=True) # 判断当前状态的原因，vasp任务中是OUTCAR的内容
#     status = Column(String(20), default='pending', nullable=False)  # pending, finished, failed
#     update_time = Column(DateTime, default=datetime.now, nullable=False)
#     create_time = Column(DateTime, default=datetime.now, nullable=False)

#     @staticmethod
#     def transform_task(task:Task):
#         path = Path(task.path)
#         not_mag = path/"not_mag"
#         mag = path/"mag"
#         if not_mag.exists():
#             have_mag = False
#         elif mag.exists():
#             have_mag = True
#         else:
#             have_mag = None

#         vasp = VASP(
#             task_id = task.task_id,
#             path = str(path.absolute()),
#         )
#         return vasp

def connent_db(db_path):
    engine = create_engine(f'sqlite:///{db_path}')  # 使用SQLite，可根据需要改为其他数据库
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session

# 状态变更事件监听
@event.listens_for(Task.reached, 'set')
def task_status_change_listener(task:Task, value, oldvalue, initiator):
    # 当任务状态变为'completed'或'failed'时触发后续操作
    if value == True:
        task.update_time = datetime.now()
        try:
            # 确保task.path存在且是目录
            task_dir = Path(task.path)
            if not task_dir.exists() or not task_dir.is_dir():
                print(f"错误: 任务路径 {task.path} 不存在或不是目录")
                return

            # 遍历目录下的所有文件
            for file_path in task_dir.rglob('*'):
                if file_path.is_file() and not file_path.name.endswith('.bz2'):
                    # 创建压缩文件路径
                    compressed_path = file_path.with_suffix(file_path.suffix + '.bz2')
                     
                    # 压缩文件
                    with open(file_path, 'rb') as f_in:
                        with bz2.open(compressed_path, 'wb') as f_out:
                            f_out.write(f_in.read())
                     
                    print(f"已压缩: {file_path} -> {compressed_path}")
                     
                    # 如果需要删除原文件
                    os.remove(file_path)

            print(f"任务 {task.task_id} 已达到收敛并全部压缩完成!")
        except Exception as e:
            print(f"压缩文件时出错: {str(e)}")
# 状态变更事件监听
@event.listens_for(Task.status, 'set')
def task_status_change_listener(task, value, oldvalue, initiator):
    task.update_time = datetime.now()

def get_tasks(sessions:sessionmaker[Session],task_status:str):
    session = sessions()
    tasks = session.query(Task).filter_by(status=task_status).all()
    session.close()
    return tasks
