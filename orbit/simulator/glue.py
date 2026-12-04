"""SimPy harness for exercising concurrent payment transactions."""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Mapping, MutableMapping, Sequence
from dataclasses import dataclass
from math import ceil, log
from types import SimpleNamespace
from typing import Any

import numpy as np
import simpy

if __package__:
    from .context import TransactionContext, context_generator, RAIL_DISTRIBUTION
    from .gateway import BANK_CONFIGURATIONS, BankNode, BankState
else:  # Support running this file directly from orbit/simulator.
    from context import TransactionContext, context_generator, RAIL_DISTRIBUTION
    from gateway import BANK_CONFIGURATIONS, BankNode, BankState

_ALL_RAILS = frozenset(RAIL_DISTRIBUTION.keys())

@dataclass(frozen=True, slots=True)
class TransactionRecord:
    """Immutable transaction record. Latency is end-to-end milliseconds."""

    tx_id: int
    timestamp: float
    context: TransactionContext | Mapping[str, Any]
    rail: str
    gateway: str
    success: bool
    latency_ms: float
    error_code: str | None = None


@dataclass(frozen=True, slots=True)
class GatewayConfiguration:
    """Synthetic gateway settings for load-testing the simulator harness."""

    name: str
    capacity: int
    median_latency_ms: float
    latency_sigma: float
    success_rate: float
    rail_success_modifiers : dict[str, float] 


# These are stress-test assumptions, not measured provider performance data.
PAYMENT_GATEWAY_CONFIGURATIONS = {
    "Gateway01": GatewayConfiguration(
        "Razorpay", 12, 125.0, 0.24, 0.996,
        {"UPI": 0.99, "CARDS": 0.99, "NETBANKING": 0.97, "IMPS": 0.98, "WALLETS": 0.99, "BNPL_EMI": 0.98},
    ),
    "Gateway02": GatewayConfiguration(
        "Cashfree", 10, 145.0, 0.27, 0.994,
        {"UPI": 0.96, "CARDS": 1.00, "NETBANKING": 0.95, "IMPS": 0.97, "WALLETS": 0.98, "BNPL_EMI": 0.99},
    ),
    "Gateway03": GatewayConfiguration(
        "PayU", 10, 155.0, 0.29, 0.992,
        {"UPI": 0.98, "CARDS": 0.95, "NETBANKING": 0.99, "IMPS": 0.96, "WALLETS": 0.97, "BNPL_EMI": 0.96},
    ),
    "Gateway04": GatewayConfiguration(
        "CCAvenue", 8, 180.0, 0.32, 0.989,
        {"UPI": 0.94, "CARDS": 0.97, "NETBANKING": 0.98, "IMPS": 0.95, "WALLETS": 0.96, "BNPL_EMI": 0.97},
    ),
    "Gateway05": GatewayConfiguration(
        "BillDesk", 9, 165.0, 0.30, 0.991,
        {"UPI": 0.97, "CARDS": 0.98, "NETBANKING": 0.97, "IMPS": 0.94, "WALLETS": 0.95, "BNPL_EMI": 0.98},
    ),
    "Gateway06": GatewayConfiguration(
        "PhonePe", 12, 130.0, 0.25, 0.995,
        {"UPI": 1.00, "CARDS": 0.94, "NETBANKING": 0.93, "IMPS": 0.97, "WALLETS": 0.99, "BNPL_EMI": 0.95},
    ),
}

class PaymentGatewayNode:
    """A gateway with its own in-flight capacity, latency, and success rate."""

    def __init__(self, env: simpy.Environment, config: GatewayConfiguration):
        self.env = env
        self.config = config
        self._state = BankState.HEALTHY
        self._forced_state: BankState | None = None
        self.resource = simpy.Resource(env, capacity=config.capacity)

    @property
    def state(self) -> BankState:
        return self._forced_state or self._state

    @state.setter
    def state(self, state: BankState) -> None:
        self._state = state

    def force_state(self, state: BankState) -> None:
        self._forced_state = state

    def clear_forced_state(self) -> None:
        self._forced_state = None

    def process_transaction(self, context: Any, rail : str):
        """Return the same result shape as ``BankNode.process_transaction``."""
       
        if self.state == BankState.DOWN:
            yield self.env.timeout(0.05)
            return {
                "success": False,
                "error_code": "GATEWAY_DOWN",
                "latency_ms": 50.0,
            }

        start_time = self.env.now
        with self.resource.request() as request:
            yield request

            if self.state == BankState.DOWN:
                return {
                    "success": False,
                    "error_code": "GATEWAY_DOWN",
                    "latency_ms": (self.env.now - start_time) * 1000,
                }




            latency_ms = random.lognormvariate(
                log(self.config.median_latency_ms), self.config.latency_sigma
            )
            yield self.env.timeout(latency_ms / 1000.0)

            if self.state == BankState.DOWN:
                return {
                    "success": False,
                    "error_code": "GATEWAY_DOWN",
                    "latency_ms": (self.env.now - start_time) * 1000,
                }

            rail_modifier = self.config.rail_success_modifiers.get(rail, 1.0)
            effective_success_rate = min(1.0, self.config.success_rate * rail_modifier)

            success = random.random() < effective_success_rate
            return {
                "success": success,
                "error_code": None if success else "GATEWAY_ERROR",
                # Includes time waiting for a gateway capacity slot.
                "latency_ms": (self.env.now - start_time) * 1000,
            }


class FaultInjector:
    """Schedule deterministic state changes on bank or gateway nodes."""

    def __init__(
        self, env: simpy.Environment, nodes: Mapping[str, Any], *, log: bool = True
    ):
        self.env = env
        self.nodes = nodes
        self.log = log

    def schedule_outage(
        self,
        node_name: str,
        start_time: float,
        duration: float,
        state: BankState = BankState.DOWN,
    ) -> None:
        """Schedule an outage before ``env.run()`` begins."""
        if node_name not in self.nodes:
            raise KeyError(f"Unknown bank or gateway: {node_name}")
        if start_time < 0:
            raise ValueError("start_time must be non-negative")
        if duration < 0:
            raise ValueError("duration must be non-negative")
        if state == BankState.HEALTHY:
            raise ValueError("An outage state must be DEGRADED or DOWN")

        self.env.process(self._run_outage(node_name, start_time, duration, state))

    def _run_outage(
        self,
        node_name: str,
        start_time: float,
        duration: float,
        state: BankState,
    ):
        node = self.nodes[node_name]
        yield self.env.timeout(start_time)
        self._force_state(node, state)
        if self.log:
            print(
                f"  [T={self.env.now:>6.0f}s] ⚠ FAULT → "
                f"{node_name} {state.value}"
            )

        yield self.env.timeout(duration)
        self._clear_forced_state(node)
        recovered_state = self._get_state(node)
        if self.log:
            print(
                f"  [T={self.env.now:>6.0f}s] ✓ RECOVERY → "
                f"{node_name} {recovered_state.value}"
            )

    @staticmethod
    def _force_state(node: Any, state: BankState) -> None:
        force_state = getattr(node, "force_state", None)
        if callable(force_state):
            force_state(state)
        elif isinstance(node, MutableMapping):
            node["state"] = state
        else:
            node.state = state

    @staticmethod
    def _clear_forced_state(node: Any) -> None:
        clear_forced_state = getattr(node, "clear_forced_state", None)
        if callable(clear_forced_state):
            clear_forced_state()
        elif isinstance(node, MutableMapping):
            node["state"] = BankState.HEALTHY
        else:
            node.state = BankState.HEALTHY

    @staticmethod
    def _get_state(node: Any) -> BankState:
        if isinstance(node, MutableMapping):
            return node.get("state", BankState.HEALTHY)
        return getattr(node, "state", BankState.HEALTHY)


class _CheckoutTracker:
    """Signal when arrivals have stopped and all started checkouts are done."""

    def __init__(self, env: simpy.Environment):
        self.pending = 0
        self.arrivals_finished = False
        self.drained = env.event()

    def started(self) -> None:
        self.pending += 1

    def completed(self) -> None:
        self.pending -= 1
        self._finish_if_drained()

    def finish_arrivals(self) -> None:
        self.arrivals_finished = True
        self._finish_if_drained()

    def _finish_if_drained(self) -> None:
        if self.arrivals_finished and self.pending == 0 and not self.drained.triggered:
            self.drained.succeed()


def _context_value(context: Any, name: str, default: Any = None) -> Any:
    """Read a context field from either a dataclass or a mapping."""
    if isinstance(context, Mapping):
        return context.get(name, default)
    return getattr(context, name, default)


def _choose_rail(context: Any) -> str:
    """Keep the sampled rail, falling back to available rails when it is absent."""
    rail = _context_value(context, "rail")
    if rail:
        return rail

    available_rails = _context_value(context, "available_rails", ("UPI",))
    if isinstance(available_rails, str):
        available_rails = (available_rails,)
    if isinstance(available_rails, Sequence) and available_rails:
        return available_rails[0]
    return "UPI"


def _choose_gateway(tx_id: int, gateways: Mapping[str, Any]) -> str:
    """Use deterministic round robin until the routing policy is integrated."""
    gateway_names = tuple(gateways)
    if not gateway_names:
        raise ValueError("At least one payment gateway must be configured")
    return gateway_names[(tx_id - 1) % len(gateway_names)]


def _refresh_router_gateway_health(
    router: Any | None, gateways: Mapping[str, Any], now: float
) -> None:
    """Pass live gateway state and queue depth to routers that support gating."""
    set_health = getattr(router, "set_gateway_health", None)
    if not callable(set_health):
        return

    health = {}
    for name, gateway in gateways.items():
        resource = getattr(gateway, "resource", None)
        config = getattr(gateway, "config", None)
        health[name] = {
            "state": getattr(gateway, "state", BankState.HEALTHY),
            "queue_length": len(getattr(resource, "queue", ())),
            "in_flight": getattr(resource, "count", 0),
            "capacity": getattr(config, "capacity", 1),
        }
    set_health(health, now)


def process_transaction(
    env: simpy.Environment,
    context: TransactionContext | Mapping[str, Any],
    rail: str,
    gateway: str,
    banks: Mapping[str, BankNode],
    gateways: Mapping[str, Any],
):
    """Dispatch through gateway then issuer bank; return combined dict."""
    issuer_name = _context_value(context, "issuer_bank") or _context_value(context, "issuer", "SBI")
    issuer_node = banks.get(issuer_name)
    if issuer_node is None:
        raise KeyError(f"Unknown issuer bank in transaction context: {issuer_name}")

    gateway_node = gateways.get(gateway)
    if gateway_node is None:
        raise KeyError(f"Unknown gateway: {gateway}")

    start_time = env.now

    # --- Hop 1: gateway ---
    if hasattr(gateway_node, "process_transaction"):
        gateway_result = yield env.process(gateway_node.process_transaction(context, rail))
    else:
        # Fallback for simple {"state": BankState} test nodes
        yield env.timeout(max(0.05, random.normalvariate(0.15, 0.04)))
        state = (
            gateway_node.get("state", BankState.HEALTHY)
            if isinstance(gateway_node, Mapping)
            else getattr(gateway_node, "state", BankState.HEALTHY)
        )
        gateway_result = {
            "success": state != BankState.DOWN,
            "error_code": "GATEWAY_DOWN" if state == BankState.DOWN else None,
        }

    if not gateway_result["success"]:
        return (
            False,
            (env.now - start_time) * 1000,
            gateway_result["error_code"],
        )

    # --- Hop 2: issuer bank ---
    bank_context = context
    if isinstance(context, Mapping):
        bank_context = SimpleNamespace(network=context.get("network", "4G"))

    bank_result = yield env.process(issuer_node.process_transaction(bank_context))
    return (
        bank_result["success"],
        (env.now - start_time) * 1000,
        bank_result["error_code"],
    )


def handle_single_user_checkout(
    env: simpy.Environment,
    tx_id: int,
    timestamp: float,
    context: TransactionContext | Mapping[str, Any],
    banks: Mapping[str, BankNode],
    gateways: Mapping[str, Any],
    metrics_collector: list[TransactionRecord],
    *,
    chosen_rail: str | None = None,          # NEW
    chosen_gateway: str | None = None,
    router: Any | None = None,
    tracker: _CheckoutTracker | None = None,
):
    """Run one checkout independently from subsequent transaction arrivals."""
    try:
        # 1. NEW: prefer the router's rail, fall back to context's rail if absent
        if chosen_rail is None:
            chosen_rail = _choose_rail(context)
        if chosen_gateway is None:
            chosen_gateway = _choose_gateway(tx_id, gateways)

        success, latency_ms, error_code = yield env.process(
            process_transaction(env, context, chosen_rail, chosen_gateway, banks, gateways)
        )

        record = TransactionRecord(
            tx_id=tx_id, timestamp=timestamp, context=context,
            rail=chosen_rail, gateway=chosen_gateway,
            success=success, latency_ms=latency_ms, error_code=error_code,
        )

        if router is not None:
            # 2. NEW: pass chosen_rail to router.update
            router.update(
                context,
                chosen_rail,            # NEW argument
                chosen_gateway,
                success,
                latency_ms,
                env.now,
                error_code=error_code,
            )

        metrics_collector.append(record)
        return record
    finally:
        if tracker is not None:
            tracker.completed()


def traffic_generator(
    env: simpy.Environment,
    banks: Mapping[str, BankNode],
    gateways: Mapping[str, Any],
    metrics_collector: list[TransactionRecord],
    arrival_rate: float | None = None,
    *,
    baseline_rate: float = 30.0,
    burst_rate: float = 350.0,
    burst_start: float = 40.0,
    burst_end: float = 90.0,
    stop_at: float | None = None,
    router: Any | None = None,
    workload: Sequence[tuple[float, int, Any]] | None = None,
    verbose: bool = True,
    tracker: _CheckoutTracker | None = None,
):
    """Generate piecewise-Poisson arrivals and spawn one process per checkout.

    Set ``arrival_rate`` for a constant-rate run. Otherwise traffic follows the
    baseline/burst profile. ``stop_at`` limits arrivals while allowing callers
    to drain already-started checkouts afterward.
    """
    rates = (arrival_rate,) if arrival_rate is not None else (baseline_rate, burst_rate)
    if any(rate <= 0 for rate in rates):
        raise ValueError("arrival rates must be greater than zero")
    if burst_start < 0 or burst_end <= burst_start:
        raise ValueError("burst window must satisfy 0 <= burst_start < burst_end")
    if stop_at is not None and stop_at <= env.now:
        raise ValueError("stop_at must be later than the current simulation time")

    tx_id = 0
    try:
        if workload is not None:
            for timestamp, tx_id, context in workload:
                yield env.timeout(max(0.0, timestamp - env.now))
                _refresh_router_gateway_health(router, gateways, env.now)
                if router is not None:
                    chosen_rail, chosen_gateway = router.route(context, env.now)
                else:
                    chosen_rail = _choose_rail(context)
                    chosen_gateway = _choose_gateway(tx_id, gateways)
                if chosen_gateway not in gateways:
                    raise ValueError(f"Router selected unknown gateway: {chosen_gateway}")
                if chosen_rail not in _ALL_RAILS:
                    raise ValueError(f"Router selected unknown rail: {chosen_rail}")
                if tracker is not None:
                    tracker.started()
                env.process(
                    handle_single_user_checkout(
                        env, tx_id, timestamp, context,
                        banks, gateways, metrics_collector,
                        chosen_rail=chosen_rail,
                        chosen_gateway=chosen_gateway,
                        router=router, tracker=tracker,
                    )
                )
            return tx_id

        while stop_at is None or env.now < stop_at:
            if arrival_rate is not None:
                rate = arrival_rate
                boundaries = [stop_at] if stop_at is not None else []
            else:
                rate = burst_rate if burst_start <= env.now < burst_end else baseline_rate
                boundaries = [burst_start, burst_end]
                if stop_at is not None:
                    boundaries.append(stop_at)

            next_boundary = min(
                (b for b in boundaries if b is not None and b > env.now),
                default=None,
            )
            interval = random.expovariate(rate)
            if next_boundary is not None and env.now + interval >= next_boundary:
                yield env.timeout(next_boundary - env.now)
                continue

            yield env.timeout(interval)
            if stop_at is not None and env.now >= stop_at:
                break

            tx_id += 1
            timestamp = env.now
            context = context_generator(txn_id=str(tx_id), sim_time=timestamp)
            _refresh_router_gateway_health(router, gateways, timestamp)
            if router is not None:
                chosen_rail, chosen_gateway = router.route(context, timestamp)
            else:
                chosen_rail = _choose_rail(context)
                chosen_gateway = _choose_gateway(tx_id, gateways)
            if chosen_gateway not in gateways:
                raise ValueError(f"Router selected unknown gateway: {chosen_gateway}")
            if chosen_rail not in _ALL_RAILS:
                raise ValueError(f"Router selected unknown rail: {chosen_rail}")

            if tracker is not None:
                tracker.started()
            env.process(
                handle_single_user_checkout(
                    env, tx_id, timestamp, context,
                    banks, gateways, metrics_collector,
                    chosen_rail=chosen_rail,
                    chosen_gateway=chosen_gateway,
                    router=router, tracker=tracker,
                )
            )

            if verbose and tx_id % 5000 == 0:
                print(
                    f"[T={timestamp:.1f}s] Started {tx_id} transactions "
                    f"(current arrival rate: {rate:.0f}/s)"
                )
    finally:
        if tracker is not None:
            tracker.finish_arrivals()

    return tx_id


def _prepare_workload(
    until: float,
    baseline_rate: float,
    burst_rate: float,
    burst_start: float,
    burst_end: float,
) -> list[tuple[float, int, Any]]:
    """Pre-sample arrivals and contexts independently of router outcomes."""
    workload: list[tuple[float, int, Any]] = []
    now = 0.0
    tx_id = 0

    while now < until:
        rate = burst_rate if burst_start <= now < burst_end else baseline_rate
        boundaries = [
            boundary
            for boundary in (burst_start, burst_end, until)
            if boundary > now
        ]
        next_boundary = min(boundaries, default=None)
        interval = random.expovariate(rate)
        if next_boundary is not None and now + interval >= next_boundary:
            now = next_boundary
            continue

        now += interval
        if now >= until:
            break
        tx_id += 1
        workload.append(
            (now, tx_id, context_generator(txn_id=str(tx_id), sim_time=now))
        )

    return workload


def _print_summary(
    records: Sequence[TransactionRecord],
    until: float,
    baseline_rate: float,
    burst_rate: float,
    burst_start: float,
    burst_end: float,
) -> None:
    print("\nSimulation summary")
    print(f"  Completed transactions : {len(records)}")
    if not records:
        return

    successes = sum(record.success for record in records)
    latencies = sorted(record.latency_ms for record in records)
    p95_index = max(0, ceil(0.95 * len(latencies)) - 1)
    print(f"  Overall PSR            : {successes / len(records):.4f}")
    print(f"  Mean latency           : {sum(latencies) / len(latencies):.2f} ms")
    print(f"  P95 latency            : {latencies[p95_index]:.2f} ms")
    print(f"  Arrival throughput     : {len(records) / until:.2f} txn/s")

    gateway_records: dict[str, list[TransactionRecord]] = defaultdict(list)
    for record in records:
        gateway_records[record.gateway].append(record)

    print("  Per-gateway results:")
    for gateway_name, gateway_rows in sorted(gateway_records.items()):
        psr = sum(row.success for row in gateway_rows) / len(gateway_rows)
        mean_latency = sum(row.latency_ms for row in gateway_rows) / len(gateway_rows)
        failures = len(gateway_rows) - sum(row.success for row in gateway_rows)
        print(
            f"    {gateway_name:<10} {len(gateway_rows):>6} txn  "
            f"PSR={psr:.4f}  mean={mean_latency:.2f} ms  failures={failures}"
        )

    rail_records: dict[str, list[TransactionRecord]] = defaultdict(list)
    issuer_records: dict[str, list[TransactionRecord]] = defaultdict(list)
    for record in records:
        rail_records[record.rail].append(record)
        issuer_name = _context_value(record.context, "issuer_bank") or "UNKNOWN"
        issuer_records[issuer_name].append(record)

    print("  Per-rail PSR:")
    for rail, rail_rows in sorted(rail_records.items()):
        psr = sum(row.success for row in rail_rows) / len(rail_rows)
        print(f"    {rail:<12} {len(rail_rows):>6} txn  PSR={psr:.4f}")

        print("  Per-issuer PSR:")
    for issuer, issuer_rows in sorted(issuer_records.items()):
        psr = sum(row.success for row in issuer_rows) / len(issuer_rows)
        print(f"    {issuer:<12} {len(issuer_rows):>6} txn  PSR={psr:.4f}")

    pair_records: dict[str, list[TransactionRecord]] = defaultdict(list)
    for record in records:
        pair_records[f"{record.rail}:{record.gateway}"].append(record)

    print("  Per-(rail,gateway) pair results (top 10 by volume):")
    for pair, rows in sorted(pair_records.items(), key=lambda kv: -len(kv[1]))[:10]:
        psr = sum(row.success for row in rows) / len(rows)
        mean_lat = sum(row.latency_ms for row in rows) / len(rows)
        print(f"    {pair:<24} {len(rows):>6} txn  PSR={psr:.4f}  mean={mean_lat:>7.2f} ms")
    print("  Per-(rail,gateway) pair results (top 10 by volume):")
    for pair, rows in sorted(pair_records.items(), key=lambda kv: -len(kv[1]))[:10]:
        psr = sum(row.success for row in rows) / len(rows)
        mean_lat = sum(row.latency_ms for row in rows) / len(rows)
        print(f"    {pair:<24} {len(rows):>6} txn  PSR={psr:.4f}  mean={mean_lat:>7.2f} ms")    

    baseline_end = min(until, burst_start)
    baseline_count = sum(record.timestamp < burst_start for record in records)
    burst_end_actual = min(until, burst_end)
    burst_count = sum(
        burst_start <= record.timestamp < burst_end_actual for record in records
    )
    after_count = sum(record.timestamp >= burst_end for record in records)
    print("  Traffic windows:")
    if baseline_end > 0:
        print(
            f"    Baseline before burst: {baseline_count} txn "
            f"({baseline_count / baseline_end:.2f}/s; configured {baseline_rate:.0f}/s)"
        )
    if burst_end_actual > burst_start:
        duration = burst_end_actual - burst_start
        print(
            f"    Flash sale          : {burst_count} txn "
            f"({burst_count / duration:.2f}/s; configured {burst_rate:.0f}/s)"
        )
    if until > burst_end:
        duration = until - burst_end
        print(
            f"    Baseline after burst: {after_count} txn "
            f"({after_count / duration:.2f}/s; configured {baseline_rate:.0f}/s)"
        )


def run_simulation(
    until: float = 200.0,
    baseline_rate: float = 30.0,
    burst_rate: float = 350.0,
    burst_start: float = 40.0,
    burst_end: float = 90.0,
    seed: int | None = 42,
    router: Any | None = None,
    print_summary: bool = True,
    verbose: bool = True,
) -> list[TransactionRecord]:
    """Run the burst scenario with a fixed seeded workload and return records."""
    if until <= 0:
        raise ValueError("until must be greater than zero")
    if baseline_rate <= 0 or burst_rate <= 0:
        raise ValueError("arrival rates must be greater than zero")
    if burst_start < 0 or burst_end <= burst_start:
        raise ValueError("burst window must satisfy 0 <= burst_start < burst_end")

    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    # Generate exogenous arrivals and contexts before the SimPy run, then restore
    # the simulator RNGs. Router decisions and processing times cannot change the
    # workload seen by later transactions or by another router's benchmark pass.
    random_state = random.getstate()
    numpy_state = np.random.get_state()
    workload = _prepare_workload(
        until, baseline_rate, burst_rate, burst_start, burst_end
    )
    random.setstate(random_state)
    np.random.set_state(numpy_state)

    env = simpy.Environment()
    banks = {
        name: BankNode(env, config)
        for name, config in BANK_CONFIGURATIONS.items()
    }
    gateways = {
        name: PaymentGatewayNode(env, config)
        for name, config in PAYMENT_GATEWAY_CONFIGURATIONS.items()
    }
    metrics_collector: list[TransactionRecord] = []
    tracker = _CheckoutTracker(env)

    injector = FaultInjector(env, {**banks, **gateways}, log=verbose)
    injector.schedule_outage(
        "SBI", start_time=50.0, duration=30.0, state=BankState.DOWN
    )
    injector.schedule_outage(
        "Gateway01", start_time=65.0, duration=10.0, state=BankState.DOWN
    )

    traffic_process = env.process(
        traffic_generator(
            env,
            banks,
            gateways,
            metrics_collector,
            baseline_rate=baseline_rate,
            burst_rate=burst_rate,
            burst_start=burst_start,
            burst_end=burst_end,
            stop_at=until,
            router=router,
            workload=workload,
            verbose=verbose,
            tracker=tracker,
        )
    )

    if verbose:
        print("🚀 Starting ORBIT Simulation Engine...")
        print(
            f"  Traffic profile: {baseline_rate:.0f} txn/s baseline, "
            f"{burst_rate:.0f} txn/s from T={burst_start:g}s to T={burst_end:g}s"
        )
        print(f"  Router: {router.name if router is not None else 'Round-Robin'}")

    started_count = env.run(until=traffic_process)
    if not tracker.drained.triggered:
        env.run(until=tracker.drained)
    metrics_collector.sort(key=lambda record: record.tx_id)

    if verbose:
        print(
            f"🏁 Simulation complete! Started {started_count}; "
            f"completed {len(metrics_collector)} transactions."
        )
    if print_summary:
        _print_summary(
            metrics_collector,
            until,
            baseline_rate,
            burst_rate,
            burst_start,
            burst_end,
        )
    return metrics_collector


if __name__ == "__main__":
    run_simulation()
