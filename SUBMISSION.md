# Problem 1 – High-Precision Bond Pricing Engine

**Candidate Name:** [FILL: Full Name]
**Institution & Roll Identifier:** [FILL: College | Roll No.]
**GitHub Repository Link:** https://github.com/Shirsendu-Chatterjee/bond_pricing_engine
**Target Commit Hash:** [FILL: output of `git rev-parse HEAD`]

## 1. Problem Definition
Build a deterministic bond pricing engine that, given a term sheet (coupon, maturity, frequency, day-count) and a settlement date, produces dirty price, clean price, accrued interest and risk measures. It must also invert the relationship (price → yield) and quantify price sensitivity. Correctness depends on term-sheet conventions: day-count fractions and cash-flow schedules.

## 2. Solution Approach with Use Case
1. User defines a `Bond` (frozen dataclass) and a settlement date.
2. Engine builds the coupon schedule and finds the previous coupon date.
3. User supplies a yield and gets a `Quote` (dirty, clean, accrued, Macaulay/modified duration, convexity).
4. Or user supplies a clean price and gets the implied yield.
5. `arc_elasticity` measures demand response to a price change.

**Trade-offs:** floats over `Decimal` (speed, at the cost of cross-platform bit-exactness); bisection over Newton (guaranteed convergence, slower); pure Python (readability and zero dependencies, lower throughput than NumPy/Rust).

## 3. User Interface
Library API plus a CLI demo (`src/main.py`) printing an example quote, implied yield, elasticity and a benchmark. No GUI.

## 4. System Architecture & Technical Approach
**Formulation.** Street convention with fractional first period w = DCF(settle, next) / DCF(prev, next):

Dirty = Σ CFᵢ · (1 + y/f)^−(w+i), Accrued = C·(1 − w), Clean = Dirty − Accrued.

Macaulay duration and convexity are computed in the same pass from the discounted cash flows. Modified duration = Mac / (1 + y/f).

**Design choices:**
- **Schedule** generated *backward from maturity* in whole months, avoiding date drift. An end-of-month rule applies when maturity is a month-end.
- **Day counts:** 30/360, ACT/360, ACT/365F, ACT/ACT (ISDA).
- **Yield solver:** bisection on [−0.99, 10]. Price is strictly decreasing in yield, so a unique root exists and convergence is guaranteed in about 45 iterations to 1e-12.
- Single pass O(n) per price; no external libraries.

## 5. Invariants, Concurrency & Edge Conditions
**Invariants (enforced by tests):**
- Price at par when yield = coupon on a coupon date.
- Price strictly decreasing in yield.
- Dirty − Clean = Accrued, and 0 ≤ Accrued ≤ one coupon.
- `yield_from_clean(price(y)) = y` within 1e-9 (300 random bonds).
- Analytic duration and convexity match finite differences.
- Identical inputs give identical outputs (no hidden state, no randomness; functions are pure and thread-safe).

**Edge cases tested:** zero-coupon bonds, month-end maturities (Feb 28 → Aug 31), leap-year ACT/ACT, 31st-day 30/360 handling, settlement on or after maturity, invalid frequency, unsolvable price.

## 6. Empirical Benchmarks & Performance Metrics
`python src/main.py`: 20,000 seeded (seed 42) random bonds, 4 day-counts, frequencies {1,2,4}, maturities 2027–2052, settlement 2026-06-20, yields 1–15%.

| Metric | Result |
|---|---|
| Throughput | [FILL] bonds/s |
| p50 latency | [FILL] µs |
| p99 latency | [FILL] µs |

**Environment:** [FILL: CPU, OS, Python version, e.g. Python 3.12, uv]. Single thread, per-call timing via `perf_counter`.

## 7. Trade-Off Analysis & Scalability Limits
At 10× scale (~200k bonds per batch) the bottlenecks are (a) the Python interpreter loop over cash flows, (b) schedule regeneration for every call, and (c) bisection calling the full pricer about 45 times per yield solve.

**Remediation:** cache schedules and day-count fractions per bond; vectorize cash flows with NumPy (or port the core to Rust); use Newton with a bisection fallback seeded by modified duration; shard batches across processes.

**Known gaps:** no business-day adjustment, holiday calendars, ICMA ACT/ACT, ex-coupon periods, or negative yields below −99%.

## 8. AI Assistance Audit Log
**Tools:** [FILL: e.g. Claude (Anthropic) for initial code and tests].

**Flawed-output instance:** [FILL WITH YOUR OWN REAL CASE: describe a specific bug or wrong assumption the AI produced, how you diagnosed it, and how you fixed it.]
