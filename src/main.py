import random, time
from datetime import date
from bond import Bond, price_from_yield, yield_from_clean, arc_elasticity

def main():
    b = Bond(0.06, date(2030, 3, 15), 2, "30/360")
    s = date(2026, 6, 20)
    q = price_from_yield(b, s, 0.065)
    print(f"Example: clean={q.clean:.6f} accrued={q.accrued:.6f} "
          f"modDur={q.mod_dur:.4f} convexity={q.convexity:.4f}")
    print(f"Implied yield from clean: {yield_from_clean(b, s, q.clean):.8f}")
    print(f"Arc elasticity: {arc_elasticity(1000, 900, 99, 101):.3f}")

    rng = random.Random(42)
    convs, freqs = ["30/360", "ACT/360", "ACT/365F", "ACT/ACT"], [1, 2, 4]
    bonds = [Bond(rng.uniform(0, .12), date(2027 + rng.randint(0, 25),
             rng.randint(1, 12), rng.randint(1, 28)), rng.choice(freqs),
             rng.choice(convs)) for _ in range(20000)]
    lat = []
    t0 = time.perf_counter()
    for bd in bonds:
        t = time.perf_counter()
        price_from_yield(bd, s, rng.uniform(0.01, 0.15))
        lat.append(time.perf_counter() - t)
    tot = time.perf_counter() - t0
    lat.sort()
    print(f"Benchmark: {len(bonds)/tot:,.0f} bonds/s | "
          f"p50={lat[len(lat)//2]*1e6:.1f}us p99={lat[int(len(lat)*.99)]*1e6:.1f}us")

if __name__ == "__main__":
    main()
