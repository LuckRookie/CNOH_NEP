import os
import signal
import time
import subprocess
import threading
from queue import Queue
from dataclasses import dataclass
from typing import Callable, Dict, Any, Optional, List
import multiprocessing as mp
import psutil
import numpy as np
from functools import partial
from CNOH_NEP.common import print_with_time

def get_gpu_usage() -> List[Dict]:
    """
    获取当前GPU使用情况
    
    返回:
        List[Dict]: 每个GPU的使用情况字典列表
    """
    try:
        # 使用nvidia-smi获取GPU信息
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu,utilization.memory,temperature.gpu", 
             "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        gpus = []
        for line in result.stdout.strip().split('\n'):
            if not line.strip():
                continue
                
            # 解析CSV格式的GPU信息
            parts = [p.strip() for p in line.split(',')]
            if len(parts) >= 8:
                gpu_info = {
                    "index": int(parts[0]),
                    "name": parts[1],
                    "memory_total": int(parts[2]),
                    "memory_used": int(parts[3]),
                    "memory_free": int(parts[4]),
                    "gpu_util": int(parts[5]),
                    "memory_util": int(parts[6]),
                    "temperature": int(parts[7])
                }
                gpus.append(gpu_info)
                
        return gpus
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, ValueError) as e:
        print_with_time(f"获取GPU信息失败: {e}")
        return []

@dataclass
class GPUTask:
    """GPU任务数据结构"""
    id: str
    func: Callable  # 要执行的Python函数
    args: tuple = ()  # 函数的位置参数
    kwargs: Dict[str, Any] = None  # 函数的关键字参数
    callback: Optional[Callable] = None  # 任务完成后的回调函数
    
    def __post_init__(self):
        if self.kwargs is None:
            self.kwargs = {}


class GPUTaskScheduler:
    """GPU任务调度器 - 用于执行Python函数"""
    
    def __init__(self, gpu_check, check_interval=30):
        self.gpu_check = gpu_check
        self.task_queue = Queue()
        self.running_tasks = {}  # GPU索引到任务的映射
        self.check_interval = check_interval
        self.lock = threading.Lock()
        self.is_running = False
        self.process_pool = {}  # 存储进程对象
        self.finished_tasks = []

    def __enter__(self):
        signal.signal(signal.SIGINT, self.stop)   # Ctrl+C
        signal.signal(signal.SIGTERM, self.stop)  # 终止信号
        current_process = psutil.Process()
        print_with_time(f"GPUTaskScheduler pid {current_process.pid}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop(None,None)
        return False
        
    def add_task(self, task: GPUTask):
        """添加任务到队列"""
        self.task_queue.put(task)
        print_with_time(f"已添加任务 {task.id} 到队列")
        
    def start(self):
        """启动调度器"""
        self.is_running = True
        print_with_time(f"GPU任务调度器已启动")
        self.scheduler_loop()
        
    def stop(self, signum, frame):
        """停止调度器"""
        self.is_running = False
        current_process = psutil.Process()
        children = current_process.children(recursive=True)

        for child in children:
            try:
                print_with_time(f"向子进程 {child.pid} 发送SIGTERM")
                os.kill(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                print_with_time(f"进程 {child.pid} 已不存在")

        # 等待子进程退出
        time.sleep(1)

        # 检查并强制终止仍在运行的进程
        for child in children:
            try:
                if child.is_running():
                    print_with_time(f"强制终止进程 {child.pid}")
                    os.kill(child.pid, signal.SIGKILL)
            except:
                pass
        
    def scheduler_loop(self):
        task_num = self.task_queue.qsize()
        """调度器主循环"""
        while self.is_running:
            try:
                # 检查GPU状态
                self._check_running_tasks()
                gpus = get_gpu_usage()
                # 查找可用GPU
                available_gpus = self._find_available_gpus(gpus)
                # 检查运行中的任务状态

                # 如果有可用GPU和等待的任务，分配任务
                while available_gpus and not self.task_queue.empty():
                    task = self.task_queue.get()
                    gpu_id = available_gpus.pop(0)
                    
                    # 在GPU上启动任务
                    if self._start_task_on_gpu(task, gpu_id):
                        with self.lock:
                            self.running_tasks[gpu_id] = task
                        print_with_time(f"任务 {task.id} 已在GPU {gpu_id} 上启动")
                    else:
                        # 启动失败，将任务放回队列
                        self.task_queue.put(task)
                        print_with_time(f"任务 {task.id} 在GPU {gpu_id} 上启动失败")
                
                
                
                
            except Exception as e:
                print_with_time(f"调度器循环出错: {e}")
            
            if self.task_queue.empty() and len(self.finished_tasks) == task_num:
                self.is_running = False
                break
            # 等待下一次检查
            time.sleep(self.check_interval)
    
    def _find_available_gpus(self, gpus: List[Dict]) -> List[int]:
        """根据条件查找可用GPU"""
        available = []
        
        for gpu in gpus:
            # 检查GPU是否已被占用
            if gpu["index"] in self.running_tasks:
                print_with_time(f"GPU {gpu['index']} 已被占用")
                continue
                
            # 检查GPU使用率是否低于阈值
            if gpu["gpu_util"] > self.gpu_check.gpu_util:  # 使用率超过60%认为忙碌
                continue
                
            # 检查显存是否足够
            if gpu["memory_free"] < self.gpu_check.memory_free:  # 至少12GB空闲显存
                continue
                
            # 检查温度是否过高
            if gpu["temperature"] > self.gpu_check.temperature:  # 温度超过90度认为过热
                continue
                
            available.append(gpu["index"])
            
        return available
    
    def _start_task_on_gpu(self, task: GPUTask, gpu_id: int) -> bool:
        """在指定GPU上启动Python函数任务"""
        try:
            # 创建一个包装函数，设置环境变量后执行实际函数
            def wrapped_func():
                # 设置CUDA_VISIBLE_DEVICES环境变量
                os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
                print_with_time(f"任务 {task.id} 在GPU {gpu_id} 上开始执行")
                
                # 执行实际函数
                try:
                    result = task.func(*task.args, **task.kwargs)
                    return result
                except Exception as e:
                    print_with_time(f"任务 {task.id} 执行出错: {e}")
                    raise e
            
            # 使用多进程执行函数
            process = mp.Process(target=wrapped_func)
            process.start()
            
            # 存储进程信息以便后续监控
            task.process = process
            task.gpu_id = gpu_id
            task.start_time = time.time()
            
            # 存储进程对象
            with self.lock:
                self.process_pool[process.pid] = process
            
            return True
        except Exception as e:
            print_with_time(f"在GPU {gpu_id} 上启动任务 {task.id} 失败: {e}")
            return False
    
    def _check_running_tasks(self):
        """检查运行中的任务状态"""
        completed_tasks = []
        
        with self.lock:
            for gpu_id, task in list(self.running_tasks.items()):
                if not hasattr(task, 'process'):
                    continue
                    
                # 检查进程是否已完成
                if not task.process.is_alive():
                    completed_tasks.append((gpu_id, task))
                    self.finished_tasks.append((gpu_id, task))
        
        # 处理已完成的任务
        for gpu_id, task in completed_tasks:
            with self.lock:
                del self.running_tasks[gpu_id]
                if hasattr(task, 'process') and task.process.pid in self.process_pool:
                    del self.process_pool[task.process.pid]
                
            # 获取进程退出码
            return_code = task.process.exitcode
            duration = time.time() - task.start_time
            
            if return_code == 0:
                print_with_time(f"任务 {task.id} 成功完成，用时 {duration:.2f} 秒")
            else:
                print_with_time(f"任务 {task.id} 失败，退出码: {return_code}，用时 {duration:.2f} 秒")
            
            # 执行回调函数
            if task.callback:
                try:
                    task.callback(task, return_code)
                except Exception as e:
                    print_with_time(f"执行任务 {task.id} 的回调函数时出错: {e}")
