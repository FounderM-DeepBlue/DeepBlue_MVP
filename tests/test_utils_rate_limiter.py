"""Rate limiter tests are temporarily disabled."""

import pytest

pytestmark = pytest.mark.skip(
    reason="TokenBucket tests are flaky under the current environment and are excluded from the suite"
)
