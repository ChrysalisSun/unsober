import time

from src.publishing.throttle import PublishThrottle


def test_first_publish_no_wait() -> None:
    throttle = PublishThrottle(min_interval_seconds=30, max_jitter_seconds=0)
    assert throttle.next_delay() == 0.0


def test_delay_at_least_min_interval() -> None:
    throttle = PublishThrottle(min_interval_seconds=30, max_jitter_seconds=0)
    throttle._last_publish_at = time.monotonic()
    delay = throttle.next_delay()
    assert 29.0 < delay <= 30.0


def test_jitter_added() -> None:
    throttle = PublishThrottle(min_interval_seconds=30, max_jitter_seconds=10)
    throttle._last_publish_at = time.monotonic()
    assert throttle.next_delay() >= 29.0
