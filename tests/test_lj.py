"""测试Levey-Jennings控制图生成器"""
import pytest
import matplotlib.pyplot as plt
from datetime import datetime

from src.data.models import QCBatch, QCResult, QCLevel
from src.charts.lj import plot_lj_control_chart, plot_lj_with_zones


def create_test_batch(values, mean=None, sd=None):
    """创建测试批次"""
    batch = QCBatch(
        batch_id="TEST-001",
        instrument_id="TEST-INSTR",
        test_code="GLU",
        level=QCLevel.MEDIUM,
        results=[],
        mean=mean,
        sd=sd,
    )
    for i, val in enumerate(values):
        result = QCResult(
            instrument_id="TEST-INSTR",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            value=val,
            unit="mg/dL",
            collect_time=datetime(2024, 1, 1, 8, i),
        )
        batch.add_result(result)
    return batch


class TestLJControlChart:
    """测试基本LJ控制图"""

    def test_plot_normal_batch(self):
        """测试正常在控批次的控制图"""
        values = [100, 102, 99, 101, 98, 100, 103, 99, 101, 100]
        batch = create_test_batch(values, mean=100, sd=2)
        fig = plot_lj_control_chart(batch)
        assert fig is not None
        assert len(fig.axes) == 1
        plt.close(fig)

    def test_plot_with_sd_zero(self):
        """测试SD为0的情况"""
        values = [100] * 10
        batch = create_test_batch(values, mean=100, sd=0)
        fig = plot_lj_control_chart(batch)
        assert fig is not None
        plt.close(fig)

    def test_plot_empty_results(self):
        """测试空结果列表"""
        batch = QCBatch(
            batch_id="EMPTY-001",
            instrument_id="TEST-INSTR",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=[],
            mean=100,
            sd=2,
        )
        fig = plot_lj_control_chart(batch)
        assert fig is not None
        plt.close(fig)

    def test_figure_size(self):
        """测试自定义图表大小"""
        values = [100, 102, 99, 101]
        batch = create_test_batch(values, mean=100, sd=2)
        fig = plot_lj_control_chart(batch, figsize=(10, 5))
        assert fig.get_size_inches()[0] == 10
        assert fig.get_size_inches()[1] == 5
        plt.close(fig)


class TestLJWithZones:
    """测试带颜色区域的LJ图"""

    def test_plot_zones_normal(self):
        """测试带区域控制的控制图"""
        values = [100, 102, 99, 101, 98]
        batch = create_test_batch(values, mean=100, sd=2)
        fig = plot_lj_with_zones(batch)
        assert fig is not None
        plt.close(fig)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])