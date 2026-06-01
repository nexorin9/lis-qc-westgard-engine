"""22s规则单元测试"""
import pytest
from datetime import datetime

from src.data.models import QCBatch, QCResult, QCLevel, AlertLevel
from src.rules.rule_22s import check_22s


class TestRule22s:
    """22s规则测试"""

    def test_normal_batch_not_triggered(self):
        """正常批次不应触发22s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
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

        rule_result = check_22s(batch)

        assert rule_result.triggered is False
        assert rule_result.alert_level == AlertLevel.INFO
        assert len(rule_result.triggered_points) == 0

    def test_22s_high_low_pattern(self):
        """22s规则：连续2高+连续2低模式应触发（高-高-低-低）"""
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

        # 连续2个点超过+2SD（4.5 + 2.2*0.2 = 4.94）
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.96, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.97, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))

        # 连续2个点低于-2SD（4.5 - 2.2*0.2 = 4.06）
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.04, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 10, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.03, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 11, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_22s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.CRITICAL
        assert len(rule_result.triggered_points) == 4

    def test_22s_low_high_pattern(self):
        """22s规则：连续2低+连续2高模式应触发（低-低-高-高）"""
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

        # 连续2个点低于-2SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.03, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.04, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))

        # 连续2个点超过+2SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.96, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 10, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.97, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 11, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_22s(batch)

        assert rule_result.triggered is True
        assert rule_result.alert_level == AlertLevel.CRITICAL

    def test_only_two_high_points(self):
        """只有2个高值点不应触发22s规则"""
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

        # 只有2个点超过+2SD，但没有2个低于-2SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.96, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.97, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_22s(batch)

        assert rule_result.triggered is False

    def test_non_consecutive_high_points(self):
        """高值点不连续不应触发22s规则"""
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST",
            test_code="K",
            level=QCLevel.MEDIUM,
            results=[],
            mean=4.5,
            sd=0.2,
        )

        # 生成16个正常点
        for i in range(16):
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

        # 第17个点超过+2SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.96, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 8, 0, 0),
            lot_number="LOT001",
        ))
        # 第18个点正常
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.5, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 9, 0, 0),
            lot_number="LOT001",
        ))
        # 第19个点超过+2SD（不连续）
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.97, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 10, 0, 0),
            lot_number="LOT001",
        ))
        # 第20个点超过-2SD
        batch.add_result(QCResult(
            instrument_id="TEST", test_code="K", level=QCLevel.MEDIUM,
            value=4.04, unit="mmol/L",
            collect_time=datetime(2026, 6, 2, 11, 0, 0),
            lot_number="LOT001",
        ))

        rule_result = check_22s(batch)

        # 没有连续2高2低，不应触发
        assert rule_result.triggered is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])