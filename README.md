# XAUUSD Martingale/Grid Expert Advisor (EA)

This project contains the source code and documentation for a custom Expert Advisor designed for the XAUUSD (Gold) market, based on the principles of the Martingale/Grid strategy observed in the commercial "Trend AI EA mt5" product. The goal is to create a robust, configurable, and potentially profitable system for high-volatility assets.

## 1. Project Overview

The Expert Advisor implements a Martingale/Grid strategy, which involves opening a series of trades in the same direction at predetermined price intervals (`GridStep`). If the market moves against the position, subsequent trades are opened with an increasing lot size (`LotMultiplier`) to lower the average entry price and recover the entire series with a small profit when the market reverses.

## 2. Strategy Definition for XAUUSD

The strategy is specifically tailored for XAUUSD (Gold) due to its high volatility and tendency for strong mean-reversion moves, which are favorable for grid systems.

### Core Logic

| Component | Description |
| :--- | :--- |
| **Symbol** | XAUUSD (Gold) |
| **Timeframe** | M15 (15-minute chart) |
| **Entry Signal** | **Trend Confirmation:** A custom trend filter (e.g., a combination of Moving Averages) will be used to ensure the initial trade is placed in the direction of the medium-term trend. The original EA used a proprietary "Trend Ai indicator," which this custom EA attempts to emulate with a robust, standard indicator setup. |
| **Trade Management** | **Martingale/Grid:** If the initial trade moves against the position, a grid of orders is placed. The entire series is closed when the cumulative profit reaches the target Take Profit. |

### Key Parameters (Inferred from Trade History)

The analysis of the provided trade history (`2341644.history.csv`) revealed the following critical settings used in the commercial EA's live operation, which will form the basis of this custom EA:

| Parameter Name | Value | Notes |
| :--- | :--- | :--- |
| `InitialLot` | **0.01** | The smallest starting lot size. |
| `LotMultiplier` | **2.0** | The ratio of lot size increase for subsequent grid orders. |
| `GridStep` | **500 points** | This is equivalent to **50 pips** on XAUUSD (where 1 pip = $0.01). This is a conservative step size for Gold's volatility. |
| `TakeProfit` | **500 points** | The cumulative profit target for the entire trade series, equivalent to **50 pips**. |
| `MaxOrders` | **8** | A conservative limit to the number of open trades in a series to manage drawdown. |
| `MagicNumber` | **144401** | Unique ID to manage trades opened by this EA. |

## 3. Project Structure

```
mql5-format/
├── MQL5/
│   └── Experts/
│       └── XAUUSD_Martingale_EA.mq5  <- The Expert Advisor source code
├── 2341644.history.csv              <- User-provided trade history
├── analyze_history.py               <- Python script used for analysis
└── README.md                        <- This documentation file
```

## 4. Next Steps

The next phase will involve developing the MQL5 code for the `XAUUSD_Martingale_EA.mq5` file, implementing the strategy and parameters defined above.

---
*Project created by Manus AI.*
