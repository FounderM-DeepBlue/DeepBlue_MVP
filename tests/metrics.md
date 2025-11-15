## Test Metrics Tracking

| Date | Coverage | Tests | Flaky Rate | Notes |
|------|----------|-------|------------|-------|
| Day 9 | 0% | 0 | 0% | Initial setup |
| Day 10 | TBD | TBD | TBD | Core fixtures and fundamental tests |
| Day 11 | TBD | TBD | TBD | Technical and utils tests |
| Day 12 | TBD | TBD | TBD | UI and integration tests |
| Day 13 | TBD | TBD | TBD | Property tests and flaky guards |
| Day 14 | TBD | TBD | TBD | Final polish and coverage push |

**Goal:** 90% coverage, <5% flaky rate

## Coverage Targets by Module

- `src/data/`: 85%+
- `src/utils/`: 90%+
- `src/ui/`: 70%+ (UI testing is limited)
- `src/config/`: 80%+

## Test Execution Commands

```bash
# Run all tests
pytest

# Run with coverage enforcement
pytest --cov=src --cov-fail-under=80

# Run only fast tests (exclude slow)
pytest -m "not slow"

# Run only integration tests
pytest -m "integration"

# Run flaky test detector
pytest --flake-finder --flake-runs=5

# Generate HTML report
pytest --cov=src --cov-report=html && open htmlcov/index.html

# Run with benchmarks
pytest --benchmark-only

# Run property-based tests
pytest tests/test_properties.py
```

## Notes

- Coverage excludes: `src/protection/*`, `src/ui/*`, `*/__init__.py`, `main.py`
- UI tests use mocked Flet components
- Integration tests may require network access (mocked in CI)

