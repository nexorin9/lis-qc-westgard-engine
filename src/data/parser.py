"""LIS质控数据解析器 - 支持CSV和Excel格式"""
import csv
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Optional

import pandas as pd

from .models import QCLevel, QCResult


class QCDataParseError(Exception):
    """质控数据解析错误"""
    pass


class QCDataParser:
    """质控数据解析器

    支持CSV和Excel格式的LIS质控数据文件解析，
    自动识别文件格式并验证字段完整性。
    """

    # 必填字段及类型映射
    REQUIRED_FIELDS = {
        "instrument_id": str,
        "test_code": str,
        "level": str,  # L/M/H
        "value": float,
        "unit": str,
        "collect_time": str,  # 解析为datetime
    }

    # 可选字段
    OPTIONAL_FIELDS = ["lot_number", "expires_time"]

    # 字段别名映射（支持不同数据源的不同列名）
    FIELD_ALIASES = {
        "instrument_id": ["instrument_id", "instrument", "device_id", "equip_id"],
        "test_code": ["test_code", "test_code", "item_code", "code"],
        "level": ["level", "level", "qc_level", "level_code"],
        "value": ["value", "value", "result", "qc_value"],
        "unit": ["unit", "unit", "unit"],
        "collect_time": ["collect_time", "collect_time", "test_time", "measure_time"],
        "lot_number": ["lot_number", "lot", "batch"],
    }

    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path
        self.errors = []

    def parse_file(self, file_path: str) -> list:
        """解析质控数据文件

        Args:
            file_path: 文件路径

        Returns:
            QCResult列表

        Raises:
            QCDataParseError: 解析错误
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return self._parse_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            return self._parse_excel(file_path)
        else:
            raise QCDataParseError(f"不支持的文件格式: {suffix}，仅支持CSV或Excel")

    def parse_csv(self, csv_content: str) -> list:
        """解析CSV字符串内容

        Args:
            csv_content: CSV格式字符串

        Returns:
            QCResult列表
        """
        return self._parse_csv_content(csv_content)

    def parse_dataframe(self, df: pd.DataFrame) -> list:
        """解析Pandas DataFrame

        Args:
            df: 包含质控数据的DataFrame

        Returns:
            QCResult列表
        """
        return self._parse_dataframe(df)

    def _parse_csv(self, file_path: str) -> list:
        """解析CSV文件"""
        try:
            df = pd.read_csv(file_path)
            return self._parse_dataframe(df)
        except Exception as e:
            raise QCDataParseError(f"CSV文件解析失败: {file_path}, 错误: {e}")

    def _parse_excel(self, file_path: str) -> list:
        """解析Excel文件"""
        try:
            df = pd.read_excel(file_path)
            return self._parse_dataframe(df)
        except Exception as e:
            raise QCDataParseError(f"Excel文件解析失败: {file_path}, 错误: {e}")

    def _parse_csv_content(self, csv_content: str) -> list:
        """解析CSV字符串内容"""
        try:
            df = pd.read_csv(StringIO(csv_content))
            return self._parse_dataframe(df)
        except Exception as e:
            raise QCDataParseError(f"CSV内容解析失败: {e}")

    def _parse_dataframe(self, df: pd.DataFrame) -> list:
        """解析DataFrame为核心数据结构"""
        self.errors = []
        results = []

        # 标准化列名
        df = self._normalize_columns(df)

        # 验证必填字段
        missing_fields = self._validate_required_fields(df)
        if missing_fields:
            raise QCDataParseError(f"缺少必填字段: {', '.join(missing_fields)}")

        # 逐行解析
        for idx, row in df.iterrows():
            try:
                qc_result = self._parse_row(row)
                results.append(qc_result)
            except Exception as e:
                self.errors.append(f"第{idx+1}行解析错误: {e}")

        if not results and self.errors:
            raise QCDataParseError(f"所有行解析失败: {'; '.join(self.errors[:3])}")

        return results

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化列名，处理别名"""
        rename_map = {}

        # 检查每列并映射到标准名称
        for std_name, aliases in self.FIELD_ALIASES.items():
            for alias in aliases:
                if alias in df.columns:
                    rename_map[alias] = std_name
                    break

        if rename_map:
            df = df.rename(columns=rename_map)

        return df

    def _validate_required_fields(self, df: pd.DataFrame) -> list:
        """验证必填字段是否存在"""
        missing = []
        for field in self.REQUIRED_FIELDS:
            if field not in df.columns:
                missing.append(field)
        return missing

    def _parse_row(self, row: pd.Series) -> QCResult:
        """解析单行数据"""
        # 解析level
        level_str = str(row["level"]).strip().upper()
        if level_str not in ["L", "M", "H"]:
            raise ValueError(f"无效的质控级别: {level_str}，应为L/M/H之一")
        level = QCLevel(level_str)

        # 解析collect_time
        collect_time_str = str(row["collect_time"])
        collect_time = self._parse_datetime(collect_time_str)

        # 解析value
        try:
            value = float(row["value"])
        except (ValueError, TypeError):
            raise ValueError(f"无效的测量值: {row['value']}")

        # 可选字段
        lot_number = str(row.get("lot_number", "")) if pd.notna(row.get("lot_number")) else ""

        return QCResult(
            instrument_id=str(row["instrument_id"]),
            test_code=str(row["test_code"]),
            level=level,
            value=value,
            unit=str(row["unit"]),
            collect_time=collect_time,
            lot_number=lot_number,
        )

    def _parse_datetime(self, time_str: str) -> datetime:
        """解析时间字符串，支持多种格式"""
        time_str = time_str.strip()

        # 尝试多种日期格式
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y%m%d %H:%M:%S",
            "%Y%m%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue

        # 尝试pandas解析
        try:
            return pd.to_datetime(time_str).to_pydatetime()
        except Exception:
            raise ValueError(f"无法解析时间格式: {time_str}")


def parse_qc_file(file_path: str) -> list:
    """快捷函数：解析质控数据文件"""
    parser = QCDataParser()
    return parser.parse_file(file_path)


def parse_qc_csv(csv_content: str) -> list:
    """快捷函数：解析CSV字符串"""
    parser = QCDataParser()
    return parser.parse_csv(csv_content)