# 💳 ORBIT: Joint Rail-Gateway Optimization for Indian Payment Routing

[![Python 3.11](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![arXiv](https://img.shields.io/badge/arXiv-Under%20Review-b31b1b.svg)](https://arxiv.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **"When Does Joint Rail-Gateway Optimization Pay Off?"** 
> A Sample-Complexity Study of Contextual Bandits for Indian Payment Routing.

## 📖 The Problem: The Sequential Flaw
In India, digital payments route across six heterogeneous rails (UPI, IMPS, Cards, NEFT, NACH, RTGS). Current production systems (like Razorpay and Juspay) treat this as a **sequential decision**: they commit to a rail based on static rules, and *then* pick a gateway. 
When a bank's UPI server goes down, its IMPS server is often degraded too. Sequential systems are structurally blind to this correlation, leading to massive queue saturation and failed transactions during flash sales or outages.

## 🚀 Our Solution: ORBIT
ORBIT is a **Joint (Rail, Gateway) Contextual Bandit** built on Discounted LinUCB. Instead of picking a rail and then a gateway, ORBIT evaluates all 36 combinations simultaneously.
- **12-Dimensional Context:** Routes based on issuer bank, network (2G/4G), time of day, and amount.
- **Failure-Classified Rewards:** Ignores customer-caused errors (like Z9 - insufficient funds) so the model doesn't incorrectly punish healthy gateways.
- **Non-Stationary Adaptation:** Uses a discount factor (\(\gamma=0.995\)) to instantly "forget" gateways that were good an hour ago but are failing right now.

## 📊 The Results (316,000+ Transactions)
While the Joint bandit suffers an initial sample-complexity penalty, it converges at scale to beat traditional batch ML models, while massively reducing latency.

| Router Architecture | Payment Success Rate (PSR) | Mean Latency | Key Insight |
| :--- | :---: | :---: | :--- |
| Static Priority | 93.47% | 1,105 ms | The baseline floor |
| Random Forest (Batch) | 95.32% | 3,249 ms | High PSR, but suffers from queue saturation |
| Sequential LinUCB | 92.70% | 4,220 ms | Fails to balance traffic load |
| **Joint LinUCB (ORBIT)** | **95.16%** | **748 ms** | **Wins on the Pareto Frontier** |

> 💡 **The Latency Breakthrough:** ORBIT reduces mean latency by **5.6x** compared to the sequential bandit. By naturally exploring multiple gateways, it prevents queue saturation on a single endpoint during flash sales.

## 📈 Visualizing the Breakthrough

![PSR Convergence Curve](docs/fig_convergence_page-0001.jpg)
*The Joint bandit initially underperforms due to exploration costs, but overtakes the sequential baseline at scale (10,000s).*

![Pareto Frontier](docs/fig_pareto.png)
*ORBIT sits on the Pareto frontier: it achieves >95% PSR with sub-second latency, avoiding the queue saturation that plagues the Random Forest baseline.*

![Bar](docs/fig_bar.jpg)
*It is a simple horizontal or vertical bar chart comparing the final Payment Success Rate (PSR) of all five routing models.*

![Heatmap](docs/fig_heatmap.jpg)
The heatmap represents the success rate of every gateway across every rail*

## 🏗️ System Architecture

```mermaid
flowchart TD
    %% Define Styles
    classDef traffic fill:#4A5568,stroke:#2D3748,stroke-width:2px,color:#fff;
    classDef ml fill:#2B6CB0,stroke:#1A365D,stroke-width:2px,color:#fff;
    classDef action fill:#319795,stroke:#234E52,stroke-width:2px,color:#fff;
    classDef fault fill:#E53E3E,stroke:#742A2A,stroke-width:2px,color:#fff;
    
    A[Poisson Process Generator]:::traffic --> B[Transaction Context]:::traffic
    B --> C[12-Dimensional Context Vector]:::ml
    C --> D{Joint Action Space}:::action
    D -->|Calculate UCB Score| E[Exploration + Exploitation]:::ml
    E --> F[Select Rail + Gateway]:::action
    F --> G[Payment Gateway Node]:::traffic
    G --> H[Issuer Bank Node]:::traffic
    I[Fault Injector]:::fault -.->|Chaos Engineering| G
    H --> J{Outcome}
    J -->|Success| K[Reward: 1.0]:::feedback
    J -->|Customer Error Z9/Z7| L[Discard Update]:::fault
    K --> N[Update Matrices]:::feedback
    N -.->|Online Learning Loop| D
```
## 🖥️ Interactive Dashboard
Don't just read the logs—see the algorithm learn! We built a Streamlit dashboard to visualize the Pareto frontier, the convergence curves, and per-rail success rates.
```bash
streamlit run dashboard.py
```
⚙️ Quickstart
1. Clone the repo and setup environment:
```bash
git clone https://github.com/Advay-S/ORBIT-Intelligent-routing.git
cd ORBIT-Intelligent-routing
uv sync  # Or: pip install -r requirements.txt
2. Run a simulation:
```

# Run a quick 200-second benchmark
```bash
python main.py --seconds 200
```
# Run the full 10,000-second sweep (316,000+ transactions)
```bash
python main.py --seconds 10000
```

3. View the Dashboard:

```bash
streamlit run dashboard.py
```

📂 Project Structure
```
ORBIT-Intelligent-routing/
│
├── dashboard.py            # Interactive Streamlit visualization UI
├── main.py                 # CLI entry point for benchmark sweeps
├── .streamlit/             # UI configuration
│
├── orbit/                  # Core Simulation & ML Package
│   ├── simulator/          # SimPy Engine (Queues, Latency, Fault Injection)
│   ├── router/             # ML Models (LinUCB, Random Forest, Static)
│   └── context/            # 12-Dimensional Context Vector Builder
│
├── results/                # Raw JSON/Markdown logs & chart generation scripts
└── paper/                  # LaTeX manuscript source
```
