# BTC Ledger bot: confirmed multi-candle momentum with a trailing stop.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle line on stdin per asset
# (ETH, SOL, RAY, quoted in pBTC per whole unit), one JSON decision line on
# stdout per line, nothing else on either stream. Read until end of input,
# then exit. Python 3.13, standard library only, no network, no files read,
# no randomness: the same input always gives the same answers.
#
# Strategy (see STRATEGY.md for the full reasoning):
#   - Enter when an asset's close is at least +2.0% above its close 8 candles
#     (2 hours) ago AND the last 3 closes rose consecutively: a confirmed
#     uptrend, not a one-candle flicker. Buy 30% of total holdings.
#   - Exit the whole position when the 8-candle momentum falls to -1.5% or
#     worse with 3 consecutively falling closes, OR when the close drops 3%
#     below the highest close since entry (trailing stop).
#   - Otherwise hold. Few trades, small drawdowns: each round trip costs
#     0.6% in fees, so the bot only trades on strong, confirmed moves.
#
# The bot tracks its own ledger from the lines alone, exactly mirroring the
# house engine's integer arithmetic: a buy decided on a line fills at the
# open of that asset's next candle (spend fixed at decision time, 0.3% fee);
# a sell fills the same way. When the next line for the asset arrives later
# than one step after the decision, the order was rejected and nothing
# changed. This lets it size every buy off its true total holdings E
# (BTC balance + positions at latest closes) and never ask for BTC it lacks.

import json
import sys

STEP_MS = 15 * 60 * 1000
QTY_PER_UNIT = 10 ** 12

LOOKBACK = 8          # candles (2 hours) for the momentum window
BUY_BPS = 200         # enter when 8-candle momentum >= +2.0%
SELL_BPS = -150       # exit when 8-candle momentum <= -1.5%
CONFIRM = 3           # consecutive closes in the signal's direction
BUY_PCT = 30          # % of total holdings spent per entry
SELL_PCT = 100        # exit sells the whole position
TRAIL_BPS = 300       # trailing stop: 3% below the peak since entry

HOLD = {"action": "hold"}


def after_fee(x):
    return x * 9970 // 10000


def value(qty, price):
    return qty * price // QTY_PER_UNIT


class Bot:
    def __init__(self):
        self.btc = 10 ** 12               # start: 1 BTC, in pBTC
        self.qty = {}                     # asset -> quantity held (1e-12 units)
        self.latest = {}                  # asset -> latest close (pBTC)
        self.closes = {}                  # asset -> list of closes seen
        self.pending = {}                 # asset -> (side, amount, t)
        self.peak = {}                    # asset -> highest close since entry

    def equity(self):
        e = self.btc
        for asset, q in self.qty.items():
            if q > 0:
                e += value(q, self.latest[asset])
        return e

    def _settle_pending(self, asset, t, open_):
        """Apply the fill of the order decided on this asset's previous line.
        It filled at this candle's open when this is the very next step; a
        later line means the order was rejected and nothing changed."""
        pend = self.pending.pop(asset, None)
        if pend is None:
            return
        side, amount, decided_t = pend
        if t != decided_t + STEP_MS:
            return
        if side == "buy":
            q = after_fee(amount) * QTY_PER_UNIT // open_
            if q == 0:
                return
            self.btc -= amount
            self.qty[asset] = self.qty.get(asset, 0) + q
            # Seed the trailing-stop peak from the last close seen before
            # this fill (the close of the candle the order was decided on);
            # later closes raise it as the position gains.
            self.peak[asset] = self.latest.get(asset, 0)
        else:
            gross = value(amount, open_)
            self.btc += after_fee(gross)
            left = self.qty.get(asset, 0) - amount
            self.qty[asset] = left if left > 0 else 0
            if self.qty[asset] == 0:
                self.peak.pop(asset, None)

    def _confirmed(self, hist, up):
        """True when the last CONFIRM closes moved strictly in one direction
        (fewer than CONFIRM closes seen so far counts as confirmed: the
        momentum test below is the real gate)."""
        if len(hist) < CONFIRM:
            return True
        seg = hist[-CONFIRM:]
        if up:
            return all(seg[i + 1] > seg[i] for i in range(CONFIRM - 1))
        return all(seg[i + 1] < seg[i] for i in range(CONFIRM - 1))

    def _momentum_bps(self, hist):
        """8-candle return in basis points, or None while history is short."""
        if len(hist) <= LOOKBACK:
            return None
        ref = hist[-1 - LOOKBACK]
        return (hist[-1] - ref) * 10000 // ref

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
        if not isinstance(asset, str) or type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        open_i, close_i = int(open_), int(close)
        if open_i <= 0 or close_i <= 0:
            return HOLD

        self._settle_pending(asset, t, open_i)
        self.latest[asset] = close_i
        hist = self.closes.setdefault(asset, [])
        hist.append(close_i)

        held = self.qty.get(asset, 0) > 0
        mom = self._momentum_bps(hist)
        if held and TRAIL_BPS and self.peak.get(asset):
            if close_i > self.peak[asset]:
                self.peak[asset] = close_i

        if held:
            trail_hit = False
            if TRAIL_BPS and self.peak.get(asset):
                trail_hit = close_i * 10000 < self.peak[asset] * (10000 - TRAIL_BPS)
            reversal = (mom is not None and mom <= SELL_BPS
                        and self._confirmed(hist, up=False))
            if trail_hit or reversal:
                want = self.equity() * SELL_PCT // 100
                q = want * QTY_PER_UNIT // close_i
                left = self.qty.get(asset, 0)
                sell_q = q if q < left else left
                self.pending[asset] = ("sell", sell_q, t)
                return {"action": "sell", "pct": SELL_PCT}
            return HOLD

        if mom is not None and mom >= BUY_BPS and self._confirmed(hist, up=True):
            want = self.equity() * BUY_PCT // 100
            if want <= self.btc:
                self.pending[asset] = ("buy", want, t)
                return {"action": "buy", "pct": BUY_PCT}
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
