"""13s规则单元测试"""
import pytest
from datetime import datetime

from src.data.models import QCBatch, QCResult, QCLevel, AlertLevel
from src.rules.rule_13s import check_13s


class TestRule13s:
    """13s规则测试"""

    def test_normal_batch_not_triggered(self):
        """正常批次不应触发13s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成20个在控点（在±3SD内）
        for i in range(20):
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=4.5 + (i % 5 - 2) * 0.05,  # 在±3SD内波动
                unit="mmol/L",
                collect_time=datetime(2026, 6, 1, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        rule_result = check_13s(batch)

        assert rule_result.triggered is False
        assert rule_result.alert_level == AlertLevel.INFO
        assert len(rule_result.triggered_points) == 0

    def test_three_consecutive_points_exceed_3sd_positive(self):
        """连续3点超过+3SD应触发13s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成17个正常点
        for i in range(17):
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

        # 连续3个点超过+3SD（4.5 + 3*0.2 = 5.1）
        for val in [5.11, 5.12, 5.13]:
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=val,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 2, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        rule_result = check_13s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.CRITICAL
        assert len(rule_result.triggered_points) >= 3

    def test_three_consecutive_points_exceed_3sd_negative(self):
        """连续3点低于-3SD应触发13s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成17个正常点
        for i in range(17):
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

        # 连续3个点低于-3SD（4.5 - 3*0.2 = 3.9）
        for val in [3.88, 3.87, 3.86]:
            result = QCResult(
                instrument_id="TEST",
                test_code="K",
                level=QCLevel.MEDIUM,
                value=val,
                unit="mmol/L",
                collect_time=datetime(2026, 6, 2, 8, 0, 0),
                lot_number="LOT001",
            )
            batch.add_result(result)

        rule_result = check_13s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.CRITICAL

    def test_three_points_not_consecutive(self):
        """3个点但不连续不应触发13s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成17个正常点
        for i in range(17):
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

        # 第18、19、20个点分别超过+3SD，但中间有正常点
        # 点18超过+3SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.11, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        # 点19正常
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.5, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))
        # 点20超过+3SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.12, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 10, 0, 0),
            lot_number="LOT001",
        ))
        # 再加一个超过+3SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.13, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 11, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_13s(batch)

        # 没有连续3个点超过±3SD，不应触发
        assert rule_result.triggered is False

    def test_less_than_3_triggered_points(self):
        """只有2个点超过±3SD不应触发"""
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

        # 只有2个点超过+3SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.11, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.12, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_13s(batch)

        assert rule_result.triggered is False

    def test_mixed_direction_not_triggered(self):
        """混向（有的超过+3SD有的低于-3SD）不应触发13s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成17个正常点
        for i in range(17):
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

        # 连续3个点，但方向不同
        # 2个超过+3SD，1个低于-3SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.11, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=5.12, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=3.88, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 10, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_13s(batch)

        # 13s规则要求同向，不应触发
        assert rule_result.triggered is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])