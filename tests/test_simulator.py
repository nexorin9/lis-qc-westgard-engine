"""Test for QCSimulator"""
import pytest
from datetime import datetime

from src.data.simulator import QCSimulator, generate_all_scenarios, batch_to_csv_data
from src.data.models import QCLevel


class TestQCSimulator:
    """Test QCSimulator class"""

    def test_init(self):
        """Test simulator initialization"""
        sim = QCSimulator()
        assert sim.instrument_id == "INST001"
        assert sim.test_code == "K"
        assert sim.level == QCLevel.MEDIUM
        assert sim.mean == 4.5
        assert sim.sd == 0.2

    def test_set_seed(self):
        """Test seed setting"""
        sim = QCSimulator()
        sim.set_seed(123)
        assert sim._rng is not None

    def test_generate_normal(self):
        """Test normal data generation"""
        sim = QCSimulator()
        batch = sim.generate_normal(n_points=10)

        assert batch.batch_id == f"BATCH_{sim.instrument_id}_{sim.test_code}_{sim.level.value}"
        assert len(batch.results) == 10
        assert batch.instrument_id == "INST001"
        assert batch.test_code == "K"

    def test_generate_12s(self):
        """Test 12s OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_12s()

        assert batch.batch_id == f"BATCH_{sim.instrument_id}_{sim.test_code}_{sim.level.value}"
        assert len(batch.results) == 20

        # Last point should exceed +2SD
        last_value = batch.results[-1].value
        upper_2sd = sim.mean + 2 * sim.sd
        assert last_value > upper_2sd, f"Expected {last_value} > {upper_2sd}"

    def test_generate_13s(self):
        """Test 13s OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_13s()

        assert len(batch.results) == 20

        # Last 3 points should exceed +3SD
        for i in range(3):
            value = batch.results[-(3 - i)].value
            upper_3sd = sim.mean + 3 * sim.sd
            assert value > upper_3sd, f"Point {i} from end: {value} <= {upper_3sd}"

    def test_generate_22s(self):
        """Test 22s OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_22s()

        assert len(batch.results) == 21

        # Points 18-19 should exceed +2SD, points 20-21 should exceed -2SD
        upper_2sd = sim.mean + 2 * sim.sd
        lower_2sd = sim.mean - 2 * sim.sd

        assert batch.results[17].value > upper_2sd
        assert batch.results[18].value > upper_2sd
        assert batch.results[19].value < lower_2sd
        assert batch.results[20].value < lower_2sd

    def test_generate_r4s(self):
        """Test R4s OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_r4s()

        assert len(batch.results) == 21

        # Last 2 points should have difference > 4SD
        high_value = batch.results[-2].value
        low_value = batch.results[-1].value
        diff = abs(high_value - low_value)
        assert diff > 4 * sim.sd, f"Expected diff {diff} > {4 * sim.sd}"

    def test_generate_41s(self):
        """Test 41s OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_41s()

        assert len(batch.results) == 20

        # Last 4 points should exceed +1SD
        upper_1sd = sim.mean + 1 * sim.sd
        for i in range(4):
            value = batch.results[-(4 - i)].value
            assert value > upper_1sd, f"Point {i} from end: {value} <= {upper_1sd}"

    def test_generate_10x(self):
        """Test 10x OOC generation"""
        sim = QCSimulator()
        batch = sim.generate_10x()

        assert len(batch.results) == 10

        # All 10 points should be above mean
        for i, result in enumerate(batch.results):
            assert result.value > sim.mean, f"Point {i}: {result.value} <= mean {sim.mean}"

    def test_generate_boundary(self):
        """Test boundary case generation"""
        sim = QCSimulator()
        batch = sim.generate_boundary()

        assert len(batch.results) == 20

        # Points should be close to but not exceeding 2SD
        upper_2sd = sim.mean + 2 * sim.sd
        lower_2sd = sim.mean - 2 * sim.sd
        for i, result in enumerate(batch.results):
            assert result.value < upper_2sd, f"Point {i}: {result.value} >= {upper_2sd}"
            assert result.value > lower_2sd, f"Point {i}: {result.value} <= {lower_2sd}"


class TestHelperFunctions:
    """Test helper functions"""

    def test_generate_all_scenarios(self):
        """Test generate_all_scenarios"""
        scenarios = generate_all_scenarios()

        assert "normal" in scenarios
        assert "12s" in scenarios
        assert "13s" in scenarios
        assert "22s" in scenarios
        assert "r4s" in scenarios
        assert "41s" in scenarios
        assert "10x" in scenarios
        assert "boundary" in scenarios

    def test_batch_to_csv_data(self):
        """Test batch_to_csv_data"""
        sim = QCSimulator()
        batch = sim.generate_normal(n_points=5)

        csv_data = batch_to_csv_data(batch)

        assert len(csv_data) == 5
        assert "instrument_id" in csv_data[0]
        assert "test_code" in csv_data[0]
        assert "level" in csv_data[0]
        assert "value" in csv_data[0]
        assert "unit" in csv_data[0]
        assert "collect_time" in csv_data[0]
        assert "lot_number" in csv_data[0]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])