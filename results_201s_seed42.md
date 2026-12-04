Warmup: StaticPriorityRouter for 100s (seed=42)
Collected 18970 historical transactions; model trained.

Evaluation: 201s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 21995 | 50.86% | 10614.92 | 35380.66 | 10809 | 3462 | 10680 |
| Circuit Breaker | 21995 | 78.02% | 6410.73 | 16916.44 | 4835 | 23 | 4706 |
| Random Forest Batch | 21995 | 92.77% | 41002.90 | 113106.65 | 1591 | 81 | 1462 |
| LinUCB (Sequential) | 21995 | 74.75% | 49352.78 | 121476.07 | 5553 | 22 | 5424 |
| LinUCB (Joint) | 21995 | 65.73% | 5391.42 | 15983.58 | 7538 | 22 | 7409 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 108 | 46.30% |
| Circuit Breaker | 108 | 79.63% |
| Random Forest Batch | 108 | 95.37% |
| LinUCB (Sequential) | 108 | 76.85% |
| LinUCB (Joint) | 108 | 60.19% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 3457 | 51.20% |
| Circuit Breaker | 3457 | 81.20% |
| Random Forest Batch | 3457 | 95.81% |
| LinUCB (Sequential) | 3457 | 78.88% |
| LinUCB (Joint) | 3457 | 83.05% |

## Per-rail PSR — NETBANKING

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 993 | 51.16% |
| Circuit Breaker | 993 | 77.24% |
| Random Forest Batch | 993 | 92.95% |
| LinUCB (Sequential) | 993 | 75.13% |
| LinUCB (Joint) | 993 | 78.05% |

## Per-rail PSR — UPI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 17283 | 50.85% |
| Circuit Breaker | 17283 | 77.46% |
| Random Forest Batch | 17283 | 92.13% |
| LinUCB (Sequential) | 17283 | 73.96% |
| LinUCB (Joint) | 17283 | 61.68% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 154 | 45.45% |
| Circuit Breaker | 154 | 72.73% |
| Random Forest Batch | 154 | 93.51% |
| LinUCB (Sequential) | 154 | 67.53% |
| LinUCB (Joint) | 154 | 55.84% |
