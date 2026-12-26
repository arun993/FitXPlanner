from app.core.rate_limit import Limit, RateLimiter

FIVE_PER_MINUTE = Limit(max_events=5, window_seconds=60)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_allows_events_up_to_the_limit() -> None:
    limiter = RateLimiter(clock=FakeClock())
    for _ in range(5):
        assert limiter.retry_after("login:1.2.3.4", FIVE_PER_MINUTE) == 0
        limiter.hit("login:1.2.3.4", FIVE_PER_MINUTE)

    assert limiter.retry_after("login:1.2.3.4", FIVE_PER_MINUTE) == 60


def test_window_slides() -> None:
    clock = FakeClock()
    limiter = RateLimiter(clock=clock)
    limiter.hit("k", FIVE_PER_MINUTE)  # t = 1000
    clock.now += 30
    for _ in range(4):
        limiter.hit("k", FIVE_PER_MINUTE)  # t = 1030

    assert limiter.retry_after("k", FIVE_PER_MINUTE) == 30  # the t=1000 event expires at 1060
    clock.now += 30
    assert limiter.retry_after("k", FIVE_PER_MINUTE) == 0


def test_keys_are_independent_and_can_be_reset() -> None:
    limiter = RateLimiter(clock=FakeClock())
    for _ in range(5):
        limiter.hit("a", FIVE_PER_MINUTE)

    assert limiter.retry_after("b", FIVE_PER_MINUTE) == 0
    limiter.reset("a")
    assert limiter.retry_after("a", FIVE_PER_MINUTE) == 0


def test_checking_does_not_count_as_an_event() -> None:
    limiter = RateLimiter(clock=FakeClock())
    for _ in range(10):
        limiter.retry_after("k", FIVE_PER_MINUTE)

    assert limiter.retry_after("k", FIVE_PER_MINUTE) == 0


def test_expired_keys_are_forgotten_when_memory_is_full() -> None:
    clock = FakeClock()
    limiter = RateLimiter(clock=clock, max_keys=3)
    for key in ("a", "b", "c"):
        limiter.hit(key, FIVE_PER_MINUTE)
    clock.now += 61

    limiter.hit("d", FIVE_PER_MINUTE)

    assert set(limiter._events) == {"d"}
