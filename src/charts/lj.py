"""Levey-Jennings控制图生成器

生成标准的Levey-Jennings控制图，标注Westgard规则触发点
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from typing import List, Optional, Tuple

from ..data.models import QCBatch, WestgardRuleResult, AlertLevel


def plot_lj_control_chart(
    batch: QCBatch,
    rule_results: Optional[List[WestgardRuleResult]] = None,
    title: Optional[str] = None,
    show_legend: bool = True,
    figsize: Tuple[float, float] = (12, 6),
) -> plt.Figure:
    """生成Levey-Jennings控制图

    Args:
        batch: 质控批次
        rule_results: 可选的规则判读结果列表，用于标注触发点
        title: 图表标题，默认使用批次ID
        show_legend: 是否显示图例
        figsize: 图表大小 (width, height)

    Returns:
        matplotlib.Figure: 控制图Figure对象
    """
    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    values = batch.get_values()
    times = batch.get_times()

    # 创建图表
    fig, ax = plt.subplots(figsize=figsize)

    # 绘制主线（均值）
    ax.axhline(y=mean, color='black', linestyle='-', linewidth=1.5, label=f'Mean={mean:.4f}')

    # 计算控制线
    if sd > 0:
        upper_3sd = mean + 3 * sd
        upper_2sd = mean + 2 * sd
        upper_1sd = mean + 1 * sd
        lower_1sd = mean - 1 * sd
        lower_2sd = mean - 2 * sd
        lower_3sd = mean - 3 * sd

        # 绘制控制线（使用不同颜色和线型）
        ax.axhline(y=upper_3sd, color='red', linestyle='--', linewidth=1, label=f'+3SD={upper_3sd:.4f}')
        ax.axhline(y=lower_3sd, color='red', linestyle='--', linewidth=1, label=f'-3SD={lower_3sd:.4f}')
        ax.axhline(y=upper_2sd, color='orange', linestyle='-.', linewidth=1, label=f'+2SD={upper_2sd:.4f}')
        ax.axhline(y=lower_2sd, color='orange', linestyle='-.', linewidth=1, label=f'-2SD={lower_2sd:.4f}')
        ax.axhline(y=upper_1sd, color='green', linestyle=':', linewidth=0.8, label=f'+1SD={upper_1sd:.4f}')
        ax.axhline(y=lower_1sd, color='green', linestyle=':', linewidth=0.8, label=f'-1SD={lower_1sd:.4f}')

    # 获取触发的规则点
    triggered_indices = set()
    triggered_rules = {}
    if rule_results:
        for result in rule_results:
            if result.triggered:
                for point in result.triggered_points:
                    idx = point.get('index', point.get('point_index', 0))
                    triggered_indices.add(idx)
                    if idx not in triggered_rules:
                        triggered_rules[idx] = []
                    triggered_rules[idx].append(result.rule_name)

    # 绘制数据点
    x_indices = list(range(len(values)))
    for i, (val, t) in enumerate(zip(values, times)):
        if i in triggered_indices:
            # 失控点 - 红色
            ax.scatter(i, val, color='red', s=80, zorder=5, marker='o')
        else:
            # 在控点 - 绿色
            ax.scatter(i, val, color='green', s=40, zorder=4, marker='o')

    # 连接数据点
    ax.plot(x_indices, values, 'b-', linewidth=0.8, alpha=0.7)

    # 标注失控点标签
    if rule_results:
        for result in rule_results:
            if result.triggered and result.triggered_points:
                for point in result.triggered_points[:1]:  # 只标注第一个触发点
                    idx = point.get('index', 0)
                    rule_name = result.rule_name
                    ax.annotate(
                        rule_name,
                        xy=(idx, batch.results[idx].value),
                        xytext=(5, 5),
                        textcoords='offset points',
                        fontsize=8,
                        color='red',
                        fontweight='bold',
                    )

    # 设置标题
    if title is None:
        title = f'Levey-Jennings Control Chart - {batch.batch_id}'
    ax.set_title(title, fontsize=12, fontweight='bold')

    # 设置坐标轴标签
    ax.set_xlabel('Measurement Point', fontsize=10)
    ax.set_ylabel(f'{batch.test_code} ({batch.level.value})', fontsize=10)

    # 添加网格
    ax.grid(True, alpha=0.3)

    # 添加图例
    if show_legend:
        ax.legend(loc='upper right', fontsize=8, framealpha=0.9)

    # 调整布局
    plt.tight_layout()

    return fig


def plot_lj_with_zones(
    batch: QCBatch,
    figsize: Tuple[float, float] = (14, 7),
) -> plt.Figure:
    """生成带颜色区域的Levey-Jennings控制图

    图表背景按区域着色：警告区（±2SD之外）、失控区（±3SD之外）

    Args:
        batch: 质控批次
        figsize: 图表大小

    Returns:
        matplotlib.Figure: 控制图Figure对象
    """
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    fig, ax = plt.subplots(figsize=figsize)

    if sd > 0:
        upper_3sd = mean + 3 * sd
        upper_2sd = mean + 2 * sd
        upper_1sd = mean + 1 * sd
        lower_1sd = mean - 1 * sd
        lower_2sd = mean - 2 * sd
        lower_3sd = mean - 3 * sd

        # 填充颜色区域
        ax.fill_between([-1, len(batch.results) + 1], lower_3sd, upper_3sd,
                        color='lightyellow', alpha=0.5, label='±3SD zone')
        ax.fill_between([-1, len(batch.results) + 1], upper_2sd, upper_3sd,
                        color='lightsalmon', alpha=0.3, label='±2SD-±3SD warning zone')
        ax.fill_between([-1, len(batch.results) + 1], lower_3sd, lower_2sd,
                        color='lightsalmon', alpha=0.3)
        ax.fill_between([-1, len(batch.results) + 1], upper_1sd, upper_2sd,
                        color='lightgreen', alpha=0.2, label='±1SD-±2SD')
        ax.fill_between([-1, len(batch.results) + 1], lower_2sd, lower_1sd,
                        color='lightgreen', alpha=0.2)

        # 控制线
        ax.axhline(y=mean, color='black', linestyle='-', linewidth=1.5)
        ax.axhline(y=upper_3sd, color='red', linestyle='--', linewidth=1.2)
        ax.axhline(y=lower_3sd, color='red', linestyle='--', linewidth=1.2)
        ax.axhline(y=upper_2sd, color='orange', linestyle='-.', linewidth=1)
        ax.axhline(y=lower_2sd, color='orange', linestyle='-.', linewidth=1)
        ax.axhline(y=upper_1sd, color='green', linestyle=':', linewidth=0.8)
        ax.axhline(y=lower_1sd, color='green', linestyle=':', linewidth=0.8)
    else:
        ax.axhline(y=mean, color='black', linestyle='-', linewidth=1.5)

    # 绘制数据点
    values = batch.get_values()
    for i, val in enumerate(values):
        ax.scatter(i, val, color='blue', s=40, zorder=4)

    ax.plot(range(len(values)), values, 'b-', linewidth=0.8, alpha=0.7)

    # 设置标题和标签
    ax.set_title(f'Levey-Jennings Control Chart with Zones - {batch.batch_id}',
                 fontsize=12, fontweight='bold')
    ax.set_xlabel('Measurement Point', fontsize=10)
    ax.set_ylabel(f'{batch.test_code} ({batch.level.value})', fontsize=10)

    ax.set_xlim(-0.5, len(batch.results) - 0.5)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', fontsize=8)

    plt.tight_layout()
    return fig


def _calculate_mean(batch: QCBatch) -> float:
    """计算批次均值"""
    values = batch.get_values()
    return sum(values) / len(values) if values else 0.0


def _calculate_sd(batch: QCBatch, mean: float) -> float:
    """计算批次标准差（样本标准差）"""
    values = batch.get_values()
    if len(values) < 2:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return variance ** 0.5