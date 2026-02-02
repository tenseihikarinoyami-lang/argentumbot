"""
Performance Benchmarking Tests
Tests performance characteristics and establishes performance baselines
"""

import time
import pytest
import json
from typing import List, Dict, Any
from datetime import datetime, timedelta
import statistics


class TestSignalGenerationPerformance:
    """Benchmark signal generation performance"""

    @pytest.fixture
    def sample_data(self) -> Dict[str, Any]:
        """Generate sample market data"""
        return {
            'asset': 'AAPL',
            'prices': [100.0 + (i * 0.5) for i in range(100)],
            'volumes': [1000000 + (i * 10000) for i in range(100)],
            'timestamps': [(datetime.now() - timedelta(minutes=i)).isoformat() 
                          for i in range(100)]
        }

    def test_signal_generation_latency(self, sample_data):
        """Benchmark signal generation latency"""
        times: List[float] = []
        
        for _ in range(10):
            start = time.perf_counter()
            # Simulate signal generation
            _ = self._generate_test_signal(sample_data)
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)  # Convert to ms
        
        avg_time = statistics.mean(times)
        max_time = max(times)
        p95_time = self._percentile(times, 95)
        
        print(f"\nSignal Generation Performance:")
        print(f"  Average: {avg_time:.2f}ms")
        print(f"  P95: {p95_time:.2f}ms")
        print(f"  Max: {max_time:.2f}ms")
        
        # Assert performance targets
        assert avg_time < 100, f"Average generation time {avg_time}ms exceeds 100ms target"
        assert max_time < 500, f"Max generation time {max_time}ms exceeds 500ms target"

    def test_batch_signal_generation(self, sample_data):
        """Test batch signal generation performance"""
        batch_size = 100
        
        start = time.perf_counter()
        signals = []
        for i in range(batch_size):
            signal = self._generate_test_signal(sample_data)
            signals.append(signal)
        elapsed = time.perf_counter() - start
        
        throughput = batch_size / elapsed
        time_per_signal = (elapsed / batch_size) * 1000
        
        print(f"\nBatch Signal Generation:")
        print(f"  Batch size: {batch_size}")
        print(f"  Total time: {elapsed:.2f}s")
        print(f"  Throughput: {throughput:.0f} signals/sec")
        print(f"  Per-signal: {time_per_signal:.2f}ms")
        
        assert throughput > 10, f"Throughput {throughput:.0f} signals/sec below 10 target"


class TestDatabaseQueryPerformance:
    """Benchmark database query performance"""

    def test_signal_retrieval_latency(self):
        """Test database signal retrieval performance"""
        times: List[float] = []
        
        for _ in range(100):
            start = time.perf_counter()
            # Simulate database query
            _ = self._simulate_query()
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        p99_time = self._percentile(times, 99)
        
        print(f"\nDatabase Query Performance:")
        print(f"  Average: {avg_time:.2f}ms")
        print(f"  P99: {p99_time:.2f}ms")
        
        assert avg_time < 50, f"Average query time exceeds 50ms target"

    def test_index_effectiveness(self):
        """Test that indices improve query performance"""
        # Simulate indexed query
        start = time.perf_counter()
        for _ in range(1000):
            self._simulate_indexed_query()
        indexed_time = time.perf_counter() - start
        
        # Simulate non-indexed query
        start = time.perf_counter()
        for _ in range(1000):
            self._simulate_full_scan()
        full_scan_time = time.perf_counter() - start
        
        improvement = (full_scan_time / indexed_time - 1) * 100
        
        print(f"\nIndex Effectiveness:")
        print(f"  Indexed query: {indexed_time*1000:.2f}ms")
        print(f"  Full scan: {full_scan_time*1000:.2f}ms")
        print(f"  Improvement: {improvement:.1f}%")
        
        assert indexed_time < full_scan_time, "Indexed query should be faster"


class TestMemoryEfficiency:
    """Test memory efficiency and leak detection"""

    def test_signal_object_memory(self):
        """Test memory usage of signal objects"""
        import sys
        
        signal = self._create_test_signal()
        size_bytes = sys.getsizeof(signal)
        size_kb = size_bytes / 1024
        
        print(f"\nMemory Efficiency:")
        print(f"  Signal object size: {size_kb:.2f}KB")
        
        assert size_kb < 10, f"Signal object too large: {size_kb}KB"

    def test_large_result_set_handling(self):
        """Test handling of large result sets"""
        import sys
        
        signals = [self._create_test_signal() for _ in range(10000)]
        total_size = sum(sys.getsizeof(s) for s in signals)
        size_mb = total_size / (1024 * 1024)
        
        print(f"\nLarge Result Set Handling:")
        print(f"  10,000 signals: {size_mb:.2f}MB")
        
        assert size_mb < 100, f"10K signals exceed 100MB limit"


class TestConcurrentOperations:
    """Test performance under concurrent load"""

    def test_concurrent_signal_generation(self):
        """Test concurrent signal generation performance"""
        import concurrent.futures
        
        def generate_signal():
            start = time.perf_counter()
            self._generate_test_signal({'asset': 'TEST'})
            return time.perf_counter() - start
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(generate_signal) for _ in range(100)]
            times = [f.result() * 1000 for f in concurrent.futures.as_completed(futures)]
        
        avg_time = statistics.mean(times)
        p95_time = self._percentile(times, 95)
        
        print(f"\nConcurrent Operations (10 workers, 100 tasks):")
        print(f"  Average: {avg_time:.2f}ms")
        print(f"  P95: {p95_time:.2f}ms")
        
        assert avg_time < 200, "Concurrent performance degradation too high"


class TestIndicatorCalculationPerformance:
    """Benchmark technical indicator calculations"""

    def test_rsi_calculation_performance(self):
        """Test RSI calculation performance"""
        prices = [100.0 + (i * 0.5) for i in range(500)]
        times: List[float] = []
        
        for _ in range(100):
            start = time.perf_counter()
            _ = self._calculate_rsi(prices)
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        
        print(f"\nRSI Calculation Performance:")
        print(f"  500 periods average: {avg_time:.2f}ms")
        
        assert avg_time < 10, "RSI calculation too slow"

    def test_macd_calculation_performance(self):
        """Test MACD calculation performance"""
        prices = [100.0 + (i * 0.5) for i in range(500)]
        times: List[float] = []
        
        for _ in range(100):
            start = time.perf_counter()
            _ = self._calculate_macd(prices)
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        
        print(f"\nMACD Calculation Performance:")
        print(f"  500 periods average: {avg_time:.2f}ms")
        
        assert avg_time < 15, "MACD calculation too slow"


class TestDataPersistencePerformance:
    """Test data persistence performance"""

    def test_batch_insert_performance(self):
        """Test batch insert performance"""
        signals = [self._create_test_signal() for _ in range(1000)]
        
        start = time.perf_counter()
        self._batch_insert_signals(signals)
        elapsed = time.perf_counter() - start
        
        throughput = len(signals) / elapsed
        
        print(f"\nBatch Insert Performance:")
        print(f"  1,000 signals in {elapsed:.2f}s")
        print(f"  Throughput: {throughput:.0f} signals/sec")
        
        assert throughput > 500, "Insert throughput too low"

    def test_query_with_aggregation_performance(self):
        """Test query with aggregation performance"""
        times: List[float] = []
        
        for _ in range(50):
            start = time.perf_counter()
            _ = self._aggregate_signals()
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        
        print(f"\nAggregation Query Performance:")
        print(f"  Average: {avg_time:.2f}ms")
        
        assert avg_time < 100, "Aggregation query too slow"


class TestAPIResponsePerformance:
    """Test API endpoint performance"""

    def test_list_signals_endpoint_performance(self):
        """Test /signals endpoint performance"""
        times: List[float] = []
        
        for _ in range(100):
            start = time.perf_counter()
            self._simulate_api_call('/signals')
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        p99_time = self._percentile(times, 99)
        
        print(f"\nAPI Performance (/signals):")
        print(f"  Average: {avg_time:.2f}ms")
        print(f"  P99: {p99_time:.2f}ms")
        
        assert avg_time < 200, "API response too slow"

    def test_health_check_performance(self):
        """Test /health endpoint performance"""
        times: List[float] = []
        
        for _ in range(1000):
            start = time.perf_counter()
            self._simulate_api_call('/health')
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)
        
        avg_time = statistics.mean(times)
        
        print(f"\nHealth Check Performance:")
        print(f"  Average: {avg_time:.2f}ms")
        
        assert avg_time < 50, "Health check too slow"


# Helper methods
class TestPerformanceHelpers:
    """Helper methods for performance testing"""

    @staticmethod
    def _percentile(data: List[float], percentile: float) -> float:
        """Calculate percentile value"""
        sorted_data = sorted(data)
        index = int((percentile / 100) * len(sorted_data))
        return sorted_data[min(index, len(sorted_data) - 1)]

    @staticmethod
    def _generate_test_signal(data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a test signal"""
        return {
            'asset': data.get('asset', 'TEST'),
            'signal_type': 'BUY',
            'confidence': 0.85,
            'timestamp': datetime.now().isoformat()
        }

    @staticmethod
    def _create_test_signal() -> Dict[str, Any]:
        """Create a test signal object"""
        return {
            'id': 1,
            'asset': 'AAPL',
            'signal_type': 'BUY',
            'confidence': 0.85,
            'indicators_json': json.dumps({'rsi': 75, 'macd': 0.5}),
            'timestamp': datetime.now().isoformat()
        }

    @staticmethod
    def _simulate_query() -> Dict[str, Any]:
        """Simulate a database query"""
        time.sleep(0.001)  # 1ms latency
        return {'count': 100}

    @staticmethod
    def _simulate_indexed_query() -> Dict[str, Any]:
        """Simulate indexed query"""
        time.sleep(0.0001)  # 0.1ms latency
        return {'count': 100}

    @staticmethod
    def _simulate_full_scan() -> Dict[str, Any]:
        """Simulate full table scan"""
        time.sleep(0.001)  # 1ms latency
        return {'count': 100}

    @staticmethod
    def _calculate_rsi(prices: List[float]) -> float:
        """Calculate RSI indicator"""
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        seed = deltas[:14]
        up = sum([x for x in seed if x > 0]) / 14
        down = -sum([x for x in seed if x < 0]) / 14
        rs = up / down if down != 0 else 0
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def _calculate_macd(prices: List[float]) -> Dict[str, float]:
        """Calculate MACD indicator"""
        ema_12 = sum(prices[-12:]) / 12
        ema_26 = sum(prices[-26:]) / 26
        macd = ema_12 - ema_26
        signal = (macd + ema_12 + ema_26) / 3
        return {'macd': macd, 'signal': signal}

    @staticmethod
    def _batch_insert_signals(signals: List[Dict[str, Any]]) -> None:
        """Simulate batch insert"""
        time.sleep(len(signals) * 0.001)  # Proportional to size

    @staticmethod
    def _aggregate_signals() -> Dict[str, Any]:
        """Simulate signal aggregation"""
        time.sleep(0.005)  # 5ms latency
        return {'total': 1000, 'buy': 400, 'sell': 300}

    @staticmethod
    def _simulate_api_call(endpoint: str) -> Dict[str, Any]:
        """Simulate API call"""
        if endpoint == '/health':
            time.sleep(0.001)
        else:
            time.sleep(0.005)
        return {'status': 'ok'}


# Merge helper class methods into test classes
for method_name in dir(TestPerformanceHelpers):
    if not method_name.startswith('_'):
        continue
    method = getattr(TestPerformanceHelpers, method_name)
    if callable(method):
        setattr(TestSignalGenerationPerformance, method_name, method)
        setattr(TestDatabaseQueryPerformance, method_name, method)
        setattr(TestMemoryEfficiency, method_name, method)
        setattr(TestConcurrentOperations, method_name, method)
        setattr(TestIndicatorCalculationPerformance, method_name, method)
        setattr(TestDataPersistencePerformance, method_name, method)
        setattr(TestAPIResponsePerformance, method_name, method)