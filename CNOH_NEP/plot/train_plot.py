import matplotlib.pyplot as plt
import scienceplots
plt.style.use(['science','ieee'])
from pathlib import Path
import pandas as pd

def loss_plot(nep_path):
    nep_path = Path(nep_path)

    loss_out = nep_path / "loss.out"
    df = pd.read_csv(loss_out,names = ["gen","L_t","L_1","L_2","L_e_train","L_f_train","L_v_train","L_e_test","L_f_test","L_v_test"],sep="\s+")
    fig, axs = plt.subplots(2, 2, figsize=(8, 6))  # 设置整体画布大小
    fig.suptitle('test', fontsize=16)  # 设置整体标题

    # 2. 第一个子图
    axs[0, 0].plot(df["gen"], df["L_t"], 'b-', label='Totle loss')         # 正弦曲线（蓝色）
    axs[0, 0].set_title('Totle loss')                              # 子图标题
    axs[0, 0].set_xlabel('Gen')                                 # x轴标签
    axs[0, 0].set_ylabel('Totle loss')                                # y轴标签
    axs[0, 0].grid(True)                           # 添加网格线
    axs[0, 0].legend()                                        # 显示图例

    # 3. 第二个子图
    axs[0, 1].plot(df["gen"], df["L_e_test"], 'g-', label='Energy Test loss')           # 指数衰减（绿色）
    axs[0, 1].set_title('Energy Test loss')                            # 子图标题
    axs[0, 1].set_xlabel('Gen')                                 
    axs[0, 1].set_ylabel('Energy Test loss')
    axs[0, 1].grid(True)            # 添加点线网格
    axs[0, 1].legend()                                       

    # 4. 第三个子图
    axs[1, 0].plot(df["gen"], df["L_f_test"], 'c-', label='Force Test loss')                  # 平方函数（青色）
    axs[1, 0].set_title('Force Test loss')                         
    axs[1, 0].set_xlabel('Gen')                                 
    axs[1, 0].set_ylabel('Force Test loss')                                
    axs[1, 0].grid(True)                                      
    axs[1, 0].legend()                                       

    # 5. 第四个子图
    axs[1, 1].plot(df["gen"], df["L_v_test"], '-', label='Virial Test loss')  # 散点模拟噪声
    axs[1, 1].set_title('Virial Test loss')                         
    axs[1, 1].set_xlabel('Gen')                                 
    axs[1, 1].set_ylabel('Virial Test loss')                                
    axs[1, 1].grid(True)
    axs[1, 1].legend()                                       

    # 6. 调整子图之间的间距
    plt.tight_layout(rect=[0, 0, 1, 0.96])  # 留出空间给总标题
    plt.subplots_adjust(wspace=0.3, hspace=0.4)  # 调整子图间水平/垂直间距

    # 保存图片（可选）
    plt.savefig(nep_path / 'four_subplots.png', dpi=300, bbox_inches='tight')

    # 显示图形
    # plt.show()

