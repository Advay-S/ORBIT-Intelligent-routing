from orbit.simulator.context import context_generator 
from collections import Counter 

results = []
for i in range(500000):
    txn_id = f"T{i}"
    timestamp = float(i * 3)
    results.append(context_generator(txn_id, timestamp))

for r in results : 
        if r.rail == "NETBANKING": 
            assert r.network != "2G", f"NETBANKING+2G found at txn {r.txn_id}"

for r in results:
        assert 1.0 <= r.amount_inr <= 500_000

rail_counts = Counter (r.rail for r in results)

print("Rail distribution:")
for rail, count in rail_counts.most_common():
        print(f"  {rail:<14} {count/500000:.3f}")

for r in results:
     assert 1.0 <= r.amount_inr <= 500_000

print("Context tests passed")    