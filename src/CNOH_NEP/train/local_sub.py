import os
import time
import subprocess
from tkinter import W
from tkinter.constants import FALSE
import numpy as np
from pathlib import Path
from threading import Thread, Lock
import signal
from abc import ABC, abstractmethod

def write_monitor(filepath, content):
    timestamp = time.time()
    local_time = time.localtime(timestamp)
    formatted_time = time.strftime("%Y-%m-%d %H:%M:%S", local_time)
    with open(filepath, 'a') as f:
        f.write(f'{formatted_time} {content} \n')

def is_process_finished(pid: int):
    """
    检查指定PID的进程是否已经结束
    
    参数:
        pid (int): 进程ID
        
    返回:
        bool: True表示进程已结束,False表示仍在运行
    """
    try:
        os.kill(pid, 0)  # 发送信号0，不实际终止进程    
        return False
    except OSError:
        return True


def calculate_averages(file_path, interval=100, convergence_threshold=0.005, min_intervals=10):
    """
    读取文件并计算每隔指定行数的第二个数据的平均值
    同时判断平均值是否收敛
    
    参数:
        file_path (str): 文件路径
        interval (int): 计算平均值的间隔行数,默认为100行
        convergence_threshold (float): 收敛判断阈值
        min_intervals (int): 至少需要多少个间隔才开始判断收敛
        
    返回:
        tuple: (平均值列表, 是否收敛)
    """
    second_column = []  # 存储所有第二个数据
    averages = []       # 存储每个间隔的平均值
    line_count = 0      # 当前行计数器
    converged = False   # 收敛标志
    
    with open(file_path, 'r') as file:
        for line in file:
            # 跳过空行
            if not line.strip():
                continue
                
            # 分割行数据
            parts = line.split()
            if len(parts) >= 2:  # 确保至少有2列数据
                try:
                    value = float(parts[1])  # 提取第二个数据
                    second_column.append(value)
                    line_count += 1
                    
                    # 每完整间隔行数计算一次平均值
                    if line_count % interval == 0:
                        start_idx = line_count - interval
                        current_values = second_column[start_idx:line_count]
                        avg = np.mean(current_values)
                        averages.append(avg)
                        
                        # 判断收敛性(至少需要min_intervals个间隔)
                        if len(averages) >= min_intervals:
                            recent_avgs = averages[-min_intervals:]
                            max_diff = max(abs(recent_avgs[i]-recent_avgs[i-1]) for i in range(1, len(recent_avgs)))
                            
                            if float(max_diff) < convergence_threshold:
                                converged = True
                                line = f"收敛于行 {line_count}: 最近{min_intervals}个平均值变化 < {convergence_threshold}"
                                write_monitor(file_path.parent / "monitor.out", line)
                                break
                
                except ValueError:
                    line = f"警告: 无法解析行 {line_count+1} 的第二个数据"
                    write_monitor(file_path.parent / "monitor.out", line)
    
    return averages, converged


class Monitor(ABC):
    """监控器基类，用于单个任务的监控"""
    
    def __init__(self, folder, cmd, **kwargs):
        self.folder = folder
        self.cmd = cmd
        self.process = None
        self.lock = Lock()
        self.stop_flag = False
    
    @abstractmethod
    def run_task(self):
        """运行任务的抽象方法，子类必须实现"""
        pass
    
    @abstractmethod
    def stop_task(self):
        """停止任务的抽象方法，子类必须实现"""
        pass
    
    @abstractmethod
    def monitor_condition(self):
        """监控条件的抽象方法，子类必须实现"""
        pass
    
    def start(self):
        """启动监控"""
        if not Path(self.folder).exists():
            line = f"错误：文件夹 {self.folder} 不存在"
            write_monitor(Path(self.folder) / "monitor.out", line)
            return
        
        # 启动任务
        self.run_task()
        
        # 启动监控
        self.monitor_condition()
        line = "监控任务已完成"
        write_monitor(Path(self.folder) / "monitor.out", line)


class NEPMonitor(Monitor):
    """NEP任务监控器"""
    
    def __init__(self, folder, cmd, check_interval=100, convergence_threshold=0.005, 
                 min_intervals=10, check_time=1200):
        super().__init__(folder, cmd)
        self.check_interval = check_interval
        self.convergence_threshold = convergence_threshold
        self.min_intervals = min_intervals
        self.check_time = check_time
    
    def run_task(self):
        """运行NEP任务"""
        folder_path = Path(self.folder)
        
        output_file = folder_path / "nep_output.log"
        error_file = folder_path / "nep_error.log"
        task_cmd = f"cd {folder_path} && {self.cmd} > {output_file} 2> {error_file}"

        with self.lock:
            with open(output_file, 'w', encoding='utf-8') as out_f, open(error_file, 'w', encoding='utf-8') as err_f:
                self.process = subprocess.Popen(
                    task_cmd,
                    shell=True,
                    executable='/bin/bash',
                    preexec_fn=os.setsid,  # 创建新进程组，便于终止整个进程树
                    stdout=out_f,
                    stderr=err_f
                )
        line = f"在 {self.folder} 中启动NEP (PID: {self.process.pid})"
        write_monitor(Path(self.folder) / "monitor.out", line)
    
    def stop_task(self):
        """终止NEP任务"""
        with self.lock:
            if self.process and self.process.poll() is None:
                # 终止整个进程组
                os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                line = f"{self.folder} NEP任务已终止"
                write_monitor(Path(self.folder) / "monitor.out", line)
            self.stop_flag = True
    
    def monitor_condition(self):
        """监控NEP任务的loss文件"""
        loss_out = Path(self.folder) / "loss.out"
        
        while not self.stop_flag:
            time.sleep(self.check_time)
            
            if is_process_finished(self.process.pid):
                line = f"进程 {self.process.pid} 已结束"
                write_monitor(Path(self.folder) / "monitor.out", line)
                self.stop_flag = True
            else:
                line = f"进程 {self.process.pid} 仍在运行"
                write_monitor(Path(self.folder) / "monitor.out", line)
                
                if not loss_out.exists():
                    continue
                
                averages, is_converged = calculate_averages(
                    loss_out, 
                    interval=self.check_interval,
                    convergence_threshold=self.convergence_threshold,
                    min_intervals=self.min_intervals
                )

                if is_converged:
                    line = f"{self.folder} loss达到收敛,终止任务"
                    write_monitor(Path(self.folder) / "monitor.out", line)    
                    self.stop_task()
                    self.stop_flag = True
