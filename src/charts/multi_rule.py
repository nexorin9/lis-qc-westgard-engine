"""Westgard多规则联合判读可视化面板

在一个图上展示所有规则状态，直观显示各规则的触发情况
"""
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from typing import List, Optional, Tuple, Dict
import numpy as np

from ..data.models import QCBatch, WestgardRuleResult, AlertLevel
from ..rules.engine import EngineResult, OutOfControlLevel
from .lj import plot_lj_control_chart


def plot_multi_rule_panel(
    batch: QCBatch,
    engine_result: EngineResult,
    figsize: Tuple[float, float] = (16, 12),
    title: Optional[str] = None,
) -> plt.Figure:
    """生成Westgard多规则联合判读可视化面板

    面板布局：
    - 顶部：Levey-Jennings主图，标注所有触发点
    - 中部：各规则状态面板（网格布局）
    - 底部：汇总状态栏

    Args:
        batch: 质控批次
        engine_result: 规则引擎判读结果
        figsize: 图表大小 (width, height)
        title: 自定义标题

    Returns:
        matplotlib.Figure: 多规则面板Figure对象
    """
    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)
    values = batch.get_values()
    n_points = len(values)

    # 创建图表布局
    fig = plt.figure(figsize=figsize)
    gs = gridspec.GridSpec(3, 1, height_ratios=[2, 3, 1], hspace=0.3)

    # ===== 顶部：汇总状态栏 =====
    ax_summary = fig.add_subplot(gs[0])
    _plot_summary_bar(ax_summary, engine_result, mean, sd)

    # ===== 中部：Levey-Jennings主图 =====
    ax_lj = fig.add_subplot(gs[1])
    _plot_lj_main(ax_lj, batch, engine_result, mean, sd)

    # ===== 底部：各规则状态面板 =====
    ax_rules = fig.add_subplot(gs[2])
    _plot_rule_status_panel(ax_rules, engine_result, n_points, mean, sd)

    # 设置总标题
    if title is None:
        status_text = "在控" if engine_result.is_under_control else "失控"
        title = f"Westgard多规则联合判读面板 - {batch.batch_id} ({status_text})"
    fig.suptitle(title, fontsize=14, fontweight='bold', y=0.98)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    return fig


def _plot_summary_bar(
    ax,
    engine_result: EngineResult,
    mean: float,
    sd: float,
) -> None:
    """绘制顶部汇总状态栏"""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')

    # 状态颜色
    if engine_result.is_under_control:
        status_color = '#28a745'  # 绿色
        status_text = '在控 (Under Control)'
    elif engine_result.overall_status == OutOfControlLevel.WARNING:
        status_color = '#ffc107'  # 黄色
        status_text = '警告 (Warning)'
    else:
        status_color = '#dc3545'  # 红色
        status_text = '失控 (Out of Control)'

    # 绘制状态框
    bbox_props = dict(boxstyle="round,pad=0.5", facecolor=status_color, alpha=0.8)
    ax.text(0.5, 0.7, status_text, transform=ax.transAxes,
            fontsize=16, fontweight='bold', ha='center', va='center',
            color='white', bbox=bbox_props)

    # 绘制统计信息
    info_text = (
        f"质控品: {engine_result.test_code} | "
        f"测量点: {engine_result.total_points} | "
        f"均值: {mean:.4f} | "
        f"SD: {sd:.4f} | "
        f"警告: {engine_result.warning_count} | "
        f"失控: {engine_result.critical_count}"
    )
    ax.text(0.5, 0.25, info_text, transform=ax.transAxes,
            fontsize=10, ha='center', va='center')

    # 触发规则列表
    if engine_result.triggered_rules:
        triggered_names = [r.rule_name for r in engine_result.triggered_rules]
        rules_text = f"触发规则: {', '.join(triggered_names)}"
        ax.text(0.5, 0.05, rules_text, transform=ax.transAxes,
                fontsize=9, ha='center', va='center', color='red',
                fontweight='bold')


def _plot_lj_main(
    ax,
    batch: QCBatch,
    engine_result: EngineResult,
    mean: float,
    sd: float,
) -> None:
    """绘制Levey-Jennings主图"""
    values = batch.get_values()

    # 绘制控制线
    ax.axhline(y=mean, color='black', linestyle='-', linewidth=1.5,
               label=f'Mean={mean:.4f}')

    if sd > 0:
        upper_3sd = mean + 3 * sd
        lower_3sd = mean - 3 * sd
        upper_2sd = mean + 2 * sd
        lower_2sd = mean - 2 * sd
        upper_1sd = mean + 1 * sd
        lower_1sd = mean - 1 * sd

        ax.axhline(y=upper_3sd, color='red', linestyle='--', linewidth=1,
                   label=f'+3SD')
        ax.axhline(y=lower_3sd, color='red', linestyle='--', linewidth=1,
                   label=f'-3SD')
        ax.axhline(y=upper_2sd, color='orange', linestyle='-.', linewidth=1,
                   label=f'+2SD')
        ax.axhline(y=lower_2sd, color='orange', linestyle='-.', linewidth=1,
                   label=f'-2SD')
        ax.axhline(y=upper_1sd, color='green', linestyle=':', linewidth=0.8,
                   label=f'+1SD')
        ax.axhline(y=lower_1sd, color='green', linestyle=':', linewidth=0.8,
                   label=f'-1SD')

    # 获取触发点的索引和规则
    triggered_indices: Dict[int, List[str]] = {}
    for result in engine_result.triggered_rules:
        if result.triggered:
            for point in result.triggered_points:
                idx = point.get('index', point.get('point_index', 0))
                if idx not in triggered_indices:
                    triggered_indices[idx] = []
                triggered_indices[idx].append(result.rule_name)

    # 绘制数据点
    x_indices = list(range(len(values)))
    for i, val in enumerate(values):
        if i in triggered_indices:
            ax.scatter(i, val, color='red', s=100, zorder=5, marker='o',
                       edgecolors='darkred', linewidths=2)
        else:
            ax.scatter(i, val, color='green', s=40, zorder=4, marker='o')

    # 连接数据点
    ax.plot(x_indices, values, 'b-', linewidth=0.8, alpha=0.7)

    # 标注失控点
    for idx, rules in triggered_indices.items():
        rule_label = '/'.join(rules)
        ax.annotate(
            rule_label,
            xy=(idx, values[idx]),
            xytext=(5, 5),
            textcoords='offset points',
            fontsize=7,
            color='red',
            fontweight='bold',
        )

    ax.set_xlim(-0.5, len(values) - 0.5)
    ax.set_xlabel('Measurement Point', fontsize=10)
    ax.set_ylabel(f'{batch.test_code} ({batch.level.value})', fontsize=10)
    ax.set_title('Levey-Jennings Control Chart', fontsize=11, fontweight='bold')
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(True, alpha=0.3)


def _plot_rule_status_panel(
    ax,
    engine_result: EngineResult,
    n_points: int,
    mean: float,
    sd: float,
) -> None:
    """绘制各规则状态面板"""
    ax.set_xlim(-0.5, n_points - 0.5)
    ax.set_ylim(0, 10)
    ax.axis('off')

    # 定义所有规则及其描述
    all_rules = [
        ('12s', '单次超过±2SD'),
        ('13s', '连续3次超过±3SD'),
        ('22s', '2次>+2SD 且 2次<-2SD'),
        ('R4s', '相邻2次相差>4SD'),
        ('4s', '连续4次>±1SD'),
        ('10x', '连续10次在均值同侧'),
    ]

    rule_triggered = {r.rule_name: r.triggered for r in engine_result.triggered_rules}

    # 绘制每个规则的状态
    y_positions = np.linspace(8.5, 1.5, len(all_rules))
    bar_height = 0.8

    for i, (rule_code, rule_desc) in enumerate(all_rules):
        y = y_positions[i]
        triggered = rule_triggered.get(rule_code, False)

        # 规则代码框
        color = '#dc3545' if triggered else '#28a745'
        bbox_props = dict(boxstyle="round,pad=0.3", facecolor=color, alpha=0.8)
        ax.text(0.3, y, rule_code, transform=ax.transData,
                fontsize=10, fontweight='bold', ha='center', va='center',
                color='white', bbox=bbox_props)

        # 规则描述
        ax.text(1.5, y, rule_desc, transform=ax.transData,
                fontsize=9, ha='left', va='center')

        # 状态指示
        status_text = '触发' if triggered else '未触发'
        status_color = '#dc3545' if triggered else '#6c757d'
        ax.text(n_points - 0.5, y, status_text, transform=ax.transData,
                fontsize=9, fontweight='bold', ha='right', va='center',
                color=status_color)

    ax.set_title('Rule Status', fontsize=11, fontweight='bold', pad=5)


def plot_rule_comparison(
    batches: List[QCBatch],
    engine_results: List[EngineResult],
    figsize: Optional[Tuple[float, float]] = None,
) -> plt.Figure:
    """对比多个批次的Westgard规则判读结果

    Args:
        batches: 质控批次列表
        engine_results: 对应的规则引擎结果列表
        figsize: 图表大小

    Returns:
        matplotlib.Figure: 对比面板Figure对象
    """
    n = len(batches)
    if figsize is None:
        figsize = (12, 4 * n)

    fig, axes = plt.subplots(n, 1, figsize=figsize, squeeze=False)

    for i, (batch, result) in enumerate(zip(batches, engine_results)):
        ax = axes[i, 0]
        mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
        sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

        _plot_lj_main(ax, batch, result, mean, sd)

    plt.tight_layout()
    return fig


def plot_triggered_rules_detail(
    batch: QCBatch,
    engine_result: EngineResult,
    figsize: Tuple[float, float] = (14, 10),
) -> plt.Figure:
    """详细展示每个触发规则的判读细节

    Args:
        batch: 质控批次
        engine_result: 规则引擎判读结果
        figsize: 图表大小

    Returns:
        matplotlib.Figure: 规则详情Figure对象
    """
    triggered = [r for r in engine_result.triggered_rules if r.triggered]

    if not triggered:
        # 无触发规则时返回空图
        fig, ax = plt.subplots(figsize=figsize)
        ax.text(0.5, 0.5, '所有规则均在控', transform=ax.transAxes,
                fontsize=14, ha='center', va='center', color='green')
        ax.axis('off')
        return fig

    n_rules = len(triggered)
    figsize = (14, 3 * n_rules + 2)

    fig = plt.figure(figsize=figsize)
    gs = gridspec.GridSpec(n_rules + 1, 1, height_ratios=[1] * n_rules + [0.5])

    # 获取统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)
    values = batch.get_values()

    for i, rule_result in enumerate(triggered):
        ax = fig.add_subplot(gs[i])

        # 绘制控制图
        ax.axhline(y=mean, color='black', linestyle='-', linewidth=1)
        if sd > 0:
            ax.axhline(y=mean + 2 * sd, color='orange', linestyle='-.', linewidth=0.8)
            ax.axhline(y=mean - 2 * sd, color='orange', linestyle='-.', linewidth=0.8)
            ax.axhline(y=mean + 3 * sd, color='red', linestyle='--', linewidth=0.8)
            ax.axhline(y=mean - 3 * sd, color='red', linestyle='--', linewidth=0.8)

        # 标注触发点
        for point in rule_result.triggered_points:
            idx = point.get('index', point.get('point_index', 0))
            ax.scatter(idx, values[idx], color='red', s=100, zorder=5,
                       marker='o', edgecolors='darkred', linewidths=2)
            ax.annotate(f"{rule_result.rule_name} @ #{idx}",
                        xy=(idx, values[idx]),
                        xytext=(5, 5),
                        textcoords='offset points',
                        fontsize=8, color='red')

        # 绘制数据点
        x_indices = list(range(len(values)))
        ax.plot(x_indices, values, 'b-', linewidth=0.8, alpha=0.7)
        for j, val in enumerate(values):
            if j not in [p.get('index', p.get('point_index', 0)) for p in rule_result.triggered_points]:
                ax.scatter(j, val, color='green', s=30, zorder=4)

        # 设置标题
        alert_str = 'CRITICAL' if rule_result.alert_level == AlertLevel.CRITICAL else 'WARNING'
        ax.set_title(f"{rule_result.rule_name} - {alert_str}: {rule_result.description}",
                     fontsize=10, fontweight='bold', color='red')
        ax.set_xlabel('Point Index')
        ax.set_ylabel('Value')
        ax.grid(True, alpha=0.3)
        ax.set_xlim(-0.5, len(values) - 0.5)

    plt.tight_layout()
    return fig


def _calculate_mean(batch: QCBatch) -> float:
    """计算批次均值"""
    values = batch.get_values()
    return sum(values) / len(values) if values else 0.0


def _calculate_sd(batch: QCBatch, mean: float) -> float:
    """计算批次标准差"""
    values = batch.get_values()
    if len(values) < 2:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return variance ** 0.5