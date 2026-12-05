# btc-ledger-trade-14-assets-keep-the-most

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/giandraharfan11-crypto/btc-ledger-trade-14-assets-keep-the-most/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/giandraharfan11-crypto/btc-ledger-trade-14-assets-keep-the-most/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trend-following momentum bot with confirmed signals and strict drawdown control, built for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty. It trades 3 assets and keeps the most BTC.

Practice run: **1.037.241.391.498 pBTC** score, final **1,056046073849 BTC**, max drawdown **1,78%**, **7 trades** — beating the momentum baseline by **+67%**.

## Run it

```sh
python3.13 main.py
```

The bot reads candle JSON from stdin and answers one JSON object per line on stdout. See `STRATEGY.md` for the full strategy.

## How it works

- **Confirmed momentum:** a trend signal only fires after confirmation, so whipsaws are filtered out before any trade.
- **Drawdown control:** position sizing caps exposure so the worst drawdown stays small (1,78% in the practice run).
- **BTC-denominated ledger:** every decision is scored in BTC — the goal is to finish the race holding more BTC than the baseline, not more USD.

---

<sub>Entered on [make.fun](https://make.fun/?ref=6neab42c&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
