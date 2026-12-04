First 200 seconds run 
Warmup: StaticPriorityRouter for 100s (seed=42)
Collected 18970 historical transactions; model trained.

Evaluation: 200s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison (200-second evaluation, First run)

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 21972 | 50.81% | 10625.68 | 35380.80 | 10808 | 3462 | 10679 |
| Circuit Breaker | 21972 | 78.00% | 6417.00 | 16917.08 | 4833 | 23 | 4704 |
| Random Forest Batch | 21972 | 92.84% | 41038.21 | 113143.81 | 1574 | 81 | 1445 |
| LinUCB (Sequential) | 21972 | 74.73% | 49333.04 | 121478.84 | 5553 | 22 | 5424 |
| LinUCB (Joint) | 21972 | 65.69% | 5396.63 | 15984.28 | 7539 | 22 | 7410 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 107 | 45.79% |
| Circuit Breaker | 107 | 79.44% |
| Random Forest Batch | 107 | 95.33% |
| LinUCB (Sequential) | 107 | 76.64% |
| LinUCB (Joint) | 107 | 59.81% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 3452 | 51.13% |
| Circuit Breaker | 3452 | 81.20% |
| Random Forest Batch | 3452 | 95.77% |
| LinUCB (Sequential) | 3452 | 78.85% |
| LinUCB (Joint) | 3452 | 83.02% |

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
| Static Priority | 17266 | 50.81% |
| Circuit Breaker | 17266 | 77.45% |
| Random Forest Batch | 17266 | 92.22% |
| LinUCB (Sequential) | 17266 | 73.93% |
| LinUCB (Joint) | 17266 | 61.64% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 154 | 45.45% |
| Circuit Breaker | 154 | 72.73% |
| Random Forest Batch | 154 | 94.16% |
| LinUCB (Sequential) | 154 | 67.53% |
| LinUCB (Joint) | 154 | 55.84% |

------------------------------------------------------------------------------------____________________________________________________________________________________

Second 200 seconds run 
Warmup: StaticPriorityRouter for 100s (seed=42)
Collected 18970 historical transactions; model trained.

Evaluation: 200s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison (200-second evaluation, Second run )

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 21972 | 50.81% | 10625.68 | 35380.80 | 10808 | 3462 | 10679 |
| Circuit Breaker | 21972 | 78.00% | 6417.00 | 16917.08 | 4833 | 23 | 4704 |
| Random Forest Batch | 21972 | 92.84% | 41038.21 | 113143.81 | 1574 | 81 | 1445 |
| LinUCB (Sequential) | 21972 | 74.73% | 49333.04 | 121478.84 | 5553 | 22 | 5424 |
| LinUCB (Joint) | 21972 | 65.69% | 5396.63 | 15984.28 | 7539 | 22 | 7410 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 107 | 45.79% |
| Circuit Breaker | 107 | 79.44% |
| Random Forest Batch | 107 | 95.33% |
| LinUCB (Sequential) | 107 | 76.64% |
| LinUCB (Joint) | 107 | 59.81% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 3452 | 51.13% |
| Circuit Breaker | 3452 | 81.20% |
| Random Forest Batch | 3452 | 95.77% |
| LinUCB (Sequential) | 3452 | 78.85% |
| LinUCB (Joint) | 3452 | 83.02% |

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
| Static Priority | 17266 | 50.81% |
| Circuit Breaker | 17266 | 77.45% |
| Random Forest Batch | 17266 | 92.22% |
| LinUCB (Sequential) | 17266 | 73.93% |
| LinUCB (Joint) | 17266 | 61.64% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 154 | 45.45% |
| Circuit Breaker | 154 | 72.73% |
| Random Forest Batch | 154 | 94.16% |
| LinUCB (Sequential) | 154 | 67.53% |
| LinUCB (Joint) | 154 | 55.84% |

------------------------------------------------------------------------------------____________________________________________________________________________________
 
 400 Seconds run 
Warmup: StaticPriorityRouter for 100s (seed=42)
Collected 18970 historical transactions; model trained.

Evaluation: 400s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 28130 | 60.94% | 8385.40 | 33458.14 | 10987 | 3462 | 10822 |
| Circuit Breaker | 28130 | 82.00% | 5099.95 | 16526.29 | 5062 | 23 | 4897 |
| Random Forest Batch | 28130 | 93.42% | 32448.26 | 109447.61 | 1850 | 81 | 1685 |
| LinUCB (Sequential) | 28130 | 79.16% | 43415.76 | 119074.14 | 5861 | 22 | 5696 |
| LinUCB (Joint) | 28130 | 72.81% | 4303.46 | 15501.64 | 7648 | 22 | 7483 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 131 | 54.96% |
| Circuit Breaker | 131 | 82.44% |
| Random Forest Batch | 131 | 95.42% |
| LinUCB (Sequential) | 131 | 80.15% |
| LinUCB (Joint) | 131 | 66.41% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 4492 | 61.80% |
| Circuit Breaker | 4492 | 84.35% |
| Random Forest Batch | 4492 | 96.22% |
| LinUCB (Sequential) | 4492 | 83.17% |
| LinUCB (Joint) | 4492 | 86.64% |

## Per-rail PSR — NETBANKING

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 1272 | 60.85% |
| Circuit Breaker | 1272 | 81.53% |
| Random Forest Batch | 1272 | 93.32% |
| LinUCB (Sequential) | 1272 | 79.09% |
| LinUCB (Joint) | 1272 | 82.00% |

## Per-rail PSR — UPI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 22043 | 60.85% |
| Circuit Breaker | 22043 | 81.60% |
| Random Forest Batch | 22043 | 92.84% |
| LinUCB (Sequential) | 22043 | 78.39% |
| LinUCB (Joint) | 22043 | 69.57% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 192 | 55.73% |
| Circuit Breaker | 192 | 77.08% |
| Random Forest Batch | 192 | 94.79% |
| LinUCB (Sequential) | 192 | 74.48% |
| LinUCB (Joint) | 192 | 64.58% |

------------------------------------------------------------------------------------____________________________________________________________________________________


Evaluation: 800s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 40011 | 71.72% | 6010.99 | 30160.06 | 11317 | 3462 | 11083 |
| Circuit Breaker | 40011 | 86.28% | 3705.16 | 15612.40 | 5489 | 23 | 5255 |
| Random Forest Batch | 40011 | 94.24% | 22931.06 | 102504.48 | 2305 | 81 | 2071 |
| LinUCB (Sequential) | 40011 | 83.80% | 30643.99 | 114472.48 | 6480 | 22 | 6246 |
| LinUCB (Joint) | 40011 | 80.37% | 3144.82 | 14448.08 | 7855 | 22 | 7621 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 186 | 67.20% |
| Circuit Breaker | 186 | 86.56% |
| Random Forest Batch | 186 | 96.24% |
| LinUCB (Sequential) | 186 | 84.95% |
| LinUCB (Joint) | 186 | 75.27% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 6349 | 72.11% |
| Circuit Breaker | 6349 | 87.62% |
| Random Forest Batch | 6349 | 96.55% |
| LinUCB (Sequential) | 6349 | 87.53% |
| LinUCB (Joint) | 6349 | 89.98% |

## Per-rail PSR — NETBANKING

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 1821 | 71.22% |
| Circuit Breaker | 1821 | 85.83% |
| Random Forest Batch | 1821 | 93.68% |
| LinUCB (Sequential) | 1821 | 83.58% |
| LinUCB (Joint) | 1821 | 86.66% |

## Per-rail PSR — UPI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 31391 | 71.72% |
| Circuit Breaker | 31391 | 86.07% |
| Random Forest Batch | 31391 | 93.78% |
| LinUCB (Sequential) | 31391 | 83.08% |
| LinUCB (Joint) | 31391 | 78.15% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 264 | 67.80% |
| Circuit Breaker | 264 | 82.58% |
| Random Forest Batch | 264 | 96.21% |
| LinUCB (Sequential) | 264 | 80.68% |
| LinUCB (Joint) | 264 | 72.73% |



------------------------------------------------------------------------------------____________________________________________________________________________________




Evaluation: 1000 seconds per router (seed=42)


## Overall comparison (1000-second evaluation)

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 46066 | 75.04% | 5272.34 | 28203.27 | 11496 | 3462 | 11226 |
| Circuit Breaker | 46066 | 87.63% | 3270.31 | 14965.82 | 5697 | 23 | 5427 |
| Random Forest Batch | 46066 | 94.43% | 19969.81 | 99804.36 | 2565 | 81 | 2295 |
| LinUCB (Sequential) | 46066 | 85.22% | 26668.93 | 112285.77 | 6807 | 22 | 6537 |
| LinUCB (Joint) | 46066 | 82.65% | 2783.86 | 13957.12 | 7993 | 22 | 7723 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 213 | 70.89% |
| Circuit Breaker | 213 | 88.26% |
| Random Forest Batch | 213 | 96.24% |
| LinUCB (Sequential) | 213 | 86.85% |
| LinUCB (Joint) | 213 | 77.46% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 7309 | 75.45% |
| Circuit Breaker | 7309 | 88.71% |
| Random Forest Batch | 7309 | 96.78% |
| LinUCB (Sequential) | 7309 | 88.89% |
| LinUCB (Joint) | 7309 | 90.89% |

## Per-rail PSR — NETBANKING

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 2100 | 74.24% |
| Circuit Breaker | 2100 | 86.86% |
| Random Forest Batch | 2100 | 93.52% |
| LinUCB (Sequential) | 2100 | 84.95% |
| LinUCB (Joint) | 2100 | 87.95% |

## Per-rail PSR — UPI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 36137 | 75.06% |
| Circuit Breaker | 36137 | 87.48% |
| Random Forest Batch | 36137 | 93.98% |
| LinUCB (Sequential) | 36137 | 84.50% |
| LinUCB (Joint) | 36137 | 80.76% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 307 | 71.99% |
| Circuit Breaker | 307 | 84.69% |
| Random Forest Batch | 307 | 96.74% |
| LinUCB (Sequential) | 307 | 83.39% |
| LinUCB (Joint) | 307 | 75.90% |

------------------------------------------------------------------------------------____________________________________________________________________________________


Warmup: StaticPriorityRouter for 100s (seed=42)
Collected 18970 historical transactions; model trained.

Evaluation: 10000s per router (seed=42)
  Running Static Priority...
  Running Circuit Breaker...
  Running Random Forest Batch...
  Running LinUCB (Sequential)...
  Running LinUCB (Joint)...

## Overall comparison (10000-second evaluation)

| Router | Txns | PSR | Mean Lat (ms) | P95 Lat (ms) | Failed | Recovery Lag (txn) | Cumulative Regret |
|---|---:|---:|---:|---:|---:|---:|---:|
| Static Priority | 316362 | 93.47% | 1105.30 | 1592.18 | 20671 | 3462 | 18821 |
| Circuit Breaker | 316362 | 94.86% | 820.35 | 1713.36 | 16258 | 23 | 14408 |
| Random Forest Batch | 316362 | 95.32% | 3248.95 | 12095.50 | 14808 | 81 | 12958 |
| LinUCB (Sequential) | 316362 | 92.70% | 4220.18 | 18846.91 | 23100 | 22 | 21250 |
| LinUCB (Joint) | 316362 | 95.16% | 748.13 | 1063.32 | 15306 | 22 | 13456 |

## Per-rail PSR — BNPL_EMI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 1443 | 92.72% |
| Circuit Breaker | 1443 | 95.08% |
| Random Forest Batch | 1443 | 96.74% |
| LinUCB (Sequential) | 1443 | 92.10% |
| LinUCB (Joint) | 1443 | 92.45% |

## Per-rail PSR — CARDS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 49698 | 93.50% |
| Circuit Breaker | 49698 | 94.74% |
| Random Forest Batch | 49698 | 97.27% |
| LinUCB (Sequential) | 49698 | 93.25% |
| LinUCB (Joint) | 49698 | 96.47% |

## Per-rail PSR — NETBANKING

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 14246 | 92.45% |
| Circuit Breaker | 14246 | 94.07% |
| Random Forest Batch | 14246 | 94.69% |
| LinUCB (Sequential) | 14246 | 91.47% |
| LinUCB (Joint) | 14246 | 95.55% |

## Per-rail PSR — UPI

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 248869 | 93.52% |
| Circuit Breaker | 248869 | 94.93% |
| Random Forest Batch | 248869 | 94.94% |
| LinUCB (Sequential) | 248869 | 92.66% |
| LinUCB (Joint) | 248869 | 94.91% |

## Per-rail PSR — WALLETS

| Router | Txns | PSR |
|---|---:|---:|
| Static Priority | 2106 | 93.59% |
| Circuit Breaker | 2106 | 94.73% |
| Random Forest Batch | 2106 | 97.15% |
| LinUCB (Sequential) | 2106 | 93.45% |
| LinUCB (Joint) | 2106 | 93.11% |

------------------------------------------------------------------------------------____________________________________________________________________________________

