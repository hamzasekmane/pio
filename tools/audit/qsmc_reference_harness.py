#!/usr/bin/env python3
"""QSMC v1.70 reference-model audit harness (Phase 0).

Purpose
-------
MetaEditor compilation and MetaTrader test execution are unavailable in this
environment (BLOCKED). To avoid asserting unverified claims, this harness
contains faithful Python ports of the exact MQL5 logic under audit:

  * CQSMCSignalRegistry::Register/Update   (Include/QSMC/QSMC_SignalRegistry.mqh)
  * CQSMCZones::Add/Update                 (Include/QSMC/QSMC_SvpZones.mqh)
  * CQSMCLiquidityBook::Add                (Include/QSMC/QSMC_SvpLiquidity.mqh)
  * QSMC_Session::Build                    (Include/QSMC/QSMC_SvpSession.mqh)

Each scenario runs twice: with the repository logic ("OLD") and with the
audited logic ("NEW"). Scenarios replay the expectations encoded in the
existing MQL5 test scripts (Test_SignalLifecycle, Test_AuditSignalEdges,
Test_Zones_TemporalOB, Test_AuditLiquidity) plus targeted defect probes.

This harness is evidence for logic-level findings. It does NOT replace
compilation of the MQL5 sources or execution inside MetaTrader.
"""

import math

# ---- enums (QSMC_Types.mqh) -------------------------------------------------
BULL, NEUTRAL, BEAR = 1, 0, -1
(SIG_DETECTED, SIG_WATCHING, SIG_APPROACHING, SIG_TOUCHED, SIG_WAITING,
 SIG_CONFIRMED, SIG_INVALIDATED, SIG_EXPIRED, SIG_COMPLETED) = range(9)
ZONE_ACTIVE, ZONE_TOUCHED, ZONE_MITIGATED, ZONE_INVALID = 0, 1, 2, 3
LIQ_ACTIVE, LIQ_SWEPT, LIQ_ACCEPTED, LIQ_INVALIDATED = 0, 1, 2, 3
MAX_SIGNALS, MAX_ZONES, MAX_LIQ = 128, 256, 256


class Bar:
    __slots__ = ("time", "high", "low", "close")

    def __init__(self, time, high, low, close):
        self.time, self.high, self.low, self.close = time, high, low, close


class Check:
    def __init__(self):
        self.rows = []

    def expect(self, label, cond):
        self.rows.append((label, bool(cond)))


# ---- CQSMCSignalRegistry port ----------------------------------------------
class SignalRegistry:
    def __init__(self, new_logic):
        self.new = new_logic
        self.s = []
        self.seq = 0

    def register(self, direction, event_t, avail_t, level, invalidation,
                 expiry, target=0.0):
        """Port of Register: dedup key (event_time, direction, level,
        available_time); capacity policy at the end."""
        if direction == NEUTRAL:
            return 0
        for x in self.s:
            if (x["event_time"] == event_t and x["direction"] == direction
                    and x["level"] == level and x["available_time"] == avail_t):
                return x["id"]
        if len(self.s) >= MAX_SIGNALS:
            if self.new:                       # audited: evict terminal entries
                self.s = [x for x in self.s
                          if x["state"] < SIG_INVALIDATED]
            if len(self.s) >= MAX_SIGNALS:     # all-active full: reject (policy)
                return 0
        self.seq += 1
        self.s.append({
            "id": self.seq, "state": SIG_DETECTED, "direction": direction,
            "event_time": event_t, "available_time": avail_t,
            "touch_time": 0, "confirmation_time": 0, "termination_time": 0,
            "last_update_time": avail_t, "level": level,
            "distance": math.inf, "invalidation": invalidation,
            "target": target, "expiry_time": expiry,
        })
        return self.seq

    @staticmethod
    def _transition(x, state, t):
        x["state"] = state
        if state == SIG_TOUCHED:
            x["touch_time"] = t
        if state == SIG_CONFIRMED:
            x["confirmation_time"] = t
        if state in (SIG_INVALIDATED, SIG_EXPIRED, SIG_COMPLETED):
            x["termination_time"] = t

    def update(self, bar, prev, approach_distance, touch_distance):
        """Port of Update. OLD mirrors the repository line-for-line; NEW is
        the audited rule set (see audit report, Finding F-1)."""
        for x in self.s:
            if (bar.time <= x["available_time"]
                    or bar.time <= x["last_update_time"]):
                continue
            if x["state"] >= SIG_INVALIDATED:
                continue
            x["last_update_time"] = bar.time
            invalidated = (
                x["invalidation"] != 0 and
                (bar.low <= x["invalidation"] if x["direction"] == BULL
                 else bar.high >= x["invalidation"]))
            target_hit = (
                x["target"] > 0 and
                (bar.high >= x["target"] if x["direction"] == BULL
                 else bar.low <= x["target"]))
            if invalidated:
                self._transition(x, SIG_INVALIDATED, bar.time)
                continue
            if x["expiry_time"] > 0 and bar.time >= x["expiry_time"]:
                self._transition(x, SIG_EXPIRED, bar.time)
                continue
            if x["state"] == SIG_CONFIRMED:
                if target_hit:
                    self._transition(x, SIG_COMPLETED, bar.time)
                continue
            x["distance"] = abs(bar.close - x["level"])
            band_touch = (bar.low <= x["level"] + touch_distance and
                          bar.high >= x["level"] - touch_distance)

            if not self.new:
                # ---- repository logic (OLD) ----
                if x["state"] == SIG_DETECTED:
                    self._transition(x, SIG_WATCHING, bar.time)
                    continue
                if x["state"] == SIG_WATCHING:
                    if x["distance"] <= approach_distance:
                        self._transition(x, SIG_APPROACHING, bar.time)
                    continue
                if x["state"] == SIG_APPROACHING:
                    if band_touch:
                        self._transition(x, SIG_TOUCHED, bar.time)
                    continue
            else:
                # ---- audited logic (NEW) ----
                close_through = (bar.close >= x["level"]
                                 if x["direction"] == BULL
                                 else bar.close <= x["level"])
                touched = band_touch and close_through
                if x["state"] == SIG_DETECTED:
                    if touched:
                        self._transition(x, SIG_TOUCHED, bar.time)
                    elif x["distance"] <= approach_distance:
                        self._transition(x, SIG_APPROACHING, bar.time)
                    else:
                        self._transition(x, SIG_WATCHING, bar.time)
                    continue
                if x["state"] == SIG_WATCHING:
                    if touched:
                        self._transition(x, SIG_TOUCHED, bar.time)
                    elif x["distance"] <= approach_distance:
                        self._transition(x, SIG_APPROACHING, bar.time)
                    continue
                if x["state"] == SIG_APPROACHING:
                    if touched:
                        self._transition(x, SIG_TOUCHED, bar.time)
                    continue

            if x["state"] == SIG_TOUCHED:
                self._transition(x, SIG_WAITING, bar.time)
                continue
            if x["state"] == SIG_WAITING:
                if x["direction"] == BULL:
                    confirm = (bar.close > x["level"] and
                               bar.close > prev.high)
                else:
                    confirm = (bar.close < x["level"] and
                               bar.close < prev.low)
                if confirm:
                    self._transition(x, SIG_CONFIRMED, bar.time)


# ---- CQSMCZones port --------------------------------------------------------
class ZoneBook:
    def __init__(self, new_logic):
        self.new = new_logic
        self.z = []
        self.seq = 0

    def add(self, kind, direction, event_t, avail_t, low, high, invalidation):
        if not self.new:
            # repository order: capacity check before dedup
            if low >= high or len(self.z) >= MAX_ZONES:
                return False
        else:
            if low >= high:
                return False
        for z in self.z:
            if (z["kind"] == kind and z["event_time"] == event_t
                    and z["direction"] == direction):
                return True
        if self.new and len(self.z) >= MAX_ZONES:
            self.z = [z for z in self.z if z["state"] < ZONE_MITIGATED]
            if len(self.z) >= MAX_ZONES:
                return False
        self.seq += 1
        self.z.append({
            "id": self.seq, "kind": kind, "state": ZONE_ACTIVE,
            "direction": direction, "event_time": event_t,
            "available_time": avail_t, "low": low, "high": high,
            "invalidation": invalidation,
        })
        return True

    def update(self, bar):
        for z in self.z:
            if z["state"] >= ZONE_MITIGATED:
                continue
            if self.new:
                # audited: creation bar must not touch its own zone
                if bar.time <= z["available_time"]:
                    continue
            else:
                if bar.time < z["available_time"]:
                    continue
            if ((z["direction"] == BULL and bar.close < z["invalidation"]) or
                    (z["direction"] == BEAR and bar.close > z["invalidation"])):
                z["state"] = ZONE_INVALID
                continue
            if bar.low <= z["high"] and bar.high >= z["low"]:
                z["state"] = (ZONE_TOUCHED if z["state"] == ZONE_ACTIVE
                              else ZONE_MITIGATED)


# ---- CQSMCLiquidityBook::Add port ------------------------------------------
class LiquidityBook:
    def __init__(self, new_logic):
        self.new = new_logic
        self.a = []
        self.seq = 0

    def add(self, price, high_side, event_time, available_time, merge_tol=0.0):
        for x in self.a:
            if (x["is_high"] == high_side and x["state"] == LIQ_ACTIVE
                    and abs(x["price"] - price) <= merge_tol):
                x["touches"] += 1
                return x["id"]
        if len(self.a) >= MAX_LIQ:
            if self.new:
                self.a = [x for x in self.a if x["state"] == LIQ_ACTIVE]
            if len(self.a) >= MAX_LIQ:
                return 0
        self.seq += 1
        self.a.append({
            "id": self.seq, "price": price, "is_high": high_side,
            "state": LIQ_ACTIVE, "touches": 1,
        })
        return self.seq

    def invalidate(self, index, when):
        if 0 <= index < len(self.a) and self.a[index]["state"] == LIQ_ACTIVE:
            self.a[index]["state"] = LIQ_INVALIDATED


# ---- QSMC_Session::Build port ----------------------------------------------
def session_build(r, new_logic):
    """Returns dict with pdh/pdl/prior_day_ready/session levels."""
    o = {"pdh": 0.0, "pdl": 0.0, "prior_day_ready": False,
         "asia_high": -math.inf, "asia_low": math.inf,
         "london_high": -math.inf, "london_low": math.inf}
    if new_logic:
        # audited: sentinels instead of ZeroMemory zeros
        o["pdh"], o["pdl"] = -math.inf, math.inf
    day = r[-1].time - (r[-1].time % 86400)

    def in_hours(h, s, e):
        if s == e:
            return True
        return h >= s and h < e if s < e else h >= s or h < e

    for bar in r:
        if bar.time < day:
            continue
        hour = (bar.time % 86400) // 3600
        if in_hours(hour, 0, 8):
            o["asia_high"] = max(o["asia_high"], bar.high)
            o["asia_low"] = min(o["asia_low"], bar.low)
        if in_hours(hour, 8, 13):
            o["london_high"] = max(o["london_high"], bar.high)
            o["london_low"] = min(o["london_low"], bar.low)
    for i in range(len(r) - 2, -1, -1):
        if r[i].time < day:
            d = r[i].time - (r[i].time % 86400)
            j = i
            while j >= 0 and r[j].time - (r[j].time % 86400) == d:
                o["pdh"] = max(o["pdh"], r[j].high)
                o["pdl"] = min(o["pdl"], r[j].low)
                j -= 1
            o["prior_day_ready"] = True
            break
    return o


# ---- scenarios --------------------------------------------------------------
def scen_test_signal_lifecycle(new):
    """Replay of Scripts/QSMC/Test_SignalLifecycle.mq5 expectations."""
    c = Check()
    q = SignalRegistry(new)
    sid = q.register(BULL, 90, 100, 10, 8, 1000, 12)
    c.expect("stable signal identity",
             q.register(BULL, 90, 100, 10, 8, 1000, 12) == sid and len(q.s) == 1)
    prev = Bar(40, 10, 9, 9.5)
    q.update(Bar(100, 10.2, 9.8, 10), prev, 1, 0.2)
    c.expect("same-bar guard (creation candle)", q.s[0]["state"] == SIG_DETECTED)
    q.update(Bar(160, 10, 9.5, 9.5), prev, 1, 0.2)
    c.expect("approach at first update", q.s[0]["state"] == SIG_APPROACHING)
    q.update(Bar(220, 10.2, 9.8, 10), prev, 1, 0.2)
    c.expect("touch at 220",
             q.s[0]["state"] == SIG_TOUCHED and q.s[0]["touch_time"] == 220)
    q.update(Bar(220, 10.2, 9.8, 10), prev, 1, 0.2)
    c.expect("no duplicate transition on same bar",
             q.s[0]["state"] == SIG_TOUCHED)
    q.update(Bar(280, 10.5, 9.9, 10.1), prev, 1, 0.2)
    c.expect("waiting confirmation next bar",
             q.s[0]["state"] == SIG_WAITING)
    prev = Bar(280, 10.5, 9.9, 10.1)
    q.update(Bar(340, 11, 10, 10.8), prev, 1, 0.2)
    c.expect("confirmation on later bar",
             q.s[0]["state"] == SIG_CONFIRMED
             and q.s[0]["confirmation_time"] == 340
             and q.s[0]["touch_time"] == 220)
    q.update(Bar(400, 12.1, 11, 12), prev, 1, 0.2)
    c.expect("target completion",
             q.s[0]["state"] == SIG_COMPLETED
             and q.s[0]["termination_time"] == 400)

    inv = SignalRegistry(new)
    inv.register(BULL, 1, 10, 10, 8, 1000, 15)
    inv.update(Bar(20, 9, 7, 7.5), prev, 1, 0.2)
    c.expect("invalidation distinct from expiry",
             inv.s[0]["state"] == SIG_INVALIDATED)
    exp = SignalRegistry(new)
    exp.register(BULL, 1, 10, 10, 5, 20, 15)
    exp.update(Bar(20, 11, 9, 10), prev, 1, 0.2)
    c.expect("expiry state", exp.s[0]["state"] == SIG_EXPIRED)
    return c.rows


def scen_test_signal_edges(new):
    """Replay of Scripts/QSMC/Test_AuditSignalEdges.mq5 expectations."""
    c = Check()
    q = SignalRegistry(new)
    q.register(BULL, 90, 100, 10, 8, 1000, 12)
    prev = Bar(100, 10, 9, 9)
    q.update(Bar(160, 10, 9, 9.5), prev, 1, 0.1)
    c.expect("approach", q.s[0]["state"] == SIG_APPROACHING)
    q.update(Bar(220, 10.2, 9.8, 10), prev, 1, 0.2)
    c.expect("touch time", q.s[0]["touch_time"] == 220)
    q.update(Bar(280, 10.4, 9.9, 10.1), prev, 1, 0.2)
    c.expect("waiting", q.s[0]["state"] == SIG_WAITING)
    prev = Bar(280, 10.4, 9.9, 10.1)
    q.update(Bar(340, 11, 10, 10.8), prev, 1, 0.2)
    c.expect("confirmation time", q.s[0]["confirmation_time"] == 340)
    q.update(Bar(400, 13, 7, 10.5), prev, 1, 0.2)
    c.expect("dual-hit chooses invalidation",
             q.s[0]["state"] == SIG_INVALIDATED
             and q.s[0]["termination_time"] == 400)
    q.update(Bar(460, 14, 9, 13), prev, 1, 0.2)
    c.expect("terminal state immutable",
             q.s[0]["state"] == SIG_INVALIDATED
             and q.s[0]["termination_time"] == 400)
    return c.rows


def scen_stranded_tap(new):
    """Product-critical probe: single-bar tap-and-reject at a level.

    A bullish signal whose level is approached, tapped once by a wick that
    closes at/through the level, and then rejected upward. The signal must
    reach CONFIRMED; the repository logic strands it in APPROACHING.
    """
    c = Check()
    q = SignalRegistry(new)
    q.register(BULL, 90, 100, 10, 8, 1000, 0)
    prev = Bar(40, 10, 9, 9.5)
    q.update(Bar(160, 11, 10.5, 12), prev, 1, 0.2)      # far away
    c.expect("far first update -> WATCHING", q.s[0]["state"] == SIG_WATCHING)
    q.update(Bar(220, 10.3, 9.7, 10.1), prev, 1, 0.2)   # single tap
    c.expect("single-bar tap recorded as ZONE_TOUCHED",
             q.s[0]["state"] == SIG_TOUCHED
             and q.s[0]["touch_time"] == 220)
    q.update(Bar(280, 11, 10.4, 10.9), prev, 1, 0.2)    # bounce, no overlap
    c.expect("bounce bar advances to WAITING_CONFIRMATION",
             q.s[0]["state"] == SIG_WAITING)
    prev = Bar(280, 11, 10.4, 10.9)
    q.update(Bar(340, 11.6, 10.8, 11.5), prev, 1, 0.2)  # close beyond level
    c.reject = None
    c.expect("tap-and-reject reaches CONFIRMED",
             q.s[0]["state"] == SIG_CONFIRMED
             and q.s[0]["confirmation_time"] == 340)
    return c.rows


def scen_zone_lifecycle(new):
    """Creation-bar touch probe + FVG lifecycle (Test_Zones_TemporalOB data)."""
    c = Check()
    z = ZoneBook(new)
    # Bullish FVG from bars (t=100 h=10), (t=200), (t=300 l=11)
    # zone [10,11], invalidation 8, available 300.
    z.add(2, BULL, 100, 300, 10, 11, 8)
    z.update(Bar(300, 13, 11, 12.5))                    # creation bar
    c.expect("creation bar must not touch its own zone",
             z.z[0]["state"] == ZONE_ACTIVE)
    z.update(Bar(400, 11.5, 10.5, 11))                  # first later overlap
    c.expect("first later overlap -> TOUCHED",
             z.z[0]["state"] == ZONE_TOUCHED)
    z.update(Bar(500, 12, 10.8, 11.5))                  # second overlap
    c.expect("second overlap -> MITIGATED",
             z.z[0]["state"] == ZONE_MITIGATED)

    inv = ZoneBook(new)
    inv.add(2, BULL, 100, 100, 10, 11, 8)
    inv.update(Bar(200, 12, 7, 7.5))                    # close < invalidation
    c.expect("close beyond invalidation wins over overlap",
             inv.z[0]["state"] == ZONE_INVALID)

    dedup = ZoneBook(new)
    dedup.add(2, BULL, 100, 300, 10, 11, 8)
    ok = dedup.add(2, BULL, 100, 300, 10, 11, 8)
    c.expect("stable zone identity / duplicate suppression",
             ok and len(dedup.z) == 1)
    return c.rows


def scen_capacity(new):
    """Registry starvation probe (signals, zones, liquidity)."""
    c = Check()
    q = SignalRegistry(new)
    for i in range(MAX_SIGNALS):
        if q.register(BULL, 90 + i, 100 + i, 10 + i, 0, 100000, 0) == 0:
            c.expect("active fill to capacity", False)
            return c.rows
    c.expect("all-active full registry rejects (policy preserved)",
             q.register(BULL, 999, 999, 1, 0, 100000, 0) == 0)
    prev = Bar(0, 1, 0, 0.5)
    q.update(Bar(200000, 1, 0, 0.5), prev, 1, 0.1)      # expire everything
    all_expired = all(x["state"] == SIG_EXPIRED for x in q.s)
    c.expect("all entries reach terminal state", all_expired)
    new_id = q.register(BULL, 1234, 1235, 10, 0, 100000, 0)
    c.expect("registry recovers after terminal entries",
             new_id != 0 and len(q.s) == 1)

    z = ZoneBook(new)
    for j in range(MAX_ZONES):
        if not z.add(1, BULL, j, 0, 50, 60, 100):
            c.expect("zone active fill to capacity", False)
            return c.rows
    c.expect("all-active full zone registry rejects (policy preserved)",
             not z.add(1, BULL, 9999, 0, 50, 60, 100))
    z.update(Bar(1000, 95, 85, 90))                      # invalidate all
    c.expect("zone registry recovers after terminal entries",
             z.add(1, BULL, 9999, 0, 50, 60, 100) and len(z.z) == 1)

    lq = LiquidityBook(new)
    for k in range(MAX_LIQ):
        lq.add(100 + k * 2, True, 100 + k, 200 + k, 0)
    c.expect("all-active full liquidity book rejects (policy preserved)",
             lq.add(100000, True, 1, 2, 0) == 0)
    for m in range(MAX_LIQ):
        lq.invalidate(m, 300)
    c.expect("liquidity book recovers after terminal entries",
             lq.add(100000, True, 400, 500, 0) != 0 and len(lq.a) == 1)
    return c.rows


def scen_session(new):
    """QSMC_Session::Build probe: prior-day high/low for XAUUSD-like data."""
    c = Check()
    day1, day2 = 1736121600, 1736208000          # 2025-01-06, 2025-01-07 UTC
    r = [
        Bar(day1 + 10 * 3600, 2650, 2620, 2640),
        Bar(day1 + 15 * 3600, 2680, 2640, 2675),
        Bar(day1 + 20 * 3600, 2660, 2600, 2610),
        Bar(day2 + 2 * 3600, 2655, 2645, 2650),
        Bar(day2 + 5 * 3600, 2670, 2640, 2665),
        Bar(day2 + 9 * 3600, 2690, 2665, 2685),
    ]
    o = session_build(r, new)
    c.expect("prior day high", abs(o["pdh"] - 2680) < 1e-9)
    c.expect("prior day low (must not be zero)", abs(o["pdl"] - 2600) < 1e-9)
    c.expect("prior_day_ready", o["prior_day_ready"])
    c.expect("asia session high/low",
             abs(o["asia_high"] - 2670) < 1e-9
             and abs(o["asia_low"] - 2640) < 1e-9)
    c.expect("london session high", abs(o["london_high"] - 2690) < 1e-9)
    return c.rows


SCENARIOS = [
    ("Test_SignalLifecycle (existing MQL5 test)", scen_test_signal_lifecycle),
    ("Test_AuditSignalEdges (existing MQL5 test)", scen_test_signal_edges),
    ("Stranded single-bar tap probe (new)", scen_stranded_tap),
    ("Zone creation/lifecycle probe (new)", scen_zone_lifecycle),
    ("Registry capacity starvation probe (new)", scen_capacity),
    ("Session PDH/PDL probe (new)", scen_session),
]


def main():
    print("=" * 78)
    print("QSMC v1.70 reference-model harness — OLD (repository) vs NEW (audited)")
    print("=" * 78)
    totals = {"old_pass": 0, "old_fail": 0, "new_pass": 0, "new_fail": 0}
    for name, fn in SCENARIOS:
        old_rows = fn(False)
        new_rows = fn(True)
        print(f"\n--- {name} ---")
        for (label, ok_o), (_, ok_n) in zip(old_rows, new_rows):
            mark_o = "PASS" if ok_o else "FAIL"
            mark_n = "PASS" if ok_n else "FAIL"
            totals["old_pass" if ok_o else "old_fail"] += 1
            totals["new_pass" if ok_n else "new_fail"] += 1
            flag = "" if ok_o == ok_n else "   <-- divergence"
            print(f"  {label:<52} OLD={mark_o:<4} NEW={mark_n:<4}{flag}")
    print("\n" + "=" * 78)
    print(f"TOTALS  OLD: {totals['old_pass']} pass / {totals['old_fail']} fail   "
          f"NEW: {totals['new_pass']} pass / {totals['new_fail']} fail")
    print("=" * 78)
    return 0 if totals["new_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
