"""模拟LIS质控数据生成器 - 用于测试和演示"""
import random
from datetime import datetime, timedelta
from typing import List, Optional

from .models import QCLevel, QCResult, QCBatch


class QCSimulator:
    """质控数据模拟器

    生成模拟LIS质控数据，包含：
    - 正常在控数据
    - 各类失控数据（12s、13s、22s、R4s、41s、10x）
    - 边界案例数据
    """

    def __init__(
        self,
        instrument_id: str = "INST001",
        test_code: str = "K",
        level: QCLevel = QCLevel.MEDIUM,
        unit: str = "mmol/L",
        mean: float = 4.5,
        sd: float = 0.2,
        lot_number: str = "LOT2026001",
    ):
        self.instrument_id = instrument_id
        self.test_code = test_code
        self.level = level
        self.unit = unit
        self.mean = mean
        self.sd = sd
        self.lot_number = lot_number
        self._rng = random.Random(42)  # 固定种子保证可复现性

    def set_seed(self, seed: int) -> None:
        """设置随机种子"""
        self._rng = random.Random(seed)

    def _next_time(self, base_time: Optional[datetime], interval_hours: int = 8) -> datetime:
        """生成下一个测量时间"""
        if base_time is None:
            base_time = datetime(2026, 6, 1, 8, 0, 0)
        return base_time + timedelta(hours=interval_hours)

    def generate_normal(
        self,
        n_points: int = 20,
        interval_hours: int = 8,
        start_time: Optional[datetime] = None,
    ) -> QCBatch:
        """生成正常在控数据（满足正态分布，约99.7%在3SD内）

        Args:
            n_points: 测量点数量
            interval_hours: 测量间隔（小时）
            start_time: 起始时间

        Returns:
            QCBatch: 正常在控批次
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        for _ in range(n_points):
            # 生成符合正态分布的随机值
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time, interval_hours)

        return batch

    def generate_12s(self, start_time: Optional[datetime] = None) -> QCBatch:
        """12s rule OOC: single measurement exceeds mean +/- 2SD

        Generates 19 normal points + 1 point exceeding +2SD
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 19 normal points
        for _ in range(19):
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 第20个点超过+2SD（约2.9mmol/L，本例中为约4.9）
        outlier_value = self.mean + 2.2 * self.sd  # 稍微超过2SD
        result = QCResult(
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            value=outlier_value,
            unit=self.unit,
            collect_time=current_time,
            lot_number=self.lot_number,
        )
        batch.add_result(result)

        return batch

    def generate_13s(self, start_time: Optional[datetime] = None) -> QCBatch:
        """13s rule OOC: 3 consecutive measurements exceed mean +/- 3SD

        Generates 17 normal points + 3 consecutive points exceeding +3SD
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 17 normal points
        for _ in range(17):
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 连续3个点超过+3SD（约4.5+3*0.2=5.1）
        for _ in range(3):
            outlier_value = self.mean + 3.2 * self.sd
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=outlier_value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        return batch

    def generate_22s(self, start_time: Optional[datetime] = None) -> QCBatch:
        """22s rule OOC: 2 consecutive above +2SD and 2 consecutive below -2SD

        Pattern A: high then low
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 17 normal points
        for _ in range(17):
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 连续2个点超过+2SD
        for _ in range(2):
            outlier_value = self.mean + 2.3 * self.sd
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=outlier_value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 连续2个点超过-2SD
        for _ in range(2):
            outlier_value = self.mean - 2.3 * self.sd
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=outlier_value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        return batch

    def generate_r4s(self, start_time: Optional[datetime] = None) -> QCBatch:
        """R4s rule OOC: 2 consecutive measurements differ by more than 4SD

        Pattern: one high, one low, difference exceeds 4SD
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 19 normal points
        for _ in range(19):
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 第20个点：高出+2SD
        high_value = self.mean + 2.3 * self.sd
        result = QCResult(
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            value=high_value,
            unit=self.unit,
            collect_time=current_time,
            lot_number=self.lot_number,
        )
        batch.add_result(result)
        current_time = self._next_time(current_time)

        # 第21个点：低出-2SD，差值超过4SD
        low_value = self.mean - 2.3 * self.sd
        result = QCResult(
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            value=low_value,
            unit=self.unit,
            collect_time=current_time,
            lot_number=self.lot_number,
        )
        batch.add_result(result)

        return batch

    def generate_41s(self, start_time: Optional[datetime] = None) -> QCBatch:
        """41s rule OOC: 4 consecutive measurements exceed mean +1SD or 4 consecutive below -1SD

        Pattern: 4 consecutive above +1SD
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 16 normal points
        for _ in range(16):
            value = self._rng.gauss(self.mean, self.sd)
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        # 连续4个点超过+1SD（约4.7）
        for _ in range(4):
            outlier_value = self.mean + 1.3 * self.sd
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=outlier_value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        return batch

    def generate_10x(self, start_time: Optional[datetime] = None) -> QCBatch:
        """10x rule OOC: 10 consecutive measurements fall on same side of mean

        Pattern: 10 points above mean
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 10 consecutive points above mean
        for _ in range(10):
            # 值在mean到mean+1SD之间，确保在同一侧
            value = self.mean + abs(self._rng.gauss(0.3 * self.sd, 0.2 * self.sd))
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        return batch

    def generate_boundary(self, start_time: Optional[datetime] = None) -> QCBatch:
        """Boundary case data: values close to but not triggering alert

        Generates 20 points close to 2SD boundary (not triggering)
        """
        batch = QCBatch(
            batch_id=f"BATCH_{self.instrument_id}_{self.test_code}_{self.level.value}",
            instrument_id=self.instrument_id,
            test_code=self.test_code,
            level=self.level,
            mean=self.mean,
            sd=self.sd,
            lot_number=self.lot_number,
        )

        current_time = start_time or datetime(2026, 6, 1, 8, 0, 0)

        # 20 points close to 2SD boundary
        for i in range(20):
            # 在1.9SD附近波动
            sign = 1 if i % 2 == 0 else -1
            value = self.mean + sign * 1.9 * self.sd
            result = QCResult(
                instrument_id=self.instrument_id,
                test_code=self.test_code,
                level=self.level,
                value=value,
                unit=self.unit,
                collect_time=current_time,
                lot_number=self.lot_number,
            )
            batch.add_result(result)
            current_time = self._next_time(current_time)

        return batch


def generate_all_scenarios() -> dict:
    """生成所有场景的模拟数据

    Returns:
        包含所有场景数据的字典
    """
    simulator = QCSimulator()

    return {
        "normal": simulator.generate_normal(),
        "12s": simulator.generate_12s(),
        "13s": simulator.generate_13s(),
        "22s": simulator.generate_22s(),
        "r4s": simulator.generate_r4s(),
        "41s": simulator.generate_41s(),
        "10x": simulator.generate_10x(),
        "boundary": simulator.generate_boundary(),
    }


def batch_to_csv_data(batch: QCBatch) -> List[dict]:
    """将QCBatch转换为CSV格式的字典列表

    Args:
        batch: 质控批次

    Returns:
        CSV格式的字典列表
    """
    rows = []
    for result in batch.results:
        rows.append({
            "instrument_id": result.instrument_id,
            "test_code": result.test_code,
            "level": result.level.value,
            "value": round(result.value, 4),
            "unit": result.unit,
            "collect_time": result.collect_time.strftime("%Y-%m-%d %H:%M:%S"),
            "lot_number": result.lot_number,
        })
    return rows