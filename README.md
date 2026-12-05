# Yubi Challenge – Problem 1: Bond Pricing Engine
Run: `make run`  (tests + sample benchmark, < 1 min)
Flow: Bond -> coupon_dates (backward schedule) -> dcf (day-count) -> price_from_yield -> Quote
Inverse: yield_from_clean (bisection)
