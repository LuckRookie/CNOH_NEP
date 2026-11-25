#!/usr/bin/env python
"""
该程序的主要功能：
输入一个文件夹，该文件夹的路径将作为任务的主目录，该目录下的所有特定样式(用户指定)的文件夹均会被视为任务文件夹，并写入到任务的数据库中。
任务数据库会在当前文件夹下创建名为tasks.db的SQLite数据库文件。
直到数据库中的所有任务全部完成，程序才会退出。
"""
import time
import os
import logging
from orchestrator.jobs import Job
import typer
import json
from pathlib import Path
from orchestrator.orchestrator import Orchestrator
from orchestrator.machine import MachineData
from dataclasses import asdict

from CNOH_NEP.label.models import connent_db,get_tasks
from CNOH_NEP.label.vasp_moniter import VaspMoniter
from CNOH_NEP.label.config import DEFAULT_MACHINE_CONFIG, JOB_CONFIG
# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('monitor')

# typer 命令行工具
app = typer.Typer()

# callback 为主命令
# invoke_without_command 当没有子命令时也可以执行
# @app.callback(invoke_without_command=True)
@app.command("run")
def main(
    root_dir:str = typer.Option(
        "./",
        "--root",
        help="任务文件夹的根目录路径"
    ),
    machine_config:str = typer.Option(
        None,
        "--machine",
        help="机器配置文件路径"
    ),
    pattern:str = typer.Option(
        ...,
        help="文件夹匹配模板，例如：mp-*"
    ),
    error_second:bool = typer.Option(
        False,
        "--error-second",
        help="是否优先返回False"
    ),
):
    logger.info(f"Python PID:{os.getpid()}")
    db_path = os.path.join(root_dir, "tasks.db")
    Session = connent_db(db_path)
    logger.info(f"Connect database:{db_path}")
    machine_config = machine_config or DEFAULT_MACHINE_CONFIG
    with open(machine_config, 'r') as f:
        data = json.load(f)
    # 文件中可以是单个机器配置（dict），也可以是配置列表
    machine = data if isinstance(data, list) else [data]
    logger.info(f"load machine config:{machine_config}")
    machine_data = [MachineData.from_kwargs(**m) for m in machine]
    # 初始化任务数据库
    monitor = VaspMoniter(
        root_dir = Path(root_dir).absolute(),
        pattern = pattern,
        Session = Session,
        Error_first = not error_second,
    )
    # 配置jobs
    tasks = get_tasks(Session,"PENDING")
    jobs = [task.transform_job(JOB_CONFIG) for task in tasks]

    max_jobs = len(jobs)
    with Orchestrator(
        machine_config_sources=(json.dumps(asdict(m)) for m in machine_data),
        timeinterval=5,
        maxjobnumb=max_jobs,
        pickup=False,
    ) as orchestrator:

        orchestrator.orchestrate(*jobs)

        logger.info("开始监控循环...")

        while True:
            try:
                """
                先不处理失败的任务，只处理新任务和运行中的任务,因为失败的类型太多了
                """
                # 处理失败任务（重置为pending）
                # handle_failed_tasks()
                
                # 更新运行中任务状态
                monitor.update_running_tasks(orchestrator.job_collection)
                # 等待一段时间
                time.sleep(60)  # 每分钟检查一次
                if orchestrator._are_jobs_finished():
                    logger.info("所有任务已完成,最后检查一次任务状态")
                    
                    # 处理完成任务
                    monitor.update_running_tasks(orchestrator.job_collection)
                    break
            except KeyboardInterrupt:
                logger.info("监控被用户中断")
                break
            except Exception as e:
                logger.error(f"监控循环出错: {e}", exc_info=True)
                time.sleep(60)

@app.command("check")
def check_job(
        root_dir:str = typer.Option(
        "./",
        "--root",
        help="任务文件夹的根目录路径"
    ),
    pattern:str = typer.Option(
        ...,
        help="文件夹匹配模板，例如：mp-*"
    ),
):   
    logger.info(f"Python PID:{os.getpid()}")
    db_path = os.path.join(root_dir, "tasks.db")
    Session = connent_db(db_path)
    logger.info(f"Connect database:{db_path}")
    monitor = VaspMoniter(
        root_dir = Path(root_dir).absolute(),
        pattern = pattern,
        Session = Session,
    )
    print("check done")

if __name__ == '__main__':
    app()