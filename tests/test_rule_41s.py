"""41s规则单元测试"""
import pytest
from datetime import datetime
from src.data.models import QCBatch, QCResult, QCLevel
from src.rules.rule_41s import check_41s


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


class TestRule41s:
    """41s规则测试"""

    def test_no_trigger_all_above_mean(self):
        """测试：4个点都在均值+1SD以内，不触发"""
        results = [make_result(101.0, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_41s(batch)
        assert result.triggered is False

    def test_trigger_4_consecutive_above_1sd(self):
        """测试：连续4个点高于均值+1SD，触发41s"""
        results = [make_result(101.5, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_41s(batch)
        assert result.triggered is True
        assert result.alert_level.value == "WARNING"

    def test_trigger_4_consecutive_below_1sd(self):
        """测试：连续4个点低于均值-1SD，触发41s"""
        results = [make_result(98.5, i) for i in range(1, 11)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = check_41s(batch)
        assert result.triggered is True
        assert result.alert_level.value == "WARNING"

    def test_no_trigger_4_alternating_sides(self):
        """测试：4个点交替高低，不触发"""
        # 高-低-高-低交替
        results = [
            make_result(101.5, 1),
            make_result(98.5, 2),
            make_result(101.5, 3),
            make_result(98.5, 4),
            make_result(101.5, 5),
            make_result(98.5, 6),
            make_result(101.5, 7),
            make_result(98.5, 8),
            make_result(101.5, 9),
            make_result(98.5, 10),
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
        result = check_41s(batch)
        assert result.triggered is False

    def test_no_trigger_3_consecutive_above(self):
        """测试：只有连续3个点高于+1SD，不触发"""
        results = (
            [make_result(100.5, i) for i in range(1, 6)] +
            [make_result(101.5, i) for i in range(6, 9)] +  # 只有3个连续高于+1SD
            [make_result(100.5, i) for i in range(9, 11)]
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
        result = check_41s(batch)
        assert result.triggered is False

    def test_sd_zero_no_trigger(self):
        """测试：SD为0时返回未失控"""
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
        result = check_41s(batch)
        assert result.triggered is False
        assert "SD为0" in result.reason


if __name__ == "__main__":
    pytest.main([__file__, "-v"])