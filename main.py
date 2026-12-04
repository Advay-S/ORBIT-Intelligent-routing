"""Run warmup training and a common-workload router comparison."""

from __future__ import annotations

import json
import sys
from math import ceil
from typing import Any

from harness import PAYMENT_GATEWAY_CONFIGURATIONS, TransactionRecord, run_simulation
from orbit.router.DiscountedLinUCBMultiArmed import DiscountedLinUCBRouter
from orbit.router.Dynamic import RandomForestBatchRouter
from orbit.router.RuleBasedRouter import RuleBasedCircuitBreakerRouter
from orbit.router.static import StaticPriorityRouter
from orbit.simulator.context import RAIL_DISTRIBUTION


SEED = 42
WARMUP_SECONDS = 100.0
EVALUATION_SECONDS = 200.0
BASELINE_RATE = 30.0
BURST_RATE = 350.0
BURST_START = 40.0
BURST_END = 90.0

# The Gateway01 outage fires at this simulation time. Recovery lag is measured
# from this point because gateway outages are the only failures the router can
# actually route around (bank-side outages like SBI affect all gateways equally).
FAULT_START = 65.0


# ── Metric helpers ───────────────────────────────────────────────────────────

def oracle_psr(rail: str) -> float:
    """Best achievable success probability for this rail across all gateways."""
    return max(
        min(1.0,
            cfg.success_rate * cfg.rail_success_modifiers.get(rail, 1.0))
        for cfg in PAYMENT_GATEWAY_CONFIGURATIONS.values()
    )


def cumulative_regret(records: list[TransactionRecord]) -> float:
    """Sum over transactions of (oracle_psr[rail] - actual_outcome)."""
    total = 0.0
    for r in records:
        actual = 1.0 if r.success else 0.0
        total += oracle_psr(r.rail) - actual
    return total


def recovery_lag(
    records: list[TransactionRecord],
    fault_start: float = FAULT_START,
    window: int = 20,
    threshold: float = 0.85,
) -> int:
    """Transactions after fault_start until rolling PSR exceeds threshold.

    Returns 0 if the rolling PSR never dropped below threshold after the fault
    (the router fully avoided the outage).
    """
    post = [r for r in records if r.timestamp >= fault_start]
    if len(post) < window:
        return len(post)

    recent: list[int] = []
    dropped = False
    for i, r in enumerate(post):
        recent.append(1 if r.success else 0)
        if len(recent) > window:
            recent.pop(0)
        if len(recent) < window:
            continue
        psr = sum(recent) / window
        if psr < threshold:
            dropped = True
        elif dropped and psr >= threshold:
            return i + 1

    return 0 if not dropped else len(post)


def _metrics(records: list[TransactionRecord]) -> dict[str, Any]:
    total = len(records)
    successes = sum(record.success for record in records)
    latencies = sorted(record.latency_ms for record in records)
    p95 = latencies[max(0, ceil(0.95 * total) - 1)] if total else 0.0

    per_rail: dict[str, dict[str, float]] = {}
    for rail in {r.rail for r in records}:
        rail_rows = [r for r in records if r.rail == rail]
        rail_success = sum(1 for r in rail_rows if r.success)
        per_rail[rail] = {
            "n": len(rail_rows),
            "psr": rail_success / len(rail_rows) if rail_rows else 0.0,
        }

    return {
        "transactions": total,
        "psr": successes / total if total else 0.0,
        "mean_latency": sum(latencies) / total if total else 0.0,
        "p95_latency": p95,
        "failed": total - successes,
        "recovery_lag": recovery_lag(records),
        "cumulative_regret": cumulative_regret(records),
        "per_rail": per_rail,
    }


# ── Output ───────────────────────────────────────────────────────────────────

def _print_comparison(results: list[tuple[str, list[TransactionRecord]]]) -> None:
    print("\n## Overall comparison (200-second evaluation)\n")
    print(
        "| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed "
        "| Recovery Lag (txn) | Cumulative Regret |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, records in results:
        m = _metrics(records)
        print(
            f"| {name} | {m['transactions']} | {m['psr']:.2%} | "
            f"{m['mean_latency']:.2f} | {m['p95_latency']:.2f} | "
            f"{m['failed']} | {m['recovery_lag']} | "
            f"{m['cumulative_regret']:.0f} |"
        )

    # Per-rail PSR breakdown — the table that shows WHERE the joint
    # bandit's advantage lives (CARDS, NETBANKING) rather than on UPI,
    # which dominates the workload and masks the difference in aggregate.
    all_rails = sorted({r.rail for _, recs in results for r in recs})
    for rail in all_rails:
        print(f"\n## Per-rail PSR — {rail}\n")
        print("| Router | Txns | PSR |")
        print("|---|---:|---:|")
        for name, records in results:
            m = _metrics(records)
            stats = m["per_rail"].get(rail)
            if stats is None:
                continue
            print(f"| {name} | {int(stats['n'])} | {stats['psr']:.2%} |")


# ── Core experiment ──────────────────────────────────────────────────────────

def run_experiment(seed: int = SEED) -> list[tuple[str, list[TransactionRecord]]]:
    gateway_names = tuple(PAYMENT_GATEWAY_CONFIGURATIONS)
    rail_names = tuple(RAIL_DISTRIBUTION.keys())

    print(f"Warmup: StaticPriorityRouter for {WARMUP_SECONDS:g}s (seed={seed})")
    warmup_router = StaticPriorityRouter(gateway_names, rail_names)
    historical_records = run_simulation(
        until=WARMUP_SECONDS,
        baseline_rate=BASELINE_RATE,
        burst_rate=BURST_RATE,
        burst_start=BURST_START,
        burst_end=BURST_END,
        seed=seed,
        router=warmup_router,
        print_summary=False,
        verbose=False,
    )

    random_forest = RandomForestBatchRouter(gateway_names, rail_names)
    random_forest.train_offline(historical_records)
    if not random_forest.is_trained:
        raise RuntimeError("RandomForestBatchRouter did not train on warmup records")
    print(
        f"Collected {len(historical_records)} historical transactions; "
        "model trained."
    )

    routers: list[tuple[str, Any]] = [
        ("Static Priority", StaticPriorityRouter(gateway_names, rail_names)),
        ("Circuit Breaker",
         RuleBasedCircuitBreakerRouter(gateway_names, rail_names)),
        ("Random Forest Batch", random_forest),
        ("LinUCB (Sequential)",
         DiscountedLinUCBRouter(gateway_names, rail_names, joint=False)),
        ("LinUCB (Joint)",
         DiscountedLinUCBRouter(gateway_names, rail_names, joint=True)),
    ]

    results: list[tuple[str, list[TransactionRecord]]] = []
    reference_records: list[TransactionRecord] | None = None
    print(f"\nEvaluation: {EVALUATION_SECONDS:g}s per router (seed={seed})")
    for name, router in routers:
        print(f"  Running {name}...")
        records = run_simulation(
            until=EVALUATION_SECONDS,
            baseline_rate=BASELINE_RATE,
            burst_rate=BURST_RATE,
            burst_start=BURST_START,
            burst_end=BURST_END,
            seed=seed,
            router=router,
            print_summary=False,
            verbose=False,
        )
        if reference_records is None:
            reference_records = records
        elif not _same_workload(reference_records, records):
            raise RuntimeError(
                f"{name} did not receive the same transaction workload"
            )
        results.append((name, records))

    _print_comparison(results)
    return results


def _same_workload(
    reference: list[TransactionRecord], candidate: list[TransactionRecord]
) -> bool:
    return len(reference) == len(candidate) and all(
        (left.tx_id, left.timestamp, left.context)
        == (right.tx_id, right.timestamp, right.context)
        for left, right in zip(reference, candidate)
    )


# ── Multi-seed sweep ─────────────────────────────────────────────────────────

def run_multi_seed(seeds: list[int]) -> None:
    """Run the full comparison across multiple seeds, save to results.json."""
    all_results: list[dict[str, Any]] = []
    for seed in seeds:
        print(f"\n{'=' * 60}\nSEED {seed}\n{'=' * 60}")
        results = run_experiment(seed=seed)
        for name, records in results:
            m = _metrics(records)
            all_results.append({
                "seed": seed,
                "router": name,
                "transactions": m["transactions"],
                "psr": m["psr"],
                "mean_latency_ms": m["mean_latency"],
                "p95_latency_ms": m["p95_latency"],
                "failed": m["failed"],
                "recovery_lag_txn": m["recovery_lag"],
                "cumulative_regret": m["cumulative_regret"],
                "per_rail_psr": {
                    rail: stats["psr"]
                    for rail, stats in m["per_rail"].items()
                },
            })
        with open("results.json", "w") as f:
            json.dump(all_results, f, indent=2)
        print(f"[seed {seed} results written to results.json]")

    # Aggregate summary at the end
    print("\n" + "=" * 60)
    print("AGGREGATE ACROSS SEEDS")
    print("=" * 60)
    by_router: dict[str, list[dict]] = {}
    for row in all_results:
        by_router.setdefault(row["router"], []).append(row)

    print(f"\n{'Router':<28} {'PSR (mean)':>12} {'Recovery (mean)':>18} "
          f"{'Regret (mean)':>16}")
    print("-" * 80)
    for router, rows in by_router.items():
        mean_psr = sum(r["psr"] for r in rows) / len(rows)
        mean_lag = sum(r["recovery_lag_txn"] for r in rows) / len(rows)
        mean_regret = sum(r["cumulative_regret"] for r in rows) / len(rows)
        print(f"{router:<28} {mean_psr:>11.2%} {mean_lag:>18.1f} "
              f"{mean_regret:>16.0f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--multi":
        # Example: python main.py --multi 42 1 7 13
        seeds = [int(s) for s in sys.argv[2:]] or [42, 1, 7, 13]
        run_multi_seed(seeds)
    else:
        run_experiment()