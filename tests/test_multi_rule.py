"""测试Westgard多规则可视化面板"""
import pytest
import matplotlib
matplotlib.use('Agg')  # 使用非GUI后端

from datetime import datetime
from src.data.models import QCBatch, QCResult, QCLevel
from src.rules.engine import evaluate_batch, OutOfControlLevel
from src.charts.multi_rule import (
    plot_multi_rule_panel,
    plot_rule_comparison,
    plot_triggered_rules_detail,
)


def create_sample_batch() -> QCBatch:
    """创建示例批次"""
    batch = QCBatch(
        batch_id="TEST-001",
        instrument_id="INS-001",
        test_code="K",
        level=QCLevel.MEDIUM,
        mean=4.5,
        sd=0.15,
    )

    # 添加正常在控数据
    values = [4.52, 4.48, 4.55, 4.47, 4.53, 4.49, 4.51, 4.50]
    for i, v in enumerate(values):
        result = QCResult(
            instrument_id="INS-001",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=v,
            unit="mmol/L",
            collect_time=datetime(2026, 6, 1, 8, i),
        )
        batch.add_result(result)

    return batch


def create_out_of_control_batch() -> QCBatch:
    """创建包含失控数据的批次"""
    batch = QCBatch(
        batch_id="TEST-002",
        instrument_id="INS-001",
        test_code="K",
        level=QCLevel.MEDIUM,
        mean=4.5,
        sd=0.15,
    )

    # 12s失控：单次超过2SD
    values = [4.52, 4.85, 4.48, 4.55, 4.47, 4.53, 4.49, 4.51]
    for i, v in enumerate(values):
        result = QCResult(
            instrument_id="INS-001",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=v,
            unit="mmol/L",
            collect_time=datetime(2026, 6, 1, 8, i),
        )
        batch.add_result(result)

    return batch


def test_multi_rule_panel_normal():
    """测试正常批次的可视化面板"""
    batch = create_sample_batch()
    result = evaluate_batch(batch)

    fig = plot_multi_rule_panel(batch, result)
    assert fig is not None
    assert len(fig.axes) == 3  # 汇总、主图、规则面板


def test_multi_rule_panel_out_of_control():
    """测试失控批次的可视化面板"""
    batch = create_out_of_control_batch()
    result = evaluate_batch(batch)

    fig = plot_multi_rule_panel(batch, result)
    assert fig is not None

    # 验证状态栏显示失控
    summary_ax = fig.axes[0]
    # 检查是否有红色警告文字
    texts = [t.get_text() for t in summary_ax.texts]
    has_out_of_control = any('失控' in t or 'Out of Control' in t for t in texts)
    assert has_out_of_control


def test_rule_comparison():
    """测试多批次对比"""
    batch1 = create_sample_batch()
    batch2 = create_out_of_control_batch()

    result1 = evaluate_batch(batch1)
    result2 = evaluate_batch(batch2)

    fig = plot_rule_comparison([batch1, batch2], [result1, result2])
    assert fig is not None
    assert len(fig.axes) == 2


def test_triggered_rules_detail_normal():
    """测试正常批次的规则详情（无触发）"""
    batch = create_sample_batch()
    result = evaluate_batch(batch)

    fig = plot_triggered_rules_detail(batch, result)
    assert fig is not None


def test_triggered_rules_detail_out_of_control():
    """测试失控批次的规则详情"""
    batch = create_out_of_control_batch()
    result = evaluate_batch(batch)

    fig = plot_triggered_rules_detail(batch, result)
    assert fig is not None
    # 应该有触发的规则
    assert result.critical_count > 0 or result.warning_count > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])