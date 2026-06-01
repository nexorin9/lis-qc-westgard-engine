"""12s规则单元测试"""
import pytest
from datetime import datetime

from src.data.models import QCBatch, QCResult, QCLevel, AlertLevel
from src.rules.rule_12s import check_12s


class TestRule12s:
    """12s规则测试"""

    def test_normal_batch_not_triggered(self):
        """正常批次不应触发12s规则"""
        batch = QCBatch(
            batch_id="TEST_BATCH",
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成20个在控点（在±2SD内）
        for i in range(20):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5 + (i % 5 - 2) * 0.05,  # 在±2SD内波动
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        rule_result = check_12s(batch)

        assert rule_result.triggered is False
        assert rule_result.alert_level == AlertLevel.INFO
        assert len(rule_result.triggered_points) == 0

    def test_single_point_exceeds_2sd_positive(self):
        """单点超过+2SD应触发12s规则"""
        batch = QCBatch(
            batch_id="TEST_BATCH",
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成19个正常点
        for i in range(19):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        # 第20个点超过+2SD（4.5 + 2.2*0.2 = 4.94）
        result = QCResult(
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=4.94,  # 超过+2SD
            unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        )
        batch.add_result(result)

        rule_result = check_12s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.WARNING
        assert len(rule_result.triggered_points) == 1
        assert rule_result.triggered_points[0]["index"] == 19

    def test_single_point_exceeds_2sd_negative(self):
        """单点低于-2SD应触发12s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成19个正常点
        for i in range(19):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        # 第20个点低于-2SD（4.5 - 2.2*0.2 = 4.06）
        result = QCResult(
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=4.06,  # 低于-2SD
            unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        )
        batch.add_result(result)

        rule_result = check_12s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.WARNING
        assert len(rule_result.triggered_points) == 1

    def test_multiple_points_exceed_2sd(self):
        """多个点超过±2SD应全部记录"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成18个正常点
        for i in range(18):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        # 第19个点超过+2SD
        result1 = QCResult(
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=4.95,
            unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        )
        batch.add_result(result1)

        # 第20个点低于-2SD
        result2 = QCResult(
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=4.05,
            unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 16, 0, 0),
            lot_number="LOT001",
        )
        batch.add_result(result2)

        rule_result = check_12s(batch)

        assert rule_result.triggered is True
        assert len(rule_result.triggered_points) == 2

    def test_point_at_exactly_2sd_boundary(self):
        """刚好在2SD边界不应触发（临界情况）"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 19个正常点
        for i in range(19):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        # 第20个点刚好在+2SD边界（不触发，因为边界条件是 >）
        result = QCResult(
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            value=4.9,  # 4.5 + 2*0.2 = 4.9，刚好等于边界
            unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        )
        batch.add_result(result)

        rule_result = check_12s(batch)

        # 刚好在边界不应触发
        assert rule_result.triggered is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])