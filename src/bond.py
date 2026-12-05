import calendar
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class Bond:
    coupon: float          # annual rate, e.g. 0.06
    maturity: date
    freq: int = 2          # 1, 2, 4, 12
    dc: str = "30/360"     # 30/360 | ACT/360 | ACT/365F | ACT/ACT
    face: float = 100.0

@dataclass(frozen=True)
class Quote:
    dirty: float
    clean: float
    accrued: float
    mac_dur: float
    mod_dur: float
    convexity: float

def _ydays(y): return 366 if calendar.isleap(y) else 365

def dcf(d1: date, d2: date, conv: str) -> float:
    if conv == "30/360":
        a, b = min(d1.day, 30), d2.day
        if b == 31 and a == 30: b = 30
        return (360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (b - a)) / 360
    if conv == "ACT/360": return (d2 - d1).days / 360
    if conv == "ACT/365F": return (d2 - d1).days / 365
    if conv == "ACT/ACT":
        if d1.year == d2.year: return (d2 - d1).days / _ydays(d1.year)
        return ((date(d1.year + 1, 1, 1) - d1).days / _ydays(d1.year)
                + (d2.year - d1.year - 1)
                + (d2 - date(d2.year, 1, 1)).days / _ydays(d2.year))
    raise ValueError(f"unknown day count {conv}")

def add_months(d: date, n: int, eom: bool = False) -> date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    last = calendar.monthrange(y, m)[1]
    return date(y, m, last if eom else min(d.day, last))

def coupon_dates(b: Bond, settle: date):
    """Returns (previous coupon date <= settle, [future coupon dates])."""
    if settle >= b.maturity: raise ValueError("settlement on/after maturity")
    if 12 % b.freq: raise ValueError("freq must divide 12")
    step = 12 // b.freq
    eom = b.maturity.day == calendar.monthrange(b.maturity.year, b.maturity.month)[1]
    dates, k = [], 0
    while True:
        d = add_months(b.maturity, -k * step, eom)
        dates.append(d)
        if d <= settle: break
        k += 1
    dates.reverse()
    return dates[0], dates[1:]

def price_from_yield(b: Bond, settle: date, y: float) -> Quote:
    prev, fut = coupon_dates(b, settle)
    f, n = b.freq, len(fut)
    c = b.face * b.coupon / f
    w = dcf(settle, fut[0], b.dc) / dcf(prev, fut[0], b.dc)   # fraction of period left
    v = 1.0 / (1.0 + y / f)
    dirty = mac = cvx = 0.0
    for i in range(n):
        cf = c + (b.face if i == n - 1 else 0.0)
        t = (w + i) / f
        pv = cf * v ** (w + i)
        dirty += pv
        mac += t * pv
        cvx += pv * t * (t + 1 / f)
    acc = c * (1 - w)
    k = 100.0 / b.face
    mac /= dirty
    return Quote(dirty * k, (dirty - acc) * k, acc * k, mac,
                 mac / (1 + y / f), cvx / dirty / (1 + y / f) ** 2)

def yield_from_clean(b: Bond, settle: date, clean: float,
                     tol: float = 1e-12) -> float:
    lo, hi = -0.99, 10.0   # price strictly decreasing in y -> bisection is safe
    f = lambda y: price_from_yield(b, settle, y).clean - clean
    if f(lo) < 0 or f(hi) > 0: raise ValueError("price outside solvable range")
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0: lo = mid
        else: hi = mid
        if hi - lo < tol: break
    return (lo + hi) / 2

def arc_elasticity(q0: float, q1: float, p0: float, p1: float) -> float:
    """Midpoint (arc) price elasticity of demand."""
    return ((q1 - q0) / (q1 + q0)) / ((p1 - p0) / (p1 + p0))
