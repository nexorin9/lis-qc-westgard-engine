"""R4s规则单元测试"""
import pytest
from datetime import datetime

from src.data.models import QCBatch, QCResult, QCLevel
from src.rules.rule_r4s import check_r4s


def test_r4s_normal():
    """测试正常在控数据 - 连续差值均在4SD范围内"""
    # 构造正常数据：mean=100, sd=2, 相邻差值最大为3 (< 4*sd=8)
    results = [
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 0)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=101.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 4)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=99.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 8)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.5, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 12)),
    ]
    batch = QCBatch(batch_id='TEST_BATCH', instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                   results=results, mean=100.0, sd=2.0)

    result = check_r4s(batch)
    assert result.triggered is False
    assert result.alert_level.value == "INFO"


def test_r4s_triggered():
    """测试触发R4s规则 - 连续2次测量相差超过4SD"""
    # 构造失控数据：相邻差值为9 (> 4*sd=8)
    results = [
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 0)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=109.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 4)),  # 差值9>8
    ]
    batch = QCBatch(batch_id='TEST_BATCH', instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                   results=results, mean=100.0, sd=2.0)

    result = check_r4s(batch)
    assert result.triggered is True
    assert result.alert_level.value == "CRITICAL"
    assert len(result.triggered_points) == 1


def test_r4s_multiple_triggers():
    """测试多处触发R4s规则"""
    # 构造多处触发数据：
    # 点1→点2: diff=10 (>8) 触发
    # 点2→点3: diff=10 (>8) 触发
    # 点3→点4: diff=9 (>8) 触发
    results = [
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 0)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=110.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 4)),  # 差值10>8
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 8)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=91.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 12)),  # 差值9>8
    ]
    batch = QCBatch(batch_id='TEST_BATCH', instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                   results=results, mean=100.0, sd=2.0)

    result = check_r4s(batch)
    assert result.triggered is True
    # 点1→点2差值10>8触发，点2→点3差值10>8触发，点3→点4差值9>8触发，共3组
    assert len(result.triggered_points) == 3


def test_r4s_sd_zero():
    """测试SD为0时的保守处理"""
    results = [
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=100.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 0)),
        QCResult(instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                 value=200.0, unit="mmol/L", collect_time=datetime(2026, 6, 1, 8, 4)),
    ]
    batch = QCBatch(batch_id='TEST_BATCH', instrument_id="INST001", test_code="K", level=QCLevel.MEDIUM,
                   results=results, mean=100.0, sd=0.0)

    result = check_r4s(batch)
    assert result.triggered is False
    assert result.reason == "SD为0，无法判断"