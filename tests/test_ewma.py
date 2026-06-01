"""EWMA控制图计算模块测试"""
import pytest
from src.charts.ewma import EWMAChart, EWMAResult, calculate_ewma_from_batch


class TestEWMAChart:
    """EWMA计算器测试"""

    def test_ewma_basic_calculation(self):
        """测试基本EWMA计算"""
        # 在控数据：所有值接近均值
        values = [10.0, 10.1, 9.9, 10.05, 9.95, 10.0, 10.1, 9.9]
        chart = EWMAChart(lambda_=0.2)
        result = chart.calculate(values, center_line=10.0, sigma=0.1)

        assert len(result.ewma_values) == len(values)
        assert result.center_line == 10.0
        assert result.ucl > result.center_line
        assert result.lcl < result.center_line
        # 在控数据应该没有失控点
        assert len(result.out_of_control_indices) == 0

    def test_ewma_with_out_of_control_point(self):
        """测试带有失控点的EWMA计算"""
        # 最后一个值超出控制限
        values = [10.0, 10.1, 9.9, 10.05, 9.95, 10.0, 10.1, 10.5]
        chart = EWMAChart(lambda_=0.2)
        result = chart.calculate(values, center_line=10.0, sigma=0.1)

        assert len(result.out_of_control_indices) > 0

    def test_ewma_control_limits(self):
        """测试EWMA控制限计算"""
        chart = EWMAChart(lambda_=0.2, l_value=3.0)
        # lambda=0.2, l=3 时，控制限因子 = 3 * sigma * sqrt(0.2 / 1.8)
        # = 3 * 0.1 * sqrt(0.111...) = 0.3 * 0.333... = 0.1
        result = chart.calculate([10.0] * 5, center_line=10.0, sigma=0.1)

        # 控制限应为 center_line +/- 0.1
        assert abs(result.ucl - 10.1) < 0.0001
        assert abs(result.lcl - 9.9) < 0.0001

    def test_ewma_empty_observations_raises(self):
        """测试空观测值列表抛出异常"""
        chart = EWMAChart()
        with pytest.raises(ValueError, match="observations cannot be empty"):
            chart.calculate([], center_line=10.0, sigma=0.1)

    def test_ewma_invalid_lambda_raises(self):
        """测试无效lambda值抛出异常"""
        with pytest.raises(ValueError, match="lambda_ must be in"):
            EWMAChart(lambda_=0)
        with pytest.raises(ValueError, match="lambda_ must be in"):
            EWMAChart(lambda_=1.5)

    def test_ewma_invalid_sigma_raises(self):
        """测试无效sigma值抛出异常"""
        chart = EWMAChart()
        with pytest.raises(ValueError, match="sigma must be positive"):
            chart.calculate([10.0], center_line=10.0, sigma=0)

    def test_ewma_different_lambda_values(self):
        """测试不同lambda值的EWMA计算"""
        values = [10.0, 10.5, 10.0, 10.5, 10.0]
        center_line = 10.0
        sigma = 0.2

        # lambda较小更敏感
        chart_low = EWMAChart(lambda_=0.1)
        result_low = chart_low.calculate(values, center_line, sigma)

        # lambda较大不太敏感
        chart_high = EWMAChart(lambda_=0.3)
        result_high = chart_high.calculate(values, center_line, sigma)

        # 低lambda的控制限范围更窄
        range_low = result_low.ucl - result_low.lcl
        range_high = result_high.ucl - result_high.lcl
        assert range_low < range_high

    def test_ewma_sensitivity_description(self):
        """测试灵敏度描述"""
        chart_low = EWMAChart(lambda_=0.1)
        assert "高灵敏" in chart_low.get_shift_detection_sensitivity()

        chart_mid = EWMAChart(lambda_=0.2)
        assert "中等" in chart_mid.get_shift_detection_sensitivity()

    def test_ewma_index_out_of_range_raises(self):
        """测试索引越界抛出异常"""
        chart = EWMAChart()
        result = chart.calculate([10.0, 10.1], center_line=10.0, sigma=0.1)
        with pytest.raises(IndexError):
            chart.is_out_of_control(result, 10)

    def test_ewma_single_observation(self):
        """测试单个观测值"""
        values = [10.5]
        chart = EWMAChart(lambda_=0.2)
        result = chart.calculate(values, center_line=10.0, sigma=0.1)

        assert len(result.ewma_values) == 1
        # 第一个EWMA值应该接近但不完全等于初始值（由于初始ewma=center_line）

    def test_calculate_ewma_from_batch_auto_mean(self):
        """测试从批次数据自动计算均值和标准差"""
        values = [10.0, 10.2, 9.8, 10.1, 9.9]
        result = calculate_ewma_from_batch(values, lambda_=0.2)

        assert len(result.ewma_values) == len(values)
        assert abs(result.center_line - 10.0) < 0.001

    def test_ewma_10x_rule_scenario(self):
        """测试10x规则场景（连续10次在同一侧）"""
        # 连续10次在均值上方
        values = [10.5] * 10 + [10.0]
        chart = EWMAChart(lambda_=0.2)
        result = chart.calculate(values, center_line=10.0, sigma=0.1)

        # 检查是否有失控点（EWMA会逐渐累积偏差）
        assert len(result.out_of_control_indices) > 0

    def test_ewma_result_fields(self):
        """测试EWMAResult包含所有必要字段"""
        values = [10.0, 10.1, 9.9]
        chart = EWMAChart(lambda_=0.2)
        result = chart.calculate(values, center_line=10.0, sigma=0.1)

        assert hasattr(result, 'ewma_values')
        assert hasattr(result, 'center_line')
        assert hasattr(result, 'ucl')
        assert hasattr(result, 'lcl')
        assert hasattr(result, 'sigma')
        assert hasattr(result, 'lambda_')
        assert hasattr(result, 'l_value')
        assert hasattr(result, 'observations')
        assert hasattr(result, 'out_of_control_indices')
