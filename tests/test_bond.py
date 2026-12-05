from datetime import date
import random, pytest
from bond import *

S = date(2026, 3, 15)

def test_par_when_yield_equals_coupon_on_coupon_date():
    b = Bond(0.06, date(2031, 3, 15), 2, "30/360")
    q = price_from_yield(b, S, 0.06)
    assert q.clean == pytest.approx(100, abs=1e-9) and q.accrued == 0

def test_zero_coupon():
    b = Bond(0.0, date(2028, 3, 15), 1, "30/360")
    assert price_from_yield(b, S, 0.05).clean == pytest.approx(100 / 1.05**2)

def test_daycount_known_values():
    assert dcf(date(2026, 1, 31), date(2026, 3, 31), "30/360") == pytest.approx(2 / 12)
    assert dcf(date(2024, 1, 1), date(2025, 1, 1), "ACT/ACT") == pytest.approx(1.0)
    assert dcf(date(2026, 1, 1), date(2026, 7, 1), "ACT/360") == pytest.approx(181 / 360)

def test_eom_schedule():
    b = Bond(0.05, date(2030, 2, 28), 2)
    _, fut = coupon_dates(b, date(2026, 1, 1))
    assert date(2029, 8, 31) in fut

def test_yield_roundtrip_property():
    r = random.Random(1)
    for _ in range(300):
        b = Bond(r.uniform(0, .1), date(2027 + r.randint(0, 20), r.randint(1, 12), r.randint(1, 28)),
                 r.choice([1, 2, 4]), r.choice(["30/360", "ACT/360", "ACT/365F", "ACT/ACT"]))
        y = r.uniform(0.0, 0.2)
        c = price_from_yield(b, S, y).clean
        assert yield_from_clean(b, S, c) == pytest.approx(y, abs=1e-9)

def test_price_monotonic_decreasing_in_yield():
    b = Bond(0.05, date(2035, 6, 1), 2, "ACT/ACT")
    ps = [price_from_yield(b, S, y / 100).dirty for y in range(0, 20)]
    assert all(a > c for a, c in zip(ps, ps[1:]))

def test_duration_matches_finite_difference():
    b = Bond(0.05, date(2033, 9, 1), 2, "30/360"); y, h = 0.05, 1e-6
    p = lambda y: price_from_yield(b, S, y).dirty
    q = price_from_yield(b, S, y)
    assert q.mod_dur == pytest.approx(-(p(y + h) - p(y - h)) / (2 * h) / p(y), rel=1e-6)
    assert q.convexity == pytest.approx((p(y + h) - 2 * p(y) + p(y - h)) / h**2 / p(y), rel=1e-4)

def test_accrued_bounded_and_clean_dirty_identity():
    b = Bond(0.08, date(2030, 12, 31), 4, "ACT/365F")
    q = price_from_yield(b, date(2026, 5, 17), 0.07)
    assert 0 <= q.accrued <= 2.0 and q.dirty - q.clean == pytest.approx(q.accrued)

def test_determinism():
    b = Bond(0.06, date(2030, 3, 15))
    assert price_from_yield(b, S, 0.07) == price_from_yield(b, S, 0.07)

def test_invalid_inputs():
    with pytest.raises(ValueError): coupon_dates(Bond(0.05, S), S)
    with pytest.raises(ValueError): coupon_dates(Bond(0.05, date(2030, 1, 1), 5), S)
    with pytest.raises(ValueError): yield_from_clean(Bond(0.05, date(2030, 1, 1)), S, 1e9)
