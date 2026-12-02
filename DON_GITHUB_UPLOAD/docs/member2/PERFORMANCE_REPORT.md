# Member 2 Performance & Profiling Report

- **Runtime:** Python 3.12.10 on Windows-11-10.0.26200-SP0 (12 CPUs)
- **Workload:** Deterministic synthetic dataset across 10 restaurants (`STANDARD` & `PLUS`), mixed ₹80 micro-orders (minimum fee) and ₹550 orders, `CO_FUNDED` discounts, Section 194-O TDS threshold crossings, 5% grace-period cancellations, and ~6.7% `SPILLED` partial refunds (`₹25.25` odd-paise split).

## 1. Profiling Findings (`cProfile` on `N = 1,000`)

Initial profiling showed `process_order()` spending ~13% of time in `_request_fingerprint()` (`json.dumps` + `hashlib.sha256`), plus full-dict `snapshot()`/`restore()` on `FinancialYearGMVTracker` and repeated `ZoneInfo("Asia/Kolkata")` lookups. Furthermore, the initial benchmark measured timing with `tracemalloc` active simultaneously.

## 2. Optimizations Applied

1. Replaced `json.dumps` + `sha256` fingerprinting with an exact immutable tuple `_request_key()`.
2. Replaced full-dict `snapshot()`/`restore()` with $O(1)$ per-key initialization rollback (`ensure_initialized_tracked` / `rollback_initialization`).
3. Cached timezone resolution via `@lru_cache(maxsize=8)` in `get_timezone()`.
4. Separated pure timing benchmarks from `tracemalloc` memory benchmarks.

## 3. Before-and-After Benchmark Comparison

| Batch Size (`N`) | Before (with `tracemalloc`) | After (Pure Timing) | After Throughput | Peak Memory (`tracemalloc`) | All Records Reconciled |
|---:|---:|---:|---:|---:|---|
| 100 | 0.1137 s (879.4/s) | **0.0096 s** | **10,420.8 orders/s** | 0.27 MiB | `True` (100/100) |
| 1,000 | 1.1787 s (848.4/s) | **0.0966 s** | **10,350.2 orders/s** | 2.72 MiB | `True` (1,000/1,000) |
| 10,000 | 27.7077 s (360.9/s) | **0.9899 s** | **10,102.1 orders/s** | 29.68 MiB | `True` (10,000/10,000) |
| 100,000 | *Not run* | **10.7036 s** | **9,342.6 orders/s** | *Not run at 100k* | `True` (100,000/100,000) |
