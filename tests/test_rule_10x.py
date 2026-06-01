"""10x规则单元测试"""
import pytest
from datetime import datetime
from src.data.models import QCBatch, QCResult, QCLevel
from src.rules.rule_10x import check_10x


def make_result(value: float, day: int) -> QCResult:
    """创建测试用QCResult"""
    return QCResult(
        instrument_id="TEST001",
        test_code="GLU",
        level=QCLevel.MEDIUM,
        value=value,
        unit="mg/dL",
        collect_time=datetime(2026, 1, day),
    )


class TestRule10x:
    """10x规则测试"""

    def test_no_trigger_oscillating(self):
        """测试：10个点交替上下，不触发"""
        results = [
            make_result(101.0 if i % 2 == 0 else 99.0, i + 1)
            for i in range(10)
        ]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is False

    def test_trigger_10_consecutive_above(self):
        """测试：连续10个点高于均值，触发10x"""
        results = [make_result(100.5, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is True
        assert result.alert_level.value == "WARNING"

    def test_trigger_10_consecutive_below(self):
        """测试：连续10个点低于均值，触发10x"""
        results = [make_result(99.5, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is True
        assert result.alert_level.value == "WARNING"

    def test_no_trigger_9_consecutive_above(self):
        """测试：只有连续9个点高于均值，不触发"""
        results = (
            [make_result(100.5, i) for i in range(1, 10)] +  # 9个连续高于
            [make_result(99.5, i) for i in range(10, 13)]
        )
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is False

    def test_no_trigger_11_oscillating_with_ends(self):
        """测试：11个点但中间振荡，两端连续10个不触发"""
        # 模式：高高低高低高低高低高低高（前10个振荡）
        results = [
            make_result(101.0 if i % 2 == 0 else 99.0, i + 1)
            for i in range(11)
        ]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is False

    def test_trigger_in_middle_of_12_points(self):
        """测试：12个点中恰好中间10个连续在一侧"""
        # 前2个振荡，后2个振荡，中间10个连续高
        results = (
            [make_result(101.0 if i % 2 == 0 else 99.0, i + 1) for i in range(2)] +
            [make_result(100.5, i) for i in range(3, 13)] +  # 10个连续高于
            [make_result(99.5, i) for i in range(13, 15)]
        )
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_10x(batch)
        assert result.triggered is True
        assert len(result.triggered_points) == 10

    def test_sd_zero_no_crash(self):
        """测试：SD为0时不崩溃"""
        results = [make_result(100.0, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=0.0,
        )
        result = check_10x(batch)
        # 不崩溃，SD为0时只要值都在同一侧就会触发（因为所有值都等于均值）
        # 注意：值为100.0时既不大于也不小于mean，所以不触发
        assert result.triggered is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])