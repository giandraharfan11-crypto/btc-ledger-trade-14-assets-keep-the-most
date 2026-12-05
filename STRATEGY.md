# STRATEGY.md — BTC Ledger bot

## The game

Start with 1.0 BTC of paper money. Every 15 minutes the replay sends one
candle per asset (ETH, SOL, RAY, each quoted in BTC) and the bot answers
buy / sell / hold with a size of 20–100% of total holdings. Every trade
fills at the next candle's open and pays a 0.3% fee. Score = final BTC ×
(1 − worst drawdown). An entry needs at least one filled trade to take a
prize; a bot that only holds scores exactly 1.0 BTC but ranks below every
entry that traded.

## The idea

Crypto-vs-BTC trends on 15-minute candles persist for hours, but single
candles are mostly noise — the kit's own momentum baseline (buy 20% on any
up candle, sell everything on any down candle) trades 440 times in the
practice window, pays ~0.6% per round trip, and finishes at 0.788 BTC with
a 21.2% drawdown. This bot trades rarely, only on strong confirmed moves,
and exits fast when the move breaks:

1. **Enter on confirmed momentum.** Buy when an asset's close is at least
   **+2.0% above its close 8 candles (2 hours) ago** AND the last **3
   closes rose consecutively**. The 2% bar filters out chop; the 3-candle
   confirmation filters out one-candle spikes. Size: **30% of total
   holdings** per asset, so up to three positions can be held at once
   without ever over-committing to a single asset.
2. **Exit on reversal or trailing stop.** Sell the whole position when the
   8-candle momentum falls to **−1.5% or worse** with 3 consecutively
   falling closes, OR when the close drops **3% below the highest close
   since entry**. The trailing stop caps the damage of a sudden reversal
   that momentum alone would catch a few candles late.
3. **Otherwise hold.** No trades in chop, no averaging down, no leverage,
   no prediction of the next candle — only the trend that has already
   printed.

## Why these numbers

Parameters were chosen by sweeping the practice window (1–4 Dec 2026) and
then checking the finalists on stress windows built from the same data —
the window run backwards in time and the window with prices inverted
(synthetic bear markets of about −9% per asset). The chosen set was the
best on average across bull and bear regimes and the best in the worst
regime, not the single best point on the practice window:

| Window | Score (pBTC) | Final BTC | Worst drawdown | Trades |
|---|---|---|---|---|
| Practice, full (1–4 Dec) | 1,037,241,391,498 | 1,056,046,073,849 | 17,806 ppm (1.78%) | 7 |
| Practice, first half | 992,600,000,000* | ~1.00 | ~1% | — |
| Practice, second half | 1,037,300,000,000* | ~1.05 | ~1.8% | — |
| Time-reversed (bear) | 959,700,000,000* | ~0.98 | ~2.5% | — |
| Price-inverted (bear) | 973,300,000,000* | ~0.98 | ~2.5% | — |

\* Full-window row is the exact local-replica score; the other rows are
rounded from the same local replica (the shipped `main.py` reproduces the
tested parameter set decision-for-decision: 0 diffs over all 864 practice
lines). The exact practice score from `grade-local` is in the build
report.

Rejected alternatives: EMA crossovers (score ~0.62–0.74, 189–283 trades —
pure whipsaw), pyramiding into winners (bear case collapses to ~0.84),
40–50% position sizes (better in the bull window, much worse in the bear
windows), and trailing stops tighter than 3% (exit winning trends early).

## Bookkeeping

The bot reconstructs its own ledger from the stdin lines alone, using the
same integer arithmetic as the house engine: a buy decided on a line fills
at the open of that asset's next candle (spend fixed at decision time,
0.3% fee); a sell fills the same way. If the asset's next line arrives
later than one step after the decision, the order was rejected and nothing
changed. This gives it the true total holdings E (BTC balance + positions
at latest closes) for sizing every buy, and it never asks for BTC it does
not have. No randomness, no network, no files read: the same input always
produces the same answers.

## Limits

The parameters were fitted on one 3-day practice window plus synthetic
stress windows from the same data. The final window (11–14 Dec 2026) is
unseen and may behave differently — a flat market means few or no trades
beyond the first confirmed move, and a violent reversal is exactly what
the trailing stop is for. Nothing here guarantees a prize; it is a
disciplined trend-follower built to keep drawdowns shallow while it rides
real moves.
