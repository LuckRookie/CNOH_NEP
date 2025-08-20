import numpy as np

def calculate_averages(file_path, interval=100, convergence_threshold=0.01, min_intervals=5):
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
                            max_diff = max(abs(recent_avgs[i]-recent_avgs[i-1]) 
                                         for i in range(1, len(recent_avgs)))
                            
                            if max_diff < convergence_threshold:
                                converged = True
                                print(f"收敛于行 {line_count}: 最近{min_intervals}个平均值变化 < {convergence_threshold}")
                                break
                            
                        print(f"行 {start_idx+1}-{line_count}: 平均值 = {avg:.5f}")
                except ValueError:
                    print(f"警告: 无法解析行 {line_count+1} 的第二个数据")
    
    return averages, converged

# 使用示例
if __name__ == "__main__":
    input_file = "/workplace/home/duanjw/NEP/8.15/loss.out"  # 替换为你的文件路径
    
    # 参数设置
    interval = 100            # 每100行一个间隔
    threshold = 0.005         # 收敛阈值
    min_intervals = 10         # 至少3个间隔才开始判断
    
    averages, is_converged = calculate_averages(
        input_file, 
        interval=interval,
        convergence_threshold=threshold,
        min_intervals=min_intervals
    )
    
    # 输出结果
    print("\n所有完整间隔的平均值结果:")
    for i, avg in enumerate(averages, 1):
        print(f"间隔 {i} (行 {(i-1)*interval+1}-{i*interval}): {avg:.5f}")
    
    print(f"\n收敛状态: {'已收敛' if is_converged else '未收敛'}")
    print(f"收敛阈值: {threshold}")
    print(f"使用间隔: 每 {interval} 行")