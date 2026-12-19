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
(DETECT_NONE, DETECT_BOS, DETECT_CHOCH, DETECT_MSS, DETECT_EQUAL_LEVEL,
 DETECT_SWEEP_REJECTION, DETECT_SWEEP_ACCEPTANCE, DETECT_PDH, DETECT_PDL,
 DETECT_FVG, DETECT_OB) = range(11)
(ZONE_ACTIVE, ZONE_TOUCHED, ZONE_MITIGATED, ZONE_INVALID,
 ZONE_EXPIRED) = 0, 1, 2, 3, 4
LIQ_ACTIVE, LIQ_SWEPT, LIQ_ACCEPTED, LIQ_INVALIDATED = 0, 1, 2, 3
MAX_SIGNALS, MAX_ZONES, MAX_LIQ = 128, 256, 256

DETECT_TEXT = {
    DETECT_NONE: "unknown", DETECT_BOS: "BOS", DETECT_CHOCH: "CHoCH",
    DETECT_MSS: "MSS", DETECT_EQUAL_LEVEL: "equal level",
    DETECT_SWEEP_REJECTION: "sweep rejection",
    DETECT_SWEEP_ACCEPTANCE: "sweep acceptance",
    DETECT_PDH: "PDH sweep", DETECT_PDL: "PDL sweep",
    DETECT_FVG: "FVG", DETECT_OB: "order block",
}
STATE_TEXT = {
    SIG_DETECTED: "DETECTED", SIG_WATCHING: "WATCHING",
    SIG_APPROACHING: "APPROACHING", SIG_TOUCHED: "ZONE_TOUCHED",
    SIG_WAITING: "WAITING_CONFIRMATION", SIG_CONFIRMED: "CONFIRMED",
    SIG_INVALIDATED: "INVALIDATED", SIG_EXPIRED: "EXPIRED",
    SIG_COMPLETED: "COMPLETED",
}


def required_confirmation_text(x):
    """Port of QSMC_RequiredConfirmationText: the Update rule's confirmation
    requirement, by signal direction."""
    return ("close above level and above prior bar high"
            if x["direction"] == BULL
            else "close below level and below prior bar low")


def explain_signal(x):
    """Port of QSMC_ExplainSignal: full explanation payload, composed on
    demand from stored fields (nothing derived is duplicated)."""
    return (f"#{x['id']} {DETECT_TEXT[x['kind']]} {STATE_TEXT[x['state']]} "
            # R1: never-updated signals carry distance=inf -> n/a (mirror of
            # the MQL5 ExplainSignal DBL_MAX guard).
            f"level={x['level']:.5f} "
            f"distance={'n/a' if x['distance'] == math.inf else format(x['distance'], '.5f')} "
            f"invalidation={x['invalidation']:.5f} target={x['target']:.5f} "
            f"detected={x['event_time']} required: "
            f"{required_confirmation_text(x)}")


ZONE_KIND_TEXT = {1: "order block", 2: "FVG"}
ZONE_STATE_TEXT = {
    ZONE_ACTIVE: "ACTIVE", ZONE_TOUCHED: "TOUCHED",
    ZONE_MITIGATED: "MITIGATED", ZONE_INVALID: "INVALIDATED",
    ZONE_EXPIRED: "EXPIRED",
}


def explain_zone(z):
    """Port of QSMC_ExplainZone: kind/state/direction/geometry, touch
    history and every transition stamp, composed on demand."""
    return (f"#{z['id']} {ZONE_KIND_TEXT[z['kind']]} "
            f"{ZONE_STATE_TEXT[z['state']]} "
            f"{'bullish' if z['direction'] == BULL else 'bearish'} "
            f"[{z['low']:.5f},{z['high']:.5f}] "
            f"invalidation={z['invalidation']:.5f} "
            f"event={z['event_time']} available={z['available_time']} "
            f"touches={z['touch_count']} first_touch={z['first_touch_time']} "
            f"mitigated={z['mitigated_time']} "
            f"invalidated={z['invalidated_time']} "
            f"expired={z['expired_time']}")


class Bar:
    __slots__ = ("time", "high", "low", "close", "open", "tick_volume")

    def __init__(self, time, high, low, close, open_=None, tick_volume=1):
        self.time, self.high, self.low, self.close = time, high, low, close
        # open defaults to close: only the OB detector reads it; legacy
        # scenarios never construct a body.
        self.open = close if open_ is None else open_
        # Phase 6: V170 subsystems (delta/nodes/profile/time-cycles/ctx) read
        # tick volume; default 1 matches the MQL5 tests (volume=1).
        self.tick_volume = tick_volume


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
                 expiry, target=0.0, kind=DETECT_NONE,
                 zone_low=0.0, zone_high=0.0):
        """Port of Register: dedup key (event_time, direction, level,
        available_time); capacity policy at the end; kind is the detection
        reason (Phase 1.5 explanation payload)."""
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
            "target": target, "expiry_time": expiry, "kind": kind,
            "watching_time": 0, "approaching_time": 0, "waiting_time": 0,
            # M-5: zone bounds for AOI-born signals (0,0 = level-only).
            "zone_low": zone_low, "zone_high": zone_high,
        })
        return self.seq

    @staticmethod
    def _transition(x, state, t):
        x["state"] = state
        if state == SIG_WATCHING:
            x["watching_time"] = t
        if state == SIG_APPROACHING:
            x["approaching_time"] = t
        if state == SIG_TOUCHED:
            x["touch_time"] = t
        if state == SIG_WAITING:
            x["waiting_time"] = t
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
            # M-5: zone-born signals (FVG/OB) touch when the bar trades into
            # the stored zone bounds; level-only signals keep the
            # level+-touch_distance band. Close condition unchanged.
            if x["zone_high"] > x["zone_low"]:
                t_lo, t_hi = x["zone_low"], x["zone_high"]
            else:
                t_lo = x["level"] - touch_distance
                t_hi = x["level"] + touch_distance
            band_touch = (bar.low <= t_hi and bar.high >= t_lo)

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

    def add(self, kind, direction, event_t, avail_t, low, high, invalidation,
            expiry=0):
        """Port of Add. expiry<=0 = never expires (unit use); the engine
        passes available + signal_expiry_bars*period."""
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
            "available_time": avail_t, "validation_time": avail_t,
            "low": low, "high": high, "invalidation": invalidation,
            "touch_count": 0, "first_touch_time": 0, "mitigated_time": 0,
            "invalidated_time": 0, "expired_time": 0, "expiry_time": expiry,
            "temporal_strength": 1.0,
        })
        return True

    def decay(self, asof, half_life_seconds):
        """M-4a port of CQSMCZones::Decay / QSMC_TemporalOB::ApplyDecay:
        strength = 0.5 ** (age / half_life) from event_time; half-life <= 0
        is a no-op so zero-init params keep legacy strength == 1.0."""
        if half_life_seconds <= 0:
            return
        for z in self.z:
            age = asof - z["event_time"]
            if age < 0:
                continue
            z["temporal_strength"] = 0.5 ** (age / half_life_seconds)

    def update(self, bar):
        """Port of Update: conservative order (invalidation beats expiry,
        expiry beats touch); touch history counts every overlap."""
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
                z["invalidated_time"] = bar.time
                z["validation_time"] = bar.time
                continue
            if z["expiry_time"] > 0 and bar.time >= z["expiry_time"]:
                z["state"] = ZONE_EXPIRED
                z["expired_time"] = bar.time
                z["validation_time"] = bar.time
                continue
            if bar.low <= z["high"] and bar.high >= z["low"]:
                z["touch_count"] += 1
                if z["first_touch_time"] == 0:
                    z["first_touch_time"] = bar.time
                z["state"] = (ZONE_TOUCHED if z["state"] == ZONE_ACTIVE
                              else ZONE_MITIGATED)
                if z["state"] == ZONE_MITIGATED:
                    z["mitigated_time"] = bar.time
                z["validation_time"] = bar.time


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
            "event_time": event_time, "available_time": available_time,
            "transition_time": available_time,
        })
        return self.seq

    def invalidate(self, index, when):
        if 0 <= index < len(self.a) and self.a[index]["state"] == LIQ_ACTIVE:
            self.a[index]["state"] = LIQ_INVALIDATED

    def process(self, index, bar):
        """Port of CQSMCLiquidityBook::Process. Returns 0 (none),
        1 (rejection) or 2 (acceptance); one transition per level."""
        if index < 0 or index >= len(self.a):
            return 0
        x = self.a[index]
        if x["state"] != LIQ_ACTIVE or bar.time < x["available_time"]:
            return 0
        ev = classify_sweep(bar, x["price"], x["is_high"])
        if ev == 0:
            return 0
        x["state"] = LIQ_SWEPT if ev == 1 else LIQ_ACCEPTED
        x["transition_time"] = bar.time
        return ev


# ---- QSMC_Session::Build port ----------------------------------------------
def day_start(t):
    """L-4: server-day boundary (mirror of QSMC_Math::DayStart). Inputs are
    server timestamps; valid for any whole- or fractional-hour server offset
    because the input clock IS the server clock. Never pass UTC/local values."""
    return t - (t % 86400)


def server_hour(t):
    """Hour within the server day (mirror of TimeToStruct on server time)."""
    return int((t % 86400) // 3600)


def bin_index(p, lo, hi, bins):
    """M-3: shared price-bin geometry (mirror of QSMC_Math::BinIndex)."""
    if hi <= lo or bins < 2:
        return 0
    b = int(math.floor((p - lo) / (hi - lo) * bins))
    return max(0, min(bins - 1, b))


def session_build(r, new_logic):
    """Returns dict with pdh/pdl/prior_day_ready/session levels (asia/
    london/ny + ready flags, mirroring QSMC_Session::Build)."""
    o = {"pdh": 0.0, "pdl": 0.0, "prior_day_ready": False,
         "asia_high": -math.inf, "asia_low": math.inf,
         "london_high": -math.inf, "london_low": math.inf,
         "ny_high": -math.inf, "ny_low": math.inf,
         "asia_ready": False, "london_ready": False, "ny_ready": False}
    if new_logic:
        # audited: sentinels instead of ZeroMemory zeros
        o["pdh"], o["pdl"] = -math.inf, math.inf
    day = day_start(r[-1].time)

    def in_hours(h, s, e):
        if s == e:
            return True
        return h >= s and h < e if s < e else h >= s or h < e

    for bar in r:
        if bar.time < day:
            continue
        hour = server_hour(bar.time)
        if in_hours(hour, 0, 8):
            o["asia_high"] = max(o["asia_high"], bar.high)
            o["asia_low"] = min(o["asia_low"], bar.low)
            o["asia_ready"] = True
        if in_hours(hour, 8, 13):
            o["london_high"] = max(o["london_high"], bar.high)
            o["london_low"] = min(o["london_low"], bar.low)
            o["london_ready"] = True
        if in_hours(hour, 13, 21):
            o["ny_high"] = max(o["ny_high"], bar.high)
            o["ny_low"] = min(o["ny_low"], bar.low)
            o["ny_ready"] = True
    for i in range(len(r) - 2, -1, -1):
        if r[i].time < day:
            d = day_start(r[i].time)
            j = i
            while j >= 0 and day_start(r[j].time) == d:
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


# ============================================================================
# CQSMCEngine port (Include/QSMC/QSMC_SvpEngine.mqh) + helpers
# ============================================================================
EVENT_NONE, EVENT_BOS, EVENT_CHOCH, EVENT_MSS = 0, 1, 2, 3
SWEEP_NONE, SWEEP_REJECTION, SWEEP_ACCEPTANCE = 0, 1, 2

ENGINE_PARAMS = {
    "swing_left": 3, "swing_right": 3, "period_seconds": 300,
    "signal_expiry_bars": 24, "equal_tolerance": 0.10,
    "approach_distance": 0.20, "point": 0.01,
    # M-4a: AOI temporal-decay half-life in seconds (7 days); <=0 disables.
    "temporal_half_life_seconds": 7 * 86400,
}


def classify_sweep(bar, level, high_side):
    """Port of QSMC_Liquidity::ClassifySweep."""
    if high_side:
        if bar.high <= level:
            return SWEEP_NONE
        return SWEEP_REJECTION if bar.close < level else SWEEP_ACCEPTANCE
    if bar.low >= level:
        return SWEEP_NONE
    return SWEEP_REJECTION if bar.close > level else SWEEP_ACCEPTANCE


(SWING_NONE, SWING_HH, SWING_HL, SWING_LH, SWING_LL) = range(5)


def classify_swing(now, prev):
    """Port of QSMC_Core::ClassifySwing (HH/HL/LH/LL vs the prior swing of
    the same side)."""
    if now["is_high"] != prev["is_high"]:
        return SWING_NONE
    if now["is_high"]:
        return SWING_HH if now["price"] > prev["price"] else SWING_LH
    return SWING_HL if now["price"] > prev["price"] else SWING_LL


def confirm_swing(r, i, left, right):
    """Port of QSMC_Core::ConfirmSwing."""
    n = len(r)
    if i < left or right < 0 or i + right >= n:
        return None
    hi = lo = True
    for k in range(i - left, i + right + 1):
        if k == i:
            continue
        if r[k].high >= r[i].high:
            hi = False
        if r[k].low <= r[i].low:
            lo = False
    if not hi and not lo:
        return None
    return {"event_time": r[i].time, "available_time": r[i + right].time,
            "price": r[i].high if hi else r[i].low, "is_high": hi}


def break_at(bar, level, high_side, prior, event_time):
    """Port of QSMC_Core::BreakAt (no level>0 guard, matching MQL5)."""
    s = {"bias": prior, "event": EVENT_NONE, "event_time": event_time,
         "available_time": bar.time, "level": level}
    cond = bar.close > level if high_side else bar.close < level
    if cond:
        s["bias"] = BULL if high_side else BEAR
        if prior == NEUTRAL:
            s["event"] = EVENT_CHOCH
        elif prior == s["bias"]:
            s["event"] = EVENT_BOS
        else:
            s["event"] = EVENT_MSS
    return s


def evaluate_breaks(bar, high_level, high_ev, low_level, low_ev, prior):
    """Port of QSMC_Core::EvaluateBreaks."""
    broke_high = high_level > 0 and bar.high > high_level
    broke_low = low_level > 0 and bar.low < low_level
    he = break_at(bar, high_level, True, prior, high_ev)
    le = break_at(bar, low_level, False, prior, low_ev)
    selected = {"event": EVENT_NONE, "bias": prior, "event_time": bar.time,
                "available_time": bar.time, "level": 0.0}
    if broke_high and not broke_low:
        selected = he
    elif broke_low and not broke_high:
        selected = le
    return {"broke_high": broke_high, "broke_low": broke_low,
            "selected": selected}


def pdh_pdl(r, n):
    """Port of QSMC_Liquidity::PDH_PDL. Returns (pdh, pdl) or None."""
    if n < 2:
        return None
    day = day_start(r[n - 1].time)
    pdh, pdl = -math.inf, math.inf
    for i in range(n - 2, -1, -1):
        if r[i].time < day:
            d = day_start(r[i].time)
            j = i
            while j >= 0 and day_start(r[j].time) == d:
                pdh = max(pdh, r[j].high)
                pdl = min(pdl, r[j].low)
                j -= 1
            return (pdh, pdl)
    return None


def smt_compare(primary, peer, lookback):
    """Port of QSMC_SMT::Compare (spec 8): time-align by exact bar
    timestamps; divergence = close-to-close returns with opposite signs.
    primary/peer are Bar lists, oldest first. Returns the result dict with
    available=False on every guard failure (mirrors the MQL5 false path)."""
    res = {"available": False, "bullish_divergence": False,
           "bearish_divergence": False, "event_time": 0,
           "primary_change": 0.0, "peer_change": 0.0}
    np_, nq = len(primary), len(peer)
    if lookback < 1 or np_ <= lookback or nq < 2:
        return res
    p = np_ - 1
    t = primary[p].time
    q = -1
    for j in range(nq - 1, -1, -1):
        if peer[j].time == t:
            q = j
            break
    if q < lookback or primary[p - lookback].close == 0 \
            or peer[q - lookback].close == 0:
        return res
    res["primary_change"] = primary[p].close / primary[p - lookback].close - 1
    res["peer_change"] = peer[q].close / peer[q - lookback].close - 1
    res["event_time"] = t
    res["available"] = True
    res["bullish_divergence"] = (res["primary_change"] < 0
                                 and res["peer_change"] > 0)
    res["bearish_divergence"] = (res["primary_change"] > 0
                                 and res["peer_change"] < 0)
    return res


def detect_fvg(r, i):
    """Port of QSMC_Zones::DetectFVG."""
    if i < 2 or i >= len(r):
        return None
    bull = r[i].low > r[i - 2].high
    bear = r[i].high < r[i - 2].low
    if not bull and not bear:
        return None
    return {
        "kind": 2, "direction": BULL if bull else BEAR,
        "low": r[i - 2].high if bull else r[i].high,
        "high": r[i].low if bull else r[i - 2].low,
        "event_time": r[i - 2].time, "available_time": r[i].time,
        "invalidation": r[i - 2].low if bull else r[i - 2].high,
    }


def detect_ob(r, i, lookback):
    """Port of QSMC_Zones::DetectOB."""
    if i < lookback + 1 or i >= len(r):
        return None
    hh = max(x.high for x in r[i - lookback:i])
    ll = min(x.low for x in r[i - lookback:i])
    bull = r[i].close > hh
    bear = r[i].close < ll
    if not bull and not bear:
        return None
    for k in range(i - 1, i - lookback - 1, -1):
        opposite = (r[k].close < r[k].open) if bull else (r[k].close > r[k].open)
        if opposite:
            return {
                "kind": 1, "direction": BULL if bull else BEAR,
                "low": r[k].low, "high": r[k].high,
                "event_time": r[k].time, "available_time": r[i].time,
                "invalidation": r[k].low if bull else r[k].high,
            }
    return None


class Engine:
    """Port of CQSMCEngine (NEW logic throughout)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.zones = ZoneBook(True)
        self.signals = SignalRegistry(True)
        self.liq = LiquidityBook(True)
        self.last_processed = 0
        self.bias = NEUTRAL
        self.zone_bias = NEUTRAL
        self.liq_bias = NEUTRAL
        self.last_high = 0.0
        self.last_low = 0.0
        self.prior_high = 0.0
        self.prior_low = 0.0
        self.pdh = 0.0
        self.pdl = 0.0
        self.high_event = 0
        self.low_event = 0
        self.prev_high_sw = None
        self.prev_low_sw = None
        self.high_class = SWING_NONE
        self.low_class = SWING_NONE
        self.last_structure_event = EVENT_NONE
        self.last_structure_time = 0

    def process(self, r, closed, p):
        if closed < 1:
            return False
        first = 0
        if self.last_processed > 0:
            while first < closed and r[first].time <= self.last_processed:
                first += 1
        did = False
        for i in range(first, closed):
            if r[i].time <= self.last_processed:
                continue
            # --- swing confirmation -> liquidity levels + equal-levels signal
            pivot = i - p["swing_right"]
            if pivot >= p["swing_left"]:
                sw = confirm_swing(r, pivot, p["swing_left"], p["swing_right"])
                if sw is not None:
                    if sw["is_high"]:
                        self.high_class = (
                            classify_swing(sw, self.prev_high_sw)
                            if (self.prev_high_sw is not None
                                and self.prev_high_sw["is_high"])
                            else SWING_NONE)
                        self.prev_high_sw = sw
                        self.prior_high = self.last_high
                        self.last_high = sw["price"]
                        self.high_event = sw["event_time"]
                        self.liq.add(sw["price"], True, sw["event_time"],
                                     sw["available_time"], p["equal_tolerance"])
                        if (self.prior_high > 0 and
                                abs(sw["price"] - self.prior_high)
                                <= p["equal_tolerance"]):
                            mid = (sw["price"] + self.prior_high) * 0.5
                            inv = sw["price"] + p["equal_tolerance"]
                            target = mid - max(
                                p["point"], abs(mid - inv) * 2)
                            self.signals.register(
                                BEAR, sw["event_time"], sw["available_time"],
                                mid, inv,
                                r[i].time + p["period_seconds"]
                                * p["signal_expiry_bars"], target,
                                DETECT_EQUAL_LEVEL)
                            self.liq_bias = BEAR
                    else:
                        self.low_class = (
                            classify_swing(sw, self.prev_low_sw)
                            if (self.prev_low_sw is not None
                                and not self.prev_low_sw["is_high"])
                            else SWING_NONE)
                        self.prev_low_sw = sw
                        self.prior_low = self.last_low
                        self.last_low = sw["price"]
                        self.low_event = sw["event_time"]
                        self.liq.add(sw["price"], False, sw["event_time"],
                                     sw["available_time"], p["equal_tolerance"])
                        if (self.prior_low > 0 and
                                abs(sw["price"] - self.prior_low)
                                <= p["equal_tolerance"]):
                            mid = (sw["price"] + self.prior_low) * 0.5
                            inv = sw["price"] - p["equal_tolerance"]
                            target = mid + max(
                                p["point"], abs(mid - inv) * 2)
                            self.signals.register(
                                BULL, sw["event_time"], sw["available_time"],
                                mid, inv,
                                r[i].time + p["period_seconds"]
                                * p["signal_expiry_bars"], target,
                                DETECT_EQUAL_LEVEL)
                            self.liq_bias = BULL
            # --- structure breaks against the same prior bias
            cross_h = (self.last_high > 0 and i > 0
                       and r[i - 1].close <= self.last_high
                       and r[i].close > self.last_high)
            cross_l = (self.last_low > 0 and i > 0
                       and r[i - 1].close >= self.last_low
                       and r[i].close < self.last_low)
            ev = evaluate_breaks(
                r[i], self.last_high if cross_h else 0.0, self.high_event,
                self.last_low if cross_l else 0.0, self.low_event, self.bias)
            sel = ev["selected"]
            if sel["event"] != EVENT_NONE:
                self.bias = sel["bias"]
                self.last_structure_event = sel["event"]
                self.last_structure_time = sel["event_time"]
                inv = self.last_low if self.bias == BULL else self.last_high
                target = sel["level"] + (
                    1 if self.bias == BULL else -1) * max(
                        p["point"], abs(sel["level"] - inv) * 2)
                self.signals.register(
                    self.bias, sel["event_time"], sel["available_time"],
                    sel["level"], inv,
                    r[i].time + p["period_seconds"] * p["signal_expiry_bars"],
                    target,
                    DETECT_BOS if sel["event"] == EVENT_BOS else
                    (DETECT_CHOCH if sel["event"] == EVENT_CHOCH
                     else DETECT_MSS))
                if cross_h:
                    self.last_high = 0.0
                if cross_l:
                    self.last_low = 0.0
            # --- liquidity sweep transitions (one per level)
            for li in range(len(self.liq.a)):
                sr = self.liq.process(li, r[i])
                if sr:
                    ll = self.liq.a[li]
                    if ll["is_high"]:
                        d = BEAR if sr == SWEEP_REJECTION else BULL
                    else:
                        d = BULL if sr == SWEEP_REJECTION else BEAR
                    inv = ll["price"] + (
                        -p["equal_tolerance"] if d == BULL
                        else p["equal_tolerance"])
                    target = ll["price"] + (1 if d == BULL else -1) * max(
                        p["point"], abs(ll["price"] - inv) * 2)
                    self.signals.register(
                        d, r[i].time, r[i].time, ll["price"], inv,
                        r[i].time + p["period_seconds"]
                        * p["signal_expiry_bars"], target,
                        (DETECT_SWEEP_REJECTION if sr == SWEEP_REJECTION
                         else DETECT_SWEEP_ACCEPTANCE))
                    self.liq_bias = d
            # --- PDH/PDL rejection signals
            res = pdh_pdl(r, i + 1)
            # M-7: write only on success - a failed scan leaves the previous
            # PDH/PDL untouched (no +-inf sentinel side-effect; mirrors the
            # shared QSMC_Session::PriorDay contract).
            if res is not None:
                self.pdh, self.pdl = res
                if r[i].high > self.pdh and r[i].close < self.pdh:
                    inv = self.pdh + p["equal_tolerance"]
                    target = self.pdh - max(
                        p["point"], abs(self.pdh - inv) * 2)
                    self.signals.register(
                        BEAR, r[i].time, r[i].time, self.pdh, inv,
                        r[i].time + p["period_seconds"]
                        * p["signal_expiry_bars"], target, DETECT_PDH)
                    self.liq_bias = BEAR
                if r[i].low < self.pdl and r[i].close > self.pdl:
                    inv = self.pdl - p["equal_tolerance"]
                    target = self.pdl + max(
                        p["point"], abs(self.pdl - inv) * 2)
                    self.signals.register(
                        BULL, r[i].time, r[i].time, self.pdl, inv,
                        r[i].time + p["period_seconds"]
                        * p["signal_expiry_bars"], target, DETECT_PDL)
                    self.liq_bias = BULL
            # --- zones: FVG then OB, then lifecycle updates
            z = detect_fvg(r, i)
            if z is not None and self.zones.add(
                    z["kind"], z["direction"], z["event_time"],
                    z["available_time"], z["low"], z["high"],
                    z["invalidation"],
                    r[i].time + p["period_seconds"]
                    * p["signal_expiry_bars"]):
                mid = (z["low"] + z["high"]) * 0.5
                target = mid + (1 if z["direction"] == BULL else -1) * max(
                    p["point"], abs(mid - z["invalidation"]) * 2)
                self.signals.register(
                    z["direction"], z["event_time"], z["available_time"],
                    mid, z["invalidation"],
                    r[i].time + p["period_seconds"] * p["signal_expiry_bars"],
                    target, DETECT_FVG, z["low"], z["high"])
                self.zone_bias = z["direction"]
            z = detect_ob(r, i, max(3, p["swing_left"]))
            if z is not None and self.zones.add(
                    z["kind"], z["direction"], z["event_time"],
                    z["available_time"], z["low"], z["high"],
                    z["invalidation"],
                    r[i].time + p["period_seconds"]
                    * p["signal_expiry_bars"]):
                mid = (z["low"] + z["high"]) * 0.5
                target = mid + (1 if z["direction"] == BULL else -1) * max(
                    p["point"], abs(mid - z["invalidation"]) * 2)
                self.signals.register(
                    z["direction"], z["event_time"], z["available_time"],
                    mid, z["invalidation"],
                    r[i].time + p["period_seconds"] * p["signal_expiry_bars"],
                    target, DETECT_OB, z["low"], z["high"])
                self.zone_bias = z["direction"]
            self.zones.update(r[i])
            # M-4a: temporal decay for this bar (default 7-day half-life).
            if p.get("temporal_half_life_seconds", 0) > 0:
                self.zones.decay(r[i].time,
                                 p["temporal_half_life_seconds"])
            if i > 0:
                self.signals.update(r[i], r[i - 1],
                                    p["approach_distance"],
                                    p["equal_tolerance"])
            self.last_processed = r[i].time
            did = True
        return did

    def decide(self, higher_tf=NEUTRAL):
        """Port of CQSMCEngine::Decide (QSMC_Decision::Assemble +-3, with the
        higher-timeframe bias feeding the fourth slot)."""
        score = (int(self.bias) * 2 + int(self.liq_bias)
                 + int(self.zone_bias) + int(higher_tf))
        verdict = 1 if score >= 3 else (-1 if score <= -3 else 0)
        if verdict > 0:
            extra = ("+liquidity" if self.liq_bias == BULL else "") \
                + ("+zones" if self.zone_bias == BULL else "") \
                + ("+htf" if higher_tf == BULL else "")
            return {"output": 2, "bias": BULL, "score": score,
                    "reason": f"bullish confluence (structure{extra}) "
                              f"score {score}"}
        if verdict < 0:
            extra = ("+liquidity" if self.liq_bias == BEAR else "") \
                + ("+zones" if self.zone_bias == BEAR else "") \
                + ("+htf" if higher_tf == BEAR else "")
            return {"output": 3, "bias": BEAR, "score": score,
                    "reason": f"bearish confluence (structure{extra}) "
                              f"score {score}"}
        if (higher_tf != NEUTRAL and self.bias != NEUTRAL
                and higher_tf != self.bias):
            local = "bullish" if self.bias == BULL else "bearish"
            htf = "bullish" if higher_tf == BULL else "bearish"
            return {"output": 1, "bias": NEUTRAL, "score": score,
                    "reason": "waiting for higher-timeframe agreement: "
                              f"local {local} vs higher-timeframe {htf}"}
        if self.last_high > 0:
            return {"output": 1, "bias": NEUTRAL, "score": score,
                    "reason": "waiting for close above swing high "
                              f"{self.last_high:.2f}"}
        if self.last_low > 0:
            return {"output": 1, "bias": NEUTRAL, "score": score,
                    "reason": "waiting for close below swing low "
                              f"{self.last_low:.2f}"}
        pending = sum(1 for s in self.signals.s
                      if s["state"] < SIG_INVALIDATED)
        if pending > 0:
            return {"output": 1, "bias": NEUTRAL, "score": score,
                    "reason": f"waiting for confirmation on {pending} "
                              f"active signal(s), confluence score {score}"}
        return {"output": 0, "bias": NEUTRAL, "score": score,
                "reason": "no pending structure, no active signals, "
                          f"confluence score {score}"}

    def readiness(self):
        """Port of CQSMCEngine::Readiness (lifecycle census, no scoring)."""
        counts = {"detected": 0, "watching": 0, "approaching": 0,
                  "zone_touched": 0, "awaiting_confirmation": 0,
                  "confirmed_active": 0, "active_total": 0}
        for s in self.signals.s:
            st = s["state"]
            if st == SIG_DETECTED:
                counts["detected"] += 1
            elif st == SIG_WATCHING:
                counts["watching"] += 1
            elif st == SIG_APPROACHING:
                counts["approaching"] += 1
            elif st == SIG_TOUCHED:
                counts["zone_touched"] += 1
            elif st == SIG_WAITING:
                counts["awaiting_confirmation"] += 1
            elif st == SIG_CONFIRMED:
                counts["confirmed_active"] += 1
            if st < SIG_INVALIDATED:
                counts["active_total"] += 1
        return counts


# ---------------------------------------------------------------------------
# Multi-timeframe structure (port of QSMC_SvpMTF.mqh).
# ---------------------------------------------------------------------------

def structure_bias(r, n, left=3, right=3):
    """Port of QSMC_MTF::StructureBias: causal structure-only pass over the
    closed bars r[0..n-1]. Returns None when n is too few to confirm a swing
    (frame not ready), NEUTRAL for a ready frame with no structural opinion.
    The loop only ever reads bars <= i < n, so appending future bars cannot
    change a past result."""
    if n < left + right + 1:
        return None
    last_high, last_low = 0.0, 0.0
    high_event, low_event = 0, 0
    bias = NEUTRAL
    for i in range(n):
        pivot = i - right
        if pivot >= left:
            sw = confirm_swing(r, pivot, left, right)
            if sw is not None:
                if sw["is_high"]:
                    last_high = sw["price"]
                    high_event = sw["event_time"]
                else:
                    last_low = sw["price"]
                    low_event = sw["event_time"]
        cross_h = (last_high > 0 and i > 0 and r[i - 1].close <= last_high
                   and r[i].close > last_high)
        cross_l = (last_low > 0 and i > 0 and r[i - 1].close >= last_low
                   and r[i].close < last_low)
        if cross_h or cross_l:
            ev = evaluate_breaks(
                r[i], last_high if cross_h else 0.0, high_event,
                last_low if cross_l else 0.0, low_event, bias)
            if ev["selected"]["event"] != EVENT_NONE:
                bias = ev["selected"]["bias"]
                if cross_h:
                    last_high = 0.0
                if cross_l:
                    last_low = 0.0
    return bias


def mtf_set_level(r, n, left=3, right=3):
    if n < 1:
        return {"bias": NEUTRAL, "ready": False, "asof": 0, "bars": 0}
    b = structure_bias(r, n, left, right)
    return {"bias": NEUTRAL if b is None else b, "ready": b is not None,
            "asof": r[n - 1].time, "bars": n}


def mtf_evaluate(d1, nd1, h4, nh4, h1, nh1, left=3, right=3,
                 m15=None, nm15=0, m5=None, nm5=0):
    """Port of QSMC_MTF::Evaluate/Evaluate5: unanimous non-neutral agreement
    among ready frames; a ready NEUTRAL frame abstains; contradiction ->
    conflict with NEUTRAL aggregate (a ready frame can veto, never be
    outvoted). F6: optional M15/M5 frames join the same vote - omitted
    frames are recorded as not-ready, so 6-positional callers get the
    legacy 3-frame result with extra (not-ready) keys."""
    lv = [mtf_set_level(d1, nd1, left, right),
          mtf_set_level(h4, nh4, left, right),
          mtf_set_level(h1, nh1, left, right)]
    if m15 is not None and nm15 > 0:
        lv.append(mtf_set_level(m15, nm15, left, right))
    else:
        lv.append({"bias": NEUTRAL, "ready": False, "asof": 0, "bars": 0})
    if m5 is not None and nm5 > 0:
        lv.append(mtf_set_level(m5, nm5, left, right))
    else:
        lv.append({"bias": NEUTRAL, "ready": False, "asof": 0, "bars": 0})
    bias, conflict, asof = NEUTRAL, False, 0
    votes, v = 0, NEUTRAL
    for l in lv:
        if not l["ready"]:
            continue
        if l["asof"] > asof:
            asof = l["asof"]
        if l["bias"] == NEUTRAL:
            continue
        votes += 1
        if v == NEUTRAL:
            v = l["bias"]
        elif v != l["bias"]:
            conflict = True
    if not conflict and votes > 0:
        bias = v
    return {"d1": lv[0], "h4": lv[1], "h1": lv[2], "m15": lv[3], "m5": lv[4],
            "bias": bias, "conflict": conflict, "asof": asof,
            "ready": (lv[0]["ready"] or lv[1]["ready"] or lv[2]["ready"]
                      or lv[3]["ready"] or lv[4]["ready"])}


def synth(n=400):
    """Deterministic XAUUSD-like series shared with the MQL5 engine tests.

    Padding is body-direction dependent so reversal bars never duplicate the
    pivot extreme: up bars pad 0.20 above the close / 0.15 below the open,
    down bars pad 0.15 above the open / 0.20 below the close. Without this,
    ConfirmSwing's strict >= comparison rejects every reversal pivot.

    Phase 0 [0,8):   quiet drift (+0.1/bar) - no FVG/OB/swing can form,
                     so a 5-bar window yields NO CLEAR SETUP.
    Phase 1 [8,88):  sawtooth 8-bar legs (+-1.25) - equal highs/lows,
                     confirmed swings, unconsumed structure levels.
    Phase 2 [88,158): rally +2.0/bar with a two-bar pullback at 118/119.
    Phase 3 [158,n): continuation +2.0/bar across the server-day boundary.
    """
    bars = []
    price = 2000.0
    t0 = 1740960000  # 2025.03.03 00:00:00 UTC, midnight aligned
    for i in range(n):
        if i < 8:
            step = 0.1
        elif i < 88:
            direction = 1.0 if ((i - 8) // 8) % 2 == 0 else -1.0
            step = 1.25 * direction
        elif i < 158 and i == 118:
            step = -4.0
        elif i < 158 and i == 119:
            step = 6.0
        else:
            step = 2.0
        o = price
        c = price + step
        if c >= o:
            h = c + 0.20
            l = o - 0.15
        else:
            h = o + 0.15
            l = c - 0.20
        bars.append(Bar(t0 + i * 300, h, l, c, o))
        price = c
    return bars


def stair(n=120, bull=True, t0=1743552000):
    """Trending staircase for MTF structure tests: 8-bar impulse followed by
    a 3-bar pullback, impulse +-1.0, pullback +-0.6, 1-hour bars. ConfirmSwing
    validates the impulse top/bottom (strict padding, body-direction like
    synth), and closes cross the confirmed level a few impulse bars later, so
    the causal structure pass must resolve to BULL (bull=True) / BEAR."""
    bars = []
    price = 2000.0
    for i in range(n):
        pullback = (i % 11) >= 8
        if bull:
            step = -0.6 if pullback else 1.0
        else:
            step = 0.6 if pullback else -1.0
        o = price
        c = price + step
        if c >= o:
            h = c + 0.20
            l = o - 0.15
        else:
            h = o + 0.15
            l = c - 0.20
        bars.append(Bar(t0 + i * 3600, h, l, c, o))
        price = c
    return bars


def synth_grind(n=200):
    """Conflict fixture: synth's sawtooth [0,88) (bear FVGs -> zone bias
    BEAR) followed by a slow +0.20/bar grind toward the equal-top level.
    The approach parks at top-0.25 (its high stays below the level, so no
    reject sweep can fire) and then jumps in one bar to top+0.0005 inside
    the acceptance window -> the crossing bar is an acceptance (liquidity
    BULL) and a simultaneous structure BOS (structure BULL) while zone bias
    stays BEAR: confluence score 2, inconclusive, so a contrary
    higher-timeframe decision input is observable."""
    bars = synth(88)
    price = bars[-1].close
    t0 = bars[0].time
    top = max(b.high for b in bars[:88])
    for i in range(88, n):
        o = price
        c = price + 0.20
        if price < top - 0.25 <= c:
            c = top - 0.25          # park: high = top-0.05, safely below
        elif top - 0.25 <= price < top + 0.0005:
            c = top + 0.0005        # single jump into the acceptance window
        h = c + 0.20
        l = o - 0.15
        bars.append(Bar(t0 + i * 300, h, l, c, o))
        price = c
    return bars


# ---------------------------------------------------------------------------
# Dashboard (port of QSMC_SvpDashboard.mqh): 12 information groups built
# from facts that already exist - no new analysis, no thresholds.
# ---------------------------------------------------------------------------
DASH_MAX_LINES = 8
DECISION_TEXT = {0: "NO CLEAR SETUP", 1: "WATCH", 2: "BUY BIAS",
                 3: "SELL BIAS"}
BIAS_TEXT = {BULL: "BULL", NEUTRAL: "NEUTRAL", BEAR: "BEAR"}
EVENT_TEXT = {EVENT_NONE: "none", EVENT_BOS: "BOS", EVENT_CHOCH: "CHoCH",
              EVENT_MSS: "MSS"}
SWING_TEXT = {SWING_NONE: "-", SWING_HH: "HH", SWING_HL: "HL",
              SWING_LH: "LH", SWING_LL: "LL"}
REGIME_TEXT = {0: "UNKNOWN", 1: "COMPRESSION", 2: "BALANCED",
               3: "EXPANSION"}


def true_range(hi, lo, prev_close):
    return max(hi - lo, abs(hi - prev_close), abs(lo - prev_close))


def atr_sma(r, start, period):
    """Port of QSMC_Math::ATR_SMA (start-index semantics)."""
    n = len(r)
    if period < 1 or start < 1 or start + period > n:
        return None
    total = 0.0
    for i in range(start, start + period):
        total += true_range(r[i].high, r[i].low, r[i - 1].close)
    return total / period


def regime_detect(r, n, recent=8, baseline=32, compression_ratio=0.65,
                  expansion_ratio=1.35):
    """Port of QSMC_RegimeDetector::Detect."""
    if recent < 1 or baseline <= recent or n <= baseline:
        return 0, 0.0
    a = sum(r[i].high - r[i].low for i in range(n - recent, n)) / recent
    b = sum(r[i].high - r[i].low for i in range(n - baseline, n)) / baseline
    if b <= 0:
        return 0, 0.0
    ratio = a / b
    if ratio <= compression_ratio:
        return 1, ratio
    if ratio >= expansion_ratio:
        return 3, ratio
    return 2, ratio


def fmt_dist(d):
    """Format a signal distance; inf/DBL_MAX (not yet approached) -> n/a."""
    return "n/a" if not math.isfinite(d) or d > 1.0e300 else f"{d:.5f}"


def aoi_nearest(zones, price, scale):
    """Port of QSMC_AOI::Nearest (score = exp(-distance/scale) * temporal
    strength; scale = ATR)."""
    best_found, best_i, best_d, best_s = False, -1, math.inf, 0.0
    if scale <= 0:
        return best_found, best_i, best_d, best_s
    for i, z in enumerate(zones):
        if z["state"] >= ZONE_MITIGATED:
            continue
        if price < z["low"]:
            dist = z["low"] - price
        elif price > z["high"]:
            dist = price - z["high"]
        else:
            dist = 0.0
        if dist < best_d:
            best_found, best_i, best_d = True, i, dist
            best_s = math.exp(-dist / scale) * z["temporal_strength"]
    return best_found, best_i, best_d, best_s


def build_dashboard(e, mtf, v170, tail, atr_period):
    """Port of QSMC_Dashboard::Build."""
    n = len(tail)
    if n < 2:
        return None
    d = {"asof": tail[-1].time, "price": tail[-1].close, "atr": 0.0}
    if n > atr_period + 1:
        a = atr_sma(tail, n - atr_period, atr_period)
        d["atr"] = a if a else 0.0
    dec = e.decide(mtf["bias"])
    d["decision_output"] = dec["output"]
    d["decision_score"] = dec["score"]
    d["decision_reason"] = dec["reason"]
    d["higher_tf"] = mtf["bias"]
    d["structure_bias"] = e.bias
    d["zone_bias"] = e.zone_bias
    d["liquidity_bias"] = e.liq_bias
    d["contrib_structure"] = 2 * int(e.bias)
    d["contrib_liquidity"] = int(e.liq_bias)
    d["contrib_zone"] = int(e.zone_bias)
    d["contrib_htf"] = int(mtf["bias"])
    d["mtf"] = mtf
    d["readiness"] = e.readiness()
    d["waiting_count"] = 0
    d["waiting_lines"] = []
    d["waiting_more"] = 0
    d["invalidation_count"] = 0
    d["invalidation_lines"] = []
    d["invalidation_more"] = 0
    d["active_signals"] = 0
    d["signal_lines"] = []
    d["signal_more"] = 0
    for i in range(e.signals.s.__len__() - 1, -1, -1):   # newest first
        x = e.signals.s[i]
        if x["state"] >= SIG_INVALIDATED:
            continue
        d["active_signals"] += 1
        if len(d["signal_lines"]) < DASH_MAX_LINES:
            # mask the not-yet-approached (inf) distance, mirroring the
            # MQL5 dashboard's DBL_MAX StringReplace
            d["signal_lines"].append(
                explain_signal(x).replace("distance=inf", "distance=n/a"))
        else:
            d["signal_more"] += 1
        if x["state"] == SIG_WAITING:
            d["waiting_count"] += 1
            if len(d["waiting_lines"]) < DASH_MAX_LINES:
                d["waiting_lines"].append(
                    f"#{x['id']} {DETECT_TEXT[x['kind']]} "
                    f"{required_confirmation_text(x)}")
            else:
                d["waiting_more"] += 1
        if x["invalidation"] != 0:
            d["invalidation_count"] += 1
            if len(d["invalidation_lines"]) < DASH_MAX_LINES:
                d["invalidation_lines"].append(
                    f"#{x['id']} {'BULL' if x['direction'] == BULL else 'BEAR'}"
                    f" inv={x['invalidation']:.5f} "
                    f"dist={fmt_dist(x['distance'])}")
            else:
                d["invalidation_more"] += 1
    d["last_event"] = e.last_structure_event
    d["last_event_time"] = e.last_structure_time
    d["confirmed_high"] = (e.prev_high_sw["price"]
                           if e.prev_high_sw is not None else 0.0)
    d["confirmed_low"] = (e.prev_low_sw["price"]
                          if e.prev_low_sw is not None else 0.0)
    d["high_class"] = e.high_class
    d["low_class"] = e.low_class
    d["active_high"] = e.last_high
    d["active_low"] = e.last_low
    d["active_levels"] = 0
    d["level_lines"] = []
    d["level_more"] = 0
    # normalize the no-prior-day sentinels (+-inf) to 0 so rendering shows
    # n/a instead of inf (MQL5 keeps 0 there; both render identically)
    d["pdh"] = e.pdh if math.isfinite(e.pdh) else 0.0
    d["pdl"] = e.pdl if math.isfinite(e.pdl) else 0.0
    sess = v170["sessions"]
    d["asia_high"] = sess["asia_high"]
    d["asia_low"] = sess["asia_low"]
    d["london_high"] = sess["london_high"]
    d["london_low"] = sess["london_low"]
    d["ny_high"] = sess["ny_high"]
    d["ny_low"] = sess["ny_low"]
    d["asia_ready"] = sess["asia_ready"]
    d["london_ready"] = sess["london_ready"]
    d["ny_ready"] = sess["ny_ready"]
    for lv in e.liq.a:
        if lv["state"] != LIQ_ACTIVE:
            continue
        d["active_levels"] += 1
        if len(d["level_lines"]) < DASH_MAX_LINES:
            d["level_lines"].append(
                f"{lv['price']:.5f} {'HIGH' if lv['is_high'] else 'LOW'} "
                f"touches={lv['touches']}")
        else:
            d["level_more"] += 1
    found, idx, dist, score = aoi_nearest(e.zones.z, d["price"],
                                          d["atr"] if d["atr"] > 0 else 1.0)
    d["aoi_found"] = found
    d["aoi_index"] = idx
    d["aoi_distance"] = dist
    d["aoi_score"] = score
    d["active_zones"] = sum(1 for z in e.zones.z
                            if z["state"] < ZONE_MITIGATED)
    d["regime"] = v170["regime"]
    d["regime_ratio"] = v170["regime_ratio"]
    vp = v170["volume_profile"]
    d["poc"] = vp["poc"]
    d["vah"] = vp["value_area_high"]
    d["val"] = vp["value_area_low"]
    d["vp_valid"] = vp["valid"]
    return d


def render_dashboard(d):
    """Port of QSMC_Dashboard::Render (labels identical; numeric/time
    formatting is per-language)."""
    s = (f"QSMC DASHBOARD asof={d['asof']} price={d['price']:.5f}\n")
    s += (f"1. DECISION: {DECISION_TEXT[d['decision_output']]} "
          f"score={d['decision_score']} "
          f"htf={BIAS_TEXT[d['higher_tf']]} | {d['decision_reason']}\n")
    s += (f"2. MARKET BIAS: structure={BIAS_TEXT[d['structure_bias']]} "
          f"liquidity={BIAS_TEXT[d['liquidity_bias']]} "
          f"zones={BIAS_TEXT[d['zone_bias']]} "
          f"higher_tf={BIAS_TEXT[d['higher_tf']]}\n")
    s += (f"3. SETUP QUALITY: score={d['decision_score']} = "
          f"structure{d['contrib_structure']} + "
          f"liquidity{d['contrib_liquidity']} + zones{d['contrib_zone']} + "
          f"htf{d['contrib_htf']}\n")
    m = d["mtf"]
    s += (f"4. MTF CONTEXT: D1={BIAS_TEXT[m['d1']['bias']]}"
          f"{'' if m['d1']['ready'] else '(n/a)'} "
          f"H4={BIAS_TEXT[m['h4']['bias']]}"
          f"{'' if m['h4']['ready'] else '(n/a)'} "
          f"H1={BIAS_TEXT[m['h1']['bias']]}"
          f"{'' if m['h1']['ready'] else '(n/a)'} "
          f"M15={BIAS_TEXT[m['m15']['bias']]}"
          f"{'' if m['m15']['ready'] else '(n/a)'} "
          f"M5={BIAS_TEXT[m['m5']['bias']]}"
          f"{'' if m['m5']['ready'] else '(n/a)'} -> "
          f"{BIAS_TEXT[m['bias']]} conflict="
          f"{'yes' if m['conflict'] else 'no'}\n")
    r = d["readiness"]
    s += (f"5. ENTRY READINESS: detected={r['detected']} "
          f"watching={r['watching']} approaching={r['approaching']} "
          f"touched={r['zone_touched']} waiting={r['awaiting_confirmation']} "
          f"confirmed={r['confirmed_active']} active={r['active_total']}\n")
    s += f"6. CONFIRMATION: waiting={d['waiting_count']}\n"
    for line in d["waiting_lines"][:DASH_MAX_LINES]:
        s += f"   {line}\n"
    if d["waiting_more"]:
        s += f"   +{d['waiting_more']} more\n"
    s += f"7. INVALIDATION RISK: active={d['invalidation_count']}\n"
    for line in d["invalidation_lines"][:DASH_MAX_LINES]:
        s += f"   {line}\n"
    if d["invalidation_more"]:
        s += f"   +{d['invalidation_more']} more\n"
    s += (f"8. STRUCTURE: last={EVENT_TEXT[d['last_event']]}"
          + (f" @{d['last_event_time']}" if d["last_event_time"] else "")
          + f" swingHigh="
          + (f"{d['confirmed_high']:.5f}" if d["confirmed_high"] > 0
             else "n/a")
          + f"({SWING_TEXT[d['high_class']]}) swingLow="
          + (f"{d['confirmed_low']:.5f}" if d["confirmed_low"] > 0
             else "n/a")
          + f"({SWING_TEXT[d['low_class']]}) active=["
          + (f"{d['active_high']:.5f}" if d["active_high"] > 0 else "-")
          + ","
          + (f"{d['active_low']:.5f}" if d["active_low"] > 0 else "-")
          + "]\n")
    s += (f"9. LIQUIDITY & SESSION: active={d['active_levels']}")
    for line in d["level_lines"][:DASH_MAX_LINES]:
        s += f" | {line}"
    if d["level_more"]:
        s += f" | +{d['level_more']} more"
    s += (f" | PDH=" + (f"{d['pdh']:.5f}" if d["pdh"] > 0 else "n/a")
          + " PDL=" + (f"{d['pdl']:.5f}" if d["pdl"] > 0 else "n/a"))
    s += (" | ASIA=" + (f"{d['asia_low']:.5f}-{d['asia_high']:.5f}"
                        if d["asia_ready"] else "n/a"))
    s += (" LONDON=" + (f"{d['london_low']:.5f}-{d['london_high']:.5f}"
                        if d["london_ready"] else "n/a"))
    s += (" NY=" + (f"{d['ny_low']:.5f}-{d['ny_high']:.5f}"
                    if d["ny_ready"] else "n/a") + "\n")
    s += f"10. STRONGEST AOIs: active_zones={d['active_zones']}"
    if d["aoi_found"]:
        s += (f" nearest=#{d['aoi_index']} "
              f"distance={d['aoi_distance']:.5f} "
              f"score={d['aoi_score']:.4f}")
    else:
        s += " nearest=none"
    s += "\n"
    s += f"11. SIGNAL TRIGGERS: active={d['active_signals']}\n"
    for line in d["signal_lines"][:DASH_MAX_LINES]:
        s += f"   {line}\n"
    if d["signal_more"]:
        s += f"   +{d['signal_more']} more\n"
    s += (f"12. REGIME & VOLUME: regime={REGIME_TEXT[d['regime']]} "
          f"ratio={d['regime_ratio']:.2f} | POC={d['poc']:.5f} "
          f"VAH={d['vah']:.5f} VAL={d['val']:.5f}"
          f"{'' if d['vp_valid'] else ' (vp n/a)'}\n")
    return s


def engine_snapshot(e):
    """Serializes every observable engine state field (MQL5 Snap mirror)."""
    s = f"S{int(e.bias)}Z{int(e.zone_bias)}L{int(e.liq_bias)}"
    s += f"|N{len(e.signals.s)}"
    for x in e.signals.s:
        s += (f"|{x['id']}:{int(x['state'])}:{x['level']:.8f}:"
              f"{x['event_time']}:{x['available_time']}:{x['touch_time']}:"
              f"{x['confirmation_time']}:{x['termination_time']}:"
              f"{x['kind']}:{x['watching_time']}:{x['approaching_time']}:"
              f"{x['waiting_time']}")
    s += f"|Z{len(e.zones.z)}"
    for z in e.zones.z:
        s += (f"|{z['id']}:{z['kind']}:{int(z['state'])}:"
              f"{int(z['direction'])}:{z['low']:.8f}:{z['high']:.8f}:"
              f"{z['event_time']}:{z['available_time']}:"
              f"{z['validation_time']}:{z['touch_count']}:"
              f"{z['first_touch_time']}:{z['mitigated_time']}:"
              f"{z['invalidated_time']}:{z['expired_time']}:"
              f"{z['expiry_time']}")
    s += f"|L{len(e.liq.a)}"
    for x in e.liq.a:
        s += (f"|{x['id']}:{x['price']:.8f}:{int(x['state'])}:"
              f"{x['event_time']}:{x['available_time']}:"
              f"{x['transition_time']}")
    d = e.decide()
    s += f"|D{d['output']}:{d['reason']}"
    return s


def scen_engine_replay():
    c = Check()
    r = synth(400)
    p = ENGINE_PARAMS
    a = Engine()
    a.process(r, 400, p)
    sa = engine_snapshot(a)
    b = Engine()
    for end in range(10, 401, 10):
        b.process(r, end, p)
    c.expect("batch == chunked incremental (identical state)",
             sa == engine_snapshot(b))
    c1 = Engine()
    c1.process(r, 400, p)
    c2 = Engine()
    c2.reset()
    c2.process(r, 400, p)
    c.expect("reprocess (fresh and reset) identical",
             sa == engine_snapshot(c1) == engine_snapshot(c2))
    c.expect("decision deterministic across runs",
             a.decide() == b.decide())
    return c.rows


def scen_engine_no_lookahead():
    c = Check()
    r = synth(400)
    p = ENGINE_PARAMS
    e = Engine()
    ok, detail = True, ""
    for i in range(1, 401):
        e.process(r, i, p)
        t = r[i - 1].time
        for s in e.signals.s:
            if s["event_time"] > t or s["available_time"] > t:
                ok, detail = False, "signal future-dated"
            if max(s["touch_time"], s["confirmation_time"],
                   s["termination_time"], s["last_update_time"]) > t:
                ok, detail = False, "signal transition future-dated"
            if s["available_time"] == t and s["state"] != SIG_DETECTED:
                ok, detail = False, "creation-bar transition"
        for z in e.zones.z:
            if max(z["available_time"], z["validation_time"]) > t:
                ok, detail = False, "zone future-dated"
        for x in e.liq.a:
            if max(x["available_time"], x["transition_time"]) > t:
                ok, detail = False, "liquidity future-dated"
        if not ok:
            break
    c.expect("no future-dated state at any bar"
             + (f" ({detail})" if detail else ""), ok)
    return c.rows


def scen_engine_decision():
    c = Check()
    r = synth(400)
    p = ENGINE_PARAMS
    # Case 1: pre-structure window -> NO CLEAR SETUP with a real reason.
    e1 = Engine()
    e1.process(r, 5, p)
    d1 = e1.decide()
    c.expect("pre-structure window -> NO_CLEAR_SETUP with reason",
             d1["output"] == 0 and d1["reason"] != "")
    # Case 2: pure ranging window (before the rally) -> WATCH naming the
    # exact pending structure level.
    e2 = Engine()
    e2.process(r, 88, p)
    d2 = e2.decide()
    c.expect("ranging series -> WATCH with exact pending event",
             d2["output"] == 1 and d2["reason"].startswith("waiting for"))
    # Case 3: full rally -> BUY BIAS with all three biases wired.
    e3 = Engine()
    e3.process(r, 400, p)
    d3 = e3.decide()
    c.expect("rally series -> BUY_BIAS",
             d3["output"] == 2 and d3["bias"] == BULL)
    c.expect("structure+zone+liquidity biases all wired bull",
             e3.bias == BULL and e3.zone_bias == BULL
             and e3.liq_bias == BULL)
    c.expect("nonzero pipeline activity (signals/zones/levels)",
             len(e3.signals.s) > 0 and len(e3.zones.z) > 0
             and len(e3.liq.a) > 0)
    return c.rows


def scen_mtf_structure():
    c = Check()
    bull = stair(120, True)
    c.expect("bull staircase resolves BULL",
             structure_bias(bull, 120) == BULL)
    bear = stair(120, False)
    c.expect("bear staircase resolves BEAR",
             structure_bias(bear, 120) == BEAR)
    flat = synth(88)
    c.expect("ranging sawtooth has no structural opinion (NEUTRAL)",
             structure_bias(flat, 88) == NEUTRAL)
    c.expect("too few bars -> not ready (None)",
             structure_bias(synth(5), 5) is None)
    # causality: a wild future bar beyond n must not change the past result.
    wild = bull + [Bar(bull[-1].time + 3600, 9999.0, 1.0, 2.0, 5000.0)]
    c.expect("appending a future bar cannot change the closed-bar result",
             structure_bias(wild, 120) == structure_bias(bull, 120))
    return c.rows


def scen_mtf_agreement():
    c = Check()
    bull, bear = stair(120, True), stair(120, False)
    flat, tiny = synth(88), synth(5)
    r = mtf_evaluate(bull, 120, bull, 120, bull, 120)
    c.expect("all frames BULL -> unanimous BULL, no conflict",
             r["bias"] == BULL and not r["conflict"])
    r = mtf_evaluate(bull, 120, bear, 120, bear, 120)
    c.expect("D1 BULL vs H4/H1 BEAR -> conflict collapses to NEUTRAL",
             r["bias"] == NEUTRAL and r["conflict"])
    r = mtf_evaluate(flat, 88, bull, 120, bull, 120)
    c.expect("NEUTRAL D1 abstains -> H4/H1 BULL",
             r["bias"] == BULL and not r["conflict"])
    r = mtf_evaluate(tiny, 5, bull, 120, bull, 120)
    c.expect("not-ready D1 excluded -> BULL",
             r["bias"] == BULL and r["d1"]["ready"] is False)
    r = mtf_evaluate(flat, 88, flat, 88, flat, 88)
    c.expect("all frames abstain -> NEUTRAL without conflict",
             r["bias"] == NEUTRAL and not r["conflict"])
    r = mtf_evaluate(tiny, 5, tiny, 5, tiny, 5)
    c.expect("nothing ready -> NEUTRAL and evaluate reports not ready",
             r["bias"] == NEUTRAL and not r["ready"])
    return c.rows


def scen_decide_htf_readiness():
    c = Check()
    r = synth_grind(200)
    e = Engine()
    e.process(r, 200, ENGINE_PARAMS)
    c.expect("grind fixture: inconclusive local confluence (BULL,BEAR,BULL)",
             int(e.bias) == BULL and int(e.liq_bias) == BULL
             and int(e.zone_bias) == BEAR)
    d0 = e.decide(NEUTRAL)
    c.expect("no higher-TF input -> level wait WATCH",
             d0["output"] == 1 and d0["reason"].startswith("waiting for close"))
    dB = e.decide(BULL)
    c.expect("aligned higher-TF -> BUY BIAS with +htf evidence",
             dB["output"] == 2 and "+htf" in dB["reason"])
    dBr = e.decide(BEAR)
    c.expect("contrary higher-TF -> agreement WATCH (never a bare level wait)",
             dBr["output"] == 1
             and "waiting for higher-timeframe agreement" in dBr["reason"]
             and "local bullish vs higher-timeframe bearish" in dBr["reason"])
    e2 = Engine()
    e2.process(synth(160), 160, ENGINE_PARAMS)
    rd2 = e2.readiness()
    buckets2 = (rd2["detected"] + rd2["watching"] + rd2["approaching"]
                + rd2["zone_touched"] + rd2["awaiting_confirmation"]
                + rd2["confirmed_active"])
    c.expect("readiness buckets partition the active signals (n=160)",
             buckets2 == rd2["active_total"] and rd2["active_total"] > 0)
    e3 = Engine()
    e3.process(synth(400), 400, ENGINE_PARAMS)
    rd3 = e3.readiness()
    last_t = 1740960000 + 399 * 300
    active3 = [x for x in e3.signals.s if x["state"] < SIG_INVALIDATED]
    c.expect("only fresh-window signals active at n=400 (expiry enforced)",
             all(x["available_time"] + 24 * 300 > last_t for x in active3))
    c.expect("zone expiry keeps capacity for fresh signals (active > 0)",
             rd3["active_total"] > 0)
    c.expect("census never exceeds the registry size",
             rd3["detected"] + rd3["active_total"] <= len(e3.signals.s))
    return c.rows


def synth_reject():
    """Mini-fixture: synth(88) (equal-top level 2011.0 still active) plus one
    bar whose high pierces the level while its close stays below - a wick-only
    reject, the SWEEP_REJECTION detection path."""
    bars = synth(88)
    bars.append(Bar(bars[-1].time + 300, 2011.3, 2010.4, 2010.7, 2010.5))
    return bars


def scen_signal_explanation():
    c = Check()
    e = Engine()
    e.process(synth(100), 100, ENGINE_PARAMS)   # before capacity compaction
    sigs = e.signals.s
    c.expect("every signal carries a detection reason",
             len(sigs) > 0 and all(x["kind"] != DETECT_NONE for x in sigs))
    kinds = {x["kind"] for x in sigs}
    c.expect("equal level / FVG / OB kinds observed",
             {DETECT_EQUAL_LEVEL, DETECT_FVG, DETECT_OB} <= kinds)
    c.expect("CHoCH kind observed", DETECT_CHOCH in kinds)
    c.expect("sweep acceptance kind observed", DETECT_SWEEP_ACCEPTANCE in kinds)
    eb = Engine()
    eb.process(stair(120, True), 120, ENGINE_PARAMS)
    c.expect("BOS kind observed on the trending staircase",
             DETECT_BOS in {x["kind"] for x in eb.signals.s})
    er = Engine()
    rr = synth_reject()
    er.process(rr, len(rr), ENGINE_PARAMS)
    c.expect("sweep rejection kind observed on the wick-pierce fixture",
             DETECT_SWEEP_REJECTION in {x["kind"] for x in er.signals.s})
    c.expect("every detection kind has display text",
             set(DETECT_TEXT) == set(range(11)))
    c.expect("every lifecycle state has display text",
             set(STATE_TEXT) == set(range(9)))
    x = next(s for s in sigs if s["kind"] == DETECT_EQUAL_LEVEL)
    text = explain_signal(x)
    c.expect("explanation names kind, state and level",
             DETECT_TEXT[x["kind"]] in text and STATE_TEXT[x["state"]] in text
             and "level=" in text and "invalidation=" in text
             and "target=" in text and "required:" in text)
    c.expect("required confirmation follows signal direction",
             required_confirmation_text(x) ==
             ("close above level and above prior bar high"
              if x["direction"] == BULL
              else "close below level and below prior bar low"))
    return c.rows


def scen_signal_timestamps():
    c = Check()
    engines = []
    for build in (lambda: (synth(100), 100),
                  lambda: (synth(120), 120),
                  lambda: (synth(400), 400),
                  lambda: (synth_grind(200), 200),
                  lambda: (stair(120, True), 120),
                  lambda: (synth_reject(), 89)):
        bars, n = build()
        e = Engine()
        e.process(bars, n, ENGINE_PARAMS)
        engines.append(e)
    sigs = [x for e in engines for x in e.signals.s]
    ok_order = ok_create = ok_chain = ok_state = True
    for x in sigs:
        # every transition strictly after availability (never on the
        # creation candle) and event <= available
        for t in (x["watching_time"], x["approaching_time"], x["touch_time"],
                  x["waiting_time"], x["confirmation_time"]):
            if t and not (x["available_time"] < t):
                ok_create = False
        if not (x["event_time"] <= x["available_time"]):
            ok_order = False
        # lifecycle chain: touch < waiting < confirmation <= termination
        if x["waiting_time"] and not (
                x["touch_time"] and x["touch_time"] < x["waiting_time"]):
            ok_chain = False
        if x["confirmation_time"] and not (
                x["waiting_time"] < x["confirmation_time"]):
            ok_chain = False
        if x["termination_time"] and x["confirmation_time"] and not (
                x["confirmation_time"] <= x["termination_time"]):
            ok_chain = False
        # current state implies its timestamps exist
        st = x["state"]
        if st == SIG_WATCHING and not x["watching_time"]:
            ok_state = False
        if st == SIG_APPROACHING and not x["approaching_time"]:
            ok_state = False
        if st == SIG_TOUCHED and not x["touch_time"]:
            ok_state = False
        if st >= SIG_WAITING and st <= SIG_CONFIRMED and not (
                x["touch_time"] and x["waiting_time"]):
            ok_state = False
        if st == SIG_CONFIRMED and not x["confirmation_time"]:
            ok_state = False
        if st in (SIG_INVALIDATED, SIG_EXPIRED) and not x["termination_time"]:
            ok_state = False
        if st == SIG_COMPLETED and not (
                x["confirmation_time"] and x["termination_time"]):
            ok_state = False
    c.expect("event <= available, all transitions strictly after available",
             ok_order and ok_create)
    c.expect("touch < waiting < confirmation <= termination (touch != confirmation)",
             ok_chain)
    c.expect("current state implies its transition timestamps",
             ok_state)
    c.expect("a confirmed chain exists somewhere in the fixtures",
             any(x["confirmation_time"] > 0 for x in sigs))
    c.expect("touch is never a confirmation (states are distinct stages)",
             all(x["touch_time"] != x["confirmation_time"]
                 for x in sigs if x["confirmation_time"]))
    return c.rows


def staged_zone_lifecycle():
    """Unit-level staged zone: creation bar ignored, first touch, second
    touch mitigates, expiry fires, invalidation beats expiry."""
    def bar(t, h, l, c):
        return Bar(t, h, l, c)

    out = {}
    zb = ZoneBook(new_logic=True)
    zb.add(1, BULL, 100, 100, 10, 11, 8, expiry=1000)   # kind = OB
    z = zb.z[0]
    zb.update(bar(100, 10.5, 9.9, 10.2))
    out["creation"] = (z["state"] == ZONE_ACTIVE and z["touch_count"] == 0)
    zb.update(bar(200, 10.5, 9.9, 10.2))
    out["touch"] = (z["state"] == ZONE_TOUCHED and z["touch_count"] == 1
                    and z["first_touch_time"] == 200)
    zb.update(bar(300, 10.5, 9.9, 10.2))
    out["mitigate"] = (z["state"] == ZONE_MITIGATED
                       and z["mitigated_time"] == 300
                       and z["touch_count"] == 2)
    zbe = ZoneBook(new_logic=True)
    zbe.add(2, BULL, 100, 100, 10, 11, 8, expiry=500)
    zbe.update(bar(600, 10.5, 9.9, 10.2))
    ze = zbe.z[0]
    out["expire"] = (ze["state"] == ZONE_EXPIRED
                     and ze["expired_time"] == 600
                     and ze["touch_count"] == 0)
    zbi = ZoneBook(new_logic=True)
    zbi.add(2, BULL, 100, 100, 10, 11, 8, expiry=500)
    zbi.update(bar(600, 10.5, 9.9, 7.5))       # close < invalidation
    zi = zbi.z[0]
    out["invalidation_beats_expiry"] = (zi["state"] == ZONE_INVALID
                                        and zi["invalidated_time"] == 600
                                        and zi["expired_time"] == 0)
    return out, z


def scen_zone_explanation():
    c = Check()
    out, staged = staged_zone_lifecycle()
    c.expect("staged: creation bar never touches its own zone",
             out["creation"])
    c.expect("staged: first touch stamps touch history",
             out["touch"] and staged["first_touch_time"] == 200)
    c.expect("staged: second touch mitigates with its own stamp",
             out["mitigate"] and staged["mitigated_time"] == 300)
    c.expect("staged: expiry is terminal with its own stamp",
             out["expire"])
    c.expect("staged: invalidation beats expiry (conservative order)",
             out["invalidation_beats_expiry"])
    c.expect("every zone kind has display text", set(ZONE_KIND_TEXT) == {1, 2})
    c.expect("every zone state has display text",
             set(ZONE_STATE_TEXT) == set(range(5)))
    text = explain_zone(staged)
    c.expect("explanation names kind, state, geometry and stamps",
             "order block" in text and "MITIGATED" in text
             and "bullish" in text and "[10.00000,11.00000]" in text
             and "touches=2" in text and "first_touch=200" in text
             and "mitigated=300" in text and "invalidated=0" in text)
    e = Engine()
    e.process(synth(100), 100, ENGINE_PARAMS)
    zs = e.zones.z
    c.expect("engine zones all carry a known kind",
             len(zs) > 0 and all(z["kind"] in ZONE_KIND_TEXT for z in zs))
    c.expect("engine explanations render for every zone",
             all(explain_zone(z) != "" for z in zs))
    return c.rows


def scen_zone_timestamps():
    c = Check()
    engines = []
    for bars, n in ((synth(100), 100), (synth(400), 400),
                    (synth_grind(200), 200), (stair(120, True), 120)):
        e = Engine()
        e.process(bars, n, ENGINE_PARAMS)
        engines.append(e)
    zs = [z for e in engines for z in e.zones.z]
    ok_order = ok_stamps = ok_state = ok_expiry = True
    has_mitigated = has_expired = has_invalid = has_touched = False
    for z in zs:
        if z["first_touch_time"] and not (
                z["available_time"] < z["first_touch_time"]):
            ok_order = False
        if z["mitigated_time"] and not (
                z["first_touch_time"]
                and z["first_touch_time"] < z["mitigated_time"]):
            ok_order = False
        for t in (z["invalidated_time"], z["expired_time"]):
            if t and not (z["available_time"] < t):
                ok_order = False
        if (z["touch_count"] > 0) != (z["first_touch_time"] > 0):
            ok_stamps = False
        st = z["state"]
        if st == ZONE_ACTIVE and not (z["touch_count"] == 0
                                      and z["validation_time"]
                                      == z["available_time"]):
            ok_state = False
        if st == ZONE_TOUCHED:
            has_touched = True
            if not (z["touch_count"] >= 1 and z["first_touch_time"] > 0
                    and z["mitigated_time"] == 0
                    and z["validation_time"] == z["first_touch_time"]):
                ok_state = False
        if st == ZONE_MITIGATED:
            has_mitigated = True
            if not (z["touch_count"] >= 2
                    and z["validation_time"] == z["mitigated_time"]):
                ok_state = False
        if st == ZONE_INVALID:
            has_invalid = True
            if not (z["invalidated_time"] > 0
                    and z["validation_time"] == z["invalidated_time"]):
                ok_state = False
        if st == ZONE_EXPIRED:
            has_expired = True
            if not (z["expired_time"] > 0
                    and z["validation_time"] == z["expired_time"]):
                ok_state = False
        # engine wiring: zone expiry mirrors the signal expiry input
        if not (z["expiry_time"] > 0
                and z["expiry_time"]
                == z["available_time"] + 24 * 300):
            ok_expiry = False
    c.expect("touch/mitigation/termination stamps ordered after availability",
             ok_order)
    c.expect("touch_count and first_touch_time always agree", ok_stamps)
    c.expect("current state implies its stamps (validation == last stamp)",
             ok_state)
    c.expect("engine zone expiry == available + signal_expiry_bars*period",
             ok_expiry)
    c.expect("all five zone states observed across fixtures",
             has_touched and has_mitigated and has_invalid and has_expired)
    return c.rows


SCENARIOS = [
    ("Test_SignalLifecycle (existing MQL5 test)", scen_test_signal_lifecycle),
    ("Test_AuditSignalEdges (existing MQL5 test)", scen_test_signal_edges),
    ("Stranded single-bar tap probe (new)", scen_stranded_tap),
    ("Zone creation/lifecycle probe (new)", scen_zone_lifecycle),
    ("Registry capacity starvation probe (new)", scen_capacity),
    ("Session PDH/PDL probe (new)", scen_session),
]

ENGINE_SCENARIOS = [
    ("Engine replay determinism (batch vs chunked vs reset)", scen_engine_replay),
    ("Engine no-lookahead across every bar", scen_engine_no_lookahead),
    ("Engine decision outputs (NO_CLEAR/WATCH/BUY)", scen_engine_decision),
    ("MTF structure bias (causal per-frame pass)", scen_mtf_structure),
    ("MTF agreement/conflict across D1/H4/H1", scen_mtf_agreement),
    ("Decision higher-TF input + readiness census", scen_decide_htf_readiness),
    ("Signal explanation payload (spec 7)", scen_signal_explanation),
    ("Signal transition timestamps / confirm rules", scen_signal_timestamps),
    ("Zone explanation payload + staged lifecycle (spec 5/7)",
     scen_zone_explanation),
    ("Zone transition timestamps + expiry wiring", scen_zone_timestamps),
]


def scen_dashboard():
    """Dashboard (Phase 2): 12 information groups assembled from facts,
    rendered deterministically, with no new analysis or thresholds."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [dash-fail] {label}: {detail}")

    n = 160
    r = synth(n)
    e = Engine()
    for i in range(n):
        e.process(r, i, ENGINE_PARAMS)
    mtf = mtf_evaluate(r, n, r, n, r, n)
    regime, ratio = regime_detect(r, n)
    sess = session_build(r, True)
    v170 = {"regime": regime, "regime_ratio": ratio, "sessions": sess,
            "volume_profile": {"poc": 2100.0, "value_area_high": 2150.0,
                               "value_area_low": 2050.0, "valid": True}}
    d = build_dashboard(e, mtf, v170, r, 14)
    expect("dashboard_build", d is not None, "Build returned None")
    if d is None:
        return rows
    out = render_dashboard(d)

    # 1) all 12 numbered groups present, in order
    headers = ["1. DECISION:", "2. MARKET BIAS:", "3. SETUP QUALITY:",
               "4. MTF CONTEXT:", "5. ENTRY READINESS:",
               "6. CONFIRMATION:", "7. INVALIDATION RISK:",
               "8. STRUCTURE:", "9. LIQUIDITY & SESSION:",
               "10. STRONGEST AOIs:", "11. SIGNAL TRIGGERS:",
               "12. REGIME & VOLUME:"]
    pos = [out.find(h) for h in headers]
    expect("dash_12_groups", all(p >= 0 for p in pos)
           and pos == sorted(pos), f"header positions={pos}")

    # 2) decision group matches an independent Decide call
    dec = e.decide(mtf["bias"])
    expect("dash_decision",
           out.find(f"1. DECISION: {DECISION_TEXT[dec['output']]}") >= 0
           and out.find(dec["reason"]) >= 0
           and d["decision_score"] == dec["score"],
           f"output={dec['output']} score={dec['score']}")

    # 3) contributions sum to the decision score (group-3 invariant)
    csum = (d["contrib_structure"] + d["contrib_liquidity"]
            + d["contrib_zone"] + d["contrib_htf"])
    expect("dash_contrib_sum", csum == d["decision_score"],
           f"sum={csum} score={d['decision_score']}")

    # 4) MTF group mirrors the snapshot (identity + rendered aggregate)
    expect("dash_mtf",
           d["mtf"] is mtf
           and out.find(f"-> {BIAS_TEXT[mtf['bias']]}") >= 0,
           f"bias={mtf['bias']} conflict={mtf['conflict']}")

    # 5) readiness copy equals an independent engine call
    expect("dash_readiness", d["readiness"] == e.readiness(),
           f"readiness={d['readiness']}")

    # 6/7/11) counts vs independent scans; signal lines newest first
    active = [x for x in e.signals.s if x["state"] < SIG_INVALIDATED]
    waiting = [x for x in active if x["state"] == SIG_WAITING]
    invd = [x for x in active if x["invalidation"] != 0]
    expect("dash_signal_counts",
           d["active_signals"] == len(active)
           and d["waiting_count"] == len(waiting)
           and d["invalidation_count"] == len(invd),
           f"active={d['active_signals']}/{len(active)} "
           f"waiting={d['waiting_count']}/{len(waiting)} "
           f"inv={d['invalidation_count']}/{len(invd)}")
    if active:
        newest = active[-1]
        expect("dash_newest_first",
               out.find(explain_signal(newest).replace(
                   "distance=inf", "distance=n/a")) >= 0,
               f"newest=#{newest['id']}")

    # 8) structure group mirrors tracked swings/classes/events
    exp_high = e.prev_high_sw["price"] if e.prev_high_sw else 0.0
    expect("dash_structure",
           d["confirmed_high"] == exp_high
           and d["last_event"] == e.last_structure_event
           and EVENT_TEXT[d["last_event"]] in out,
           f"event={d['last_event']} high={d['confirmed_high']} "
           f"class={d['high_class']}")

    # 9) level count, PDH/PDL copy (sentinels normalized), session markers
    n_lv = sum(1 for lv in e.liq.a if lv["state"] == LIQ_ACTIVE)
    exp_pdh = e.pdh if math.isfinite(e.pdh) else 0.0
    exp_pdl = e.pdl if math.isfinite(e.pdl) else 0.0
    expect("dash_levels",
           d["active_levels"] == n_lv
           and d["pdh"] == exp_pdh and d["pdl"] == exp_pdl
           and "ASIA=" in out and "LONDON=" in out and "NY=" in out
           and "dist=inf" not in out and "PDL=inf" not in out,
           f"levels={d['active_levels']}/{n_lv} "
           f"asia_ready={d['asia_ready']}")

    # 10) AOI: active-zone count matches; a found AOI has non-negative
    # distance
    n_az = sum(1 for z in e.zones.z if z["state"] < ZONE_MITIGATED)
    expect("dash_aoi",
           d["active_zones"] == n_az
           and (not d["aoi_found"] or d["aoi_distance"] >= 0.0),
           f"zones={d['active_zones']}/{n_az} found={d['aoi_found']} "
           f"score={d['aoi_score']:.4f}")

    # 12) regime + volume-profile values appear verbatim
    expect("dash_regime_vp",
           f"regime={REGIME_TEXT[regime]}" in out
           and f"POC={2100.0:.5f}" in out
           and f"VAH={2150.0:.5f}" in out
           and f"VAL={2050.0:.5f}" in out,
           f"regime={regime} ratio={ratio:.3f}")

    # determinism: a fresh engine on the same bars renders identically
    e2 = Engine()
    for i in range(n):
        e2.process(r, i, ENGINE_PARAMS)
    d2 = build_dashboard(e2, mtf, v170, r, 14)
    expect("dash_determinism",
           d2 is not None and render_dashboard(d2) == out,
           "renders differ")

    # no lookahead: asof is the last tail bar; no event time exceeds it
    max_ev = max((x["event_time"] for x in e.signals.s), default=0)
    expect("dash_asof",
           d["asof"] == r[-1].time and max_ev <= d["asof"],
           f"asof={d['asof']} max_event={max_ev}")
    return rows


# registered after the definition (the SCENARIOS lists are built at import)
ENGINE_SCENARIOS.append(
    ("Dashboard: 12 information groups (Phase 2)", scen_dashboard))


def scenario_run(steps, exps, params=None):
    """Spec-6 scenario engine (M-2): replay an ordered list of closed bars
    through a fresh engine and check declarative expectations at their own
    step index. Every read is index-bounded (the engine's PDH scan and
    window reads only see bars[0..step]), so no expectation can be
    influenced by a future bar - no-lookahead by construction.
    steps: list of Bar, oldest first. exps: dicts with 'step' + 'label'
    and any of min_active / max_active / decision / last_event (-1 or
    absent = unchecked). Returns {"total","passed","failed","first_failure"}.
    """
    p = dict(ENGINE_PARAMS if params is None else params)
    res = {"total": len(exps), "passed": 0, "failed": 0, "first_failure": ""}
    if not steps or not exps:
        return res
    e = Engine()
    touched = set()
    for s, bar in enumerate(steps):
        # closed = s+1: process steps[0..s] inclusive. The loop bound inside
        # process() is the only read limit, so steps[s+1..] are never touched
        # (no-lookahead) - identical to the MQL5 Run()'s Process(r, s+1, p).
        e.process(steps, s + 1, p)
        for ex in exps:
            if ex["step"] != s:
                continue
            touched.add(id(ex))
            ok, why = True, ""
            rd = e.readiness()
            if ex.get("min_active", -1) >= 0 and \
                    rd["active_total"] < ex["min_active"]:
                ok, why = False, (
                    f"active={rd['active_total']}<{ex['min_active']}")
            if ok and ex.get("max_active", -1) >= 0 and \
                    rd["active_total"] > ex["max_active"]:
                ok, why = False, (
                    f"active={rd['active_total']}>{ex['max_active']}")
            if ok and ex.get("decision", -1) >= 0:
                d = e.decide()
                if d["output"] != ex["decision"]:
                    ok, why = False, (
                        f"decision={d['output']}!={ex['decision']}")
            if ok and ex.get("last_event", -1) >= 0 and \
                    e.last_structure_event != ex["last_event"]:
                ok, why = False, f"event={e.last_structure_event}"
            res["passed" if ok else "failed"] += 1
            if not ok and res["first_failure"] == "":
                res["first_failure"] = f"{ex['label']} ({why})"
    # Mistyped/out-of-range steps never evaluate: report them as failed so
    # a scenario cannot silently pass (mirrors the MQL5 Run() touched[]).
    for ex in exps:
        if id(ex) not in touched:
            res["failed"] += 1
            if res["first_failure"] == "":
                res["first_failure"] = f"{ex['label']} (step out of range)"
    return res


def scen_scenario_engine():
    """Spec-6 scenario engine (M-2, Phase 3): declarative bar-list replay
    with per-step expectations - the Python half of Test_Scenario.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [scenario-fail] {label}: {detail}")

    r = synth(130)
    exps = [
        {"step": 4, "label": "quiet_open", "min_active": 0,
         "max_active": 0, "decision": 0},
        {"step": 15, "label": "early_signals_watch", "min_active": 4,
         "max_active": 12, "decision": 1},
        {"step": 60, "label": "mid_lifecycle", "min_active": 8,
         "max_active": 14, "decision": 1},
        {"step": 94, "label": "choch_buy", "min_active": 8,
         "decision": 2, "last_event": EVENT_CHOCH},
        {"step": 129, "label": "end_state", "min_active": 20,
         "decision": 2, "last_event": EVENT_CHOCH},
    ]
    res = scenario_run(r, exps)
    expect("scenario_lifecycle_5of5",
           res["passed"] == 5 and res["failed"] == 0,
           res["first_failure"])
    # No-lookahead: the exact step-119 state must also hold when only
    # steps[0..119] are supplied - future bars cannot change the past.
    tight = [{"step": 119, "label": "trunc_exact_119", "min_active": 23,
              "max_active": 23, "decision": 2, "last_event": EVENT_CHOCH}]
    rf = scenario_run(r, tight)
    rt = scenario_run(r[:120], tight)
    expect("scenario_tight_full", rf["failed"] == 0, rf["first_failure"])
    expect("scenario_truncation_no_lookahead", rt["failed"] == 0,
           rt["first_failure"])
    # A mistyped step must fail, never silently pass.
    bogus = [{"step": 999, "label": "out_of_range", "min_active": 0,
              "max_active": 0, "decision": 0}]
    rb = scenario_run(r, bogus)
    expect("scenario_out_of_range_fails", rb["failed"] == 1, str(rb))
    return rows


def scen_pipeline_integration():
    """Integration (audit 9.2): the indicator-shell contract over a full
    synth(160) - per-new-bar processing, MTF + dashboard build/render, two
    independent passes. Asserts render determinism, non-decreasing as-of,
    and causal signal timestamps (nothing beyond the current bar)."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [integration-fail] {label}: {detail}")

    r = synth(160)
    n = len(r)

    def shell():
        e = Engine()
        renders, causal_ok, mono_ok = [], True, True
        last_asof = 0
        for i in range(n):
            e.process(r, i + 1, ENGINE_PARAMS)
            for s in e.signals.s:
                if (s["event_time"] > r[i].time
                        or s["available_time"] > r[i].time
                        or s["last_update_time"] > r[i].time):
                    causal_ok = False
            mtf = mtf_evaluate(r, i + 1, r, i + 1, r, i + 1)
            if mtf["asof"] < last_asof:
                mono_ok = False
            last_asof = mtf["asof"]
            regime, ratio = regime_detect(r, i + 1)
            sess = session_build(r[:i + 1], True)
            v170 = {"regime": regime, "regime_ratio": ratio,
                    "sessions": sess,
                    "volume_profile": {"poc": 2100.0,
                                       "value_area_high": 2150.0,
                                       "value_area_low": 2050.0,
                                       "valid": True}}
            d = build_dashboard(e, mtf, v170, r, i + 1)
            renders.append(render_dashboard(d) if d else "")
        return renders, causal_ok, mono_ok

    r1, c1, m1 = shell()
    r2, c2, m2 = shell()
    expect("integration_causal_timestamps", c1 and c2,
           "signal time beyond current bar")
    expect("integration_asof_monotonic", m1 and m2, "as-of went backwards")
    expect("integration_render_determinism", r1 == r2 and len(r1) == n,
           "renders differ between passes")
    # Early bars legitimately build nothing (MTF/V170 not ready yet); every
    # render is either empty or a full dashboard (header line + group 1),
    # and the final bar renders.
    expect("integration_render_nonempty",
           all(s == "" or "\n1. DECISION:" in s for s in r1)
           and "\n1. DECISION:" in r1[-1],
           "final bar did not render a dashboard")
    return rows


# Phase 3 registrations (after the definitions above)
ENGINE_SCENARIOS.append(
    ("Scenario engine: spec-6 no-lookahead replay (Phase 3)",
     scen_scenario_engine))
ENGINE_SCENARIOS.append(
    ("Integration: indicator-shell pipeline over synth(160) (Phase 3)",
     scen_pipeline_integration))


def scen_smt_divergence():
    """Spec-8 SMT peer divergence (Phase 5): executed mirror of
    QSMC_SMT::Compare - time-aligned close-to-close returns with opposite
    signs, plus every unavailability guard. MQL5 twin: Test_SMT.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [smt-fail] {label}: {detail}")

    t0 = 1740960000

    def from_closes(closes, t_off=0):
        out = []
        for i, c in enumerate(closes):
            o = closes[i - 1] if i else c
            out.append(Bar(t0 + t_off + i * 300, max(o, c) + 0.1,
                           min(o, c) - 0.1, c, o))
        return out

    prim_fall = [100, 102, 104, 106, 108, 110, 108, 106, 104, 102, 100]
    peer_rise = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110]
    P, B = from_closes(prim_fall), from_closes(peer_rise)

    s = smt_compare(P, B, 5)
    expect("smt_available_aligned", s["available"], str(s))
    expect("smt_bullish_divergence",
           s["bullish_divergence"] and not s["bearish_divergence"],
           str(s))
    expect("smt_primary_change_exact",
           abs(s["primary_change"] - (100 / 110 - 1)) < 1e-12,
           str(s["primary_change"]))
    expect("smt_peer_change_exact",
           abs(s["peer_change"] - (110 / 105 - 1)) < 1e-12,
           str(s["peer_change"]))
    expect("smt_event_time_primary_last",
           s["event_time"] == P[-1].time, str(s["event_time"]))

    s2 = smt_compare(B, P, 5)  # roles swapped
    expect("smt_bearish_divergence",
           s2["available"] and s2["bearish_divergence"]
           and not s2["bullish_divergence"], str(s2))

    expect("smt_unavailable_no_peer", not smt_compare(P, [], 5)["available"])
    # shift a full day: a +300 shift would still overlap the window and
    # legitimately align at another index (that is not a mismatch).
    shifted = from_closes(peer_rise, t_off=86400)
    expect("smt_unavailable_time_mismatch",
           not smt_compare(P, shifted, 5)["available"])
    expect("smt_unavailable_short_peer",
           not smt_compare(P, B[:4], 5)["available"])
    expect("smt_unavailable_short_primary",
           not smt_compare(P[:5], B, 5)["available"])
    zeroed = from_closes([100, 102, 104, 106, 108, 0,
                          108, 106, 104, 102, 100])
    expect("smt_unavailable_zero_anchor",
           not smt_compare(zeroed, B, 5)["available"])
    return rows


def scen_prior_day_m7():
    """M-7/R2 executed (Phase 5): the prior-day scan writes out-params only
    on success - the engine keeps 0.0 (no sentinels) until a full prior
    calendar day exists, then picks up the oracle day-1 range and a PDH
    sweep registers DETECT_PDH. Session::Build keeps its documented
    sentinel+flag contract. MQL5 twin: Test_PriorDay.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [priorday-fail] {label}: {detail}")

    t0 = 1740960000
    day1 = []
    for i in range(30):
        c = 100.0 + (0.2 if i % 2 == 0 else -0.2)
        h, l = c + 0.3, c - 0.3
        if i == 10:
            h = 102.0
        if i == 13:
            # second bar at the max: strict pivot window cannot confirm a
            # swing at 102, so the PDH is NOT already a liquidity level and
            # the sweep registers a real DETECT_PDH (no dedup collision).
            h = 102.0
        if i == 11:
            l = 98.2
        day1.append(Bar(t0 + i * 300, h, l, c, c - 0.1))
    # independent oracle (plain max/min over day-1 bars)
    oracle_hi = max(b.high for b in day1)
    oracle_lo = min(b.low for b in day1)

    p = dict(ENGINE_PARAMS)
    e = Engine()
    e.process(day1, 30, p)
    expect("m7_phaseA_engine_keeps_zero",
           e.pdh == 0.0 and e.pdl == 0.0, f"{e.pdh}/{e.pdl}")
    expect("m7_phaseA_no_pdh_signals",
           not any(x["kind"] in (DETECT_PDH, DETECT_PDL)
                   for x in e.signals.s))
    s1 = session_build(day1, True)
    expect("m7_session_flag_false_no_prior_day",
           s1["prior_day_ready"] is False and math.isinf(s1["pdh"]),
           str(s1["prior_day_ready"]))

    # day 2: quiet bars (no touch of the day-1 range) + one PDH sweep
    all_bars = list(day1)
    t2 = t0 + 86400
    for i in range(5):
        c = 100.5 + 0.1 * i
        all_bars.append(Bar(t2 + i * 300, c + 0.4, c - 0.4, c, c - 0.1))
    # sweep: high 103 > pdh 102, close 101 < 102 -> rejection, BEAR
    all_bars.append(Bar(t2 + 5 * 300, 103.0, 99.5, 101.0, 100.9))
    e.process(all_bars, len(all_bars), p)
    expect("m7_phaseB_engine_pdh_oracle",
           e.pdh == oracle_hi and e.pdl == oracle_lo,
           f"{e.pdh}/{e.pdl} vs {oracle_hi}/{oracle_lo}")
    pdh_sigs = [x for x in e.signals.s if x["kind"] == DETECT_PDH]
    expect("m7_phaseB_pdh_sweep_signal",
           len(pdh_sigs) == 1 and pdh_sigs[0]["direction"] == BEAR
           and e.liq_bias == BEAR,
           f"n={len(pdh_sigs)} liq={e.liq_bias}")
    s2 = session_build(all_bars, True)
    expect("m7_session_ready_with_oracle",
           s2["prior_day_ready"] is True and s2["pdh"] == oracle_hi,
           f"{s2['prior_day_ready']}/{s2['pdh']}")
    return rows


# Phase 5 registrations
ENGINE_SCENARIOS.append(
    ("SMT peer divergence: spec-8 Compare guards (Phase 5)",
     scen_smt_divergence))
ENGINE_SCENARIOS.append(
    ("Prior day: M-7 no-sentinel + PDH sweep signal (Phase 5)",
     scen_prior_day_m7))


# ---- V170 subsystem ports (Phase 6) ---------------------------------------
# Faithful ports of the pure-logic subsystems called by QSMC_V170::Evaluate.
# Every "ok" flag mirrors the MQL5 bool return; out-struct zeros are kept on
# the false path exactly like the MQL5 out-params.

AUCTION_UNKNOWN, AUCTION_BALANCE, AUCTION_IMBALANCE_UP, \
    AUCTION_IMBALANCE_DOWN = 0, 1, 2, 3
(WYCKOFF_UNKNOWN, WYCKOFF_A, WYCKOFF_B, WYCKOFF_C, WYCKOFF_D,
 WYCKOFF_E) = range(6)


def auction_classify(r, n, window, max_balance_atr):
    """Port of QSMC_Auction::Classify -> {"ok", "state", "range_atr"}."""
    out = {"ok": True, "state": AUCTION_UNKNOWN, "range_atr": 0.0}
    if window < 2 or n <= window:
        out["ok"] = False
        return out
    s = n - window
    hi, lo, tr = -math.inf, math.inf, 0.0
    for i in range(s, n):
        pc = r[i - 1].close if i > 0 else r[i].open
        tr += true_range(r[i].high, r[i].low, pc)
        if i < n - 1:
            hi = max(hi, r[i].high)
            lo = min(lo, r[i].low)
    mean = tr / window
    if mean <= 0 or hi <= lo:
        out["ok"] = False
        return out
    out["range_atr"] = (hi - lo) / mean
    last = r[n - 1].close
    if last > hi and out["range_atr"] > max_balance_atr:
        out["state"] = AUCTION_IMBALANCE_UP
    elif last < lo and out["range_atr"] > max_balance_atr:
        out["state"] = AUCTION_IMBALANCE_DOWN
    elif out["range_atr"] <= max_balance_atr:
        out["state"] = AUCTION_BALANCE
    return out


def wyckoff_detect(r, n, window, tolerance):
    """Port of QSMC_Wyckoff::Detect -> dict with phase/bias/range_position."""
    out = {"ok": False, "phase": WYCKOFF_UNKNOWN, "accumulation_bias": False,
           "distribution_bias": False, "range_position": 0.0}
    if window < 4 or n <= window:
        return out
    s = n - window
    hi, lo = -math.inf, math.inf
    for i in range(s, n - 1):
        hi = max(hi, r[i].high)
        lo = min(lo, r[i].low)
    span = hi - lo
    if span <= 0:
        return out
    last = r[n - 1]
    out["range_position"] = (last.close - lo) / span
    spring = last.low < lo - tolerance and last.close > lo
    upthrust = last.high > hi + tolerance and last.close < hi
    up = last.close > hi
    down = last.close < lo
    if spring:
        out["phase"], out["accumulation_bias"] = WYCKOFF_C, True
    elif upthrust:
        out["phase"], out["distribution_bias"] = WYCKOFF_C, True
    elif up:
        out["phase"], out["accumulation_bias"] = WYCKOFF_D, True
    elif down:
        out["phase"], out["distribution_bias"] = WYCKOFF_D, True
    elif out["range_position"] > 0.75:
        out["phase"], out["distribution_bias"] = WYCKOFF_B, True
    elif out["range_position"] < 0.25:
        out["phase"], out["accumulation_bias"] = WYCKOFF_B, True
    else:
        out["phase"] = WYCKOFF_A
    out["ok"] = True
    return out


def delta_estimate(r, start, count):
    """Port of QSMC_Delta::Estimate (tick-volume proxy). Note: the MQL5
    original adds every bar's delta to BOTH estimated_delta and
    cumulative_delta - faithfully mirrored here."""
    out = {"ok": False, "estimated_delta": 0.0, "cumulative_delta": 0.0,
           "absorption_score": 0.0, "bars": 0}
    n = len(r)
    if count < 1 or start < 0 or start + count > n:
        return out
    absorbed = 0.0
    total = 0.0
    for i in range(start, start + count):
        rng = r[i].high - r[i].low
        if rng <= 0:
            continue
        signed_fraction = 2.0 * (r[i].close - r[i].low) / rng - 1.0
        d = signed_fraction * r[i].tick_volume
        out["estimated_delta"] += d
        out["cumulative_delta"] += d
        total += r[i].tick_volume
        if abs(r[i].close - r[i].open) <= rng * 0.2:
            absorbed += r[i].tick_volume
    out["absorption_score"] = absorbed / total if total > 0 else 0.0
    out["bars"] = count
    out["ok"] = True
    return out


def time_cycles_build(r, n):
    """Port of QSMC_TimeCycles::Build: 24 broker-server hour buckets."""
    buckets = [{"hour": h, "samples": 0, "mean_range": 0.0,
                "mean_tick_volume": 0.0} for h in range(24)]
    for i in range(n):
        h = server_hour(r[i].time)
        b = buckets[h]
        b["samples"] += 1
        b["mean_range"] += r[i].high - r[i].low
        b["mean_tick_volume"] += r[i].tick_volume
    for b in buckets:
        if b["samples"] > 0:
            b["mean_range"] /= b["samples"]
            b["mean_tick_volume"] /= b["samples"]
    return buckets


def time_cycles_get(buckets, hour):
    """Port of QSMC_TimeCycles::Get: None when out of range or empty."""
    if hour < 0 or hour >= len(buckets):
        return None
    b = buckets[hour]
    return dict(b) if b["samples"] > 0 else None


def nodes_build(r, n, bins):
    """Port of QSMC_Nodes::Build: tick-volume profile, HVN == POC (as in
    the MQL5 original), LVN = min non-empty bin."""
    out = {"ok": False, "poc": 0.0, "hvn": 0.0, "lvn": 0.0, "poc_bin": -1}
    if n < 1 or bins < 2:
        return out
    lo = min(r[i].low for i in range(n))
    hi = max(r[i].high for i in range(n))
    if hi <= lo:
        return out
    hist = [0.0] * bins
    for i in range(n):
        p = (r[i].high + r[i].low + r[i].close) / 3.0
        b = bin_index(p, lo, hi, bins)
        hist[b] += r[i].tick_volume
    imax = imin = -1
    vmax, vmin = -1.0, math.inf
    for b in range(bins):
        if hist[b] > 0:
            if hist[b] > vmax:
                vmax, imax = hist[b], b
            if hist[b] < vmin:
                vmin, imin = hist[b], b
    if imax < 0:
        return out
    out["poc_bin"] = imax
    out["poc"] = lo + (imax + 0.5) * (hi - lo) / bins
    out["hvn"] = out["poc"]
    out["lvn"] = lo + (imin + 0.5) * (hi - lo) / bins
    out["ok"] = True
    return out


def mo_get(r, n):
    """Port of QSMC_MO::Get: first open of the current server day."""
    out = {"ok": False, "midnight_open": 0.0, "distance": 0.0,
           "midnight_time": 0, "ready": False}
    if n < 1:
        return out
    d = day_start(r[n - 1].time)
    for i in range(n - 1, -1, -1):
        if r[i].time < d:
            out["midnight_open"] = r[i + 1].open
            out["midnight_time"] = r[i + 1].time
            out["ready"] = True
            break
    if out["ready"]:
        out["distance"] = r[n - 1].close - out["midnight_open"]
    out["ok"] = out["ready"]
    return out


def in_window(h, start, end):
    """Port of QSMC_Context::InWindow (overnight ranges supported)."""
    if start == end:
        return True
    if start < end:
        return start <= h < end
    return h >= start or h < end


def context_evaluate(r, n, anchor, start_hour, end_hour):
    """Port of QSMC_Context::Evaluate: kill-zone flag + anchored VWAP."""
    out = {"ok": False, "kill_zone": False, "server_hour": 0,
           "avwap": 0.0, "avwap_ready": False}
    if n < 1:
        return out
    out["server_hour"] = server_hour(r[n - 1].time)
    out["kill_zone"] = in_window(out["server_hour"], start_hour, end_hour)
    pv = v = 0.0
    for i in range(n):
        if r[i].time >= anchor:
            typ = (r[i].high + r[i].low + r[i].close) / 3.0
            pv += typ * r[i].tick_volume
            v += r[i].tick_volume
    if v > 0:
        out["avwap"] = pv / v
        out["avwap_ready"] = True
    out["ok"] = True
    return out


def smcx_extract(r, n, atr):
    """Port of QSMC_SmcX::Extract: causal latest-bar features."""
    out = {"ok": False, "return_atr": 0.0, "close_location": 0.0,
           "range_percentile": 0.0, "body_ratio": 0.0}
    if n < 2 or atr <= 0:
        return out
    i = n - 1
    out["return_atr"] = (r[i].close - r[i - 1].close) / atr
    rng = r[i].high - r[i].low
    if rng > 0:
        out["close_location"] = (r[i].close - r[i].low) / rng
        out["body_ratio"] = abs(r[i].close - r[i].open) / rng
    count = min(50, n - 1)
    below = 0
    for j in range(count):
        k = n - count + j - 1
        if (r[k].high - r[k].low) <= rng:
            below += 1
    out["range_percentile"] = below / count
    out["ok"] = True
    return out


def confluence_evaluate(biases, weights):
    """Port of QSMC_ConfluenceMatrix::Evaluate: weight-normalized vote."""
    out = {"ok": False, "score": 0.0, "aligned": 0, "available": 0,
           "bias": NEUTRAL}
    if len(weights) < len(biases) or len(biases) < 1:
        return out
    s = den = 0.0
    for b, w in zip(biases, weights):
        if w <= 0 or b == NEUTRAL:
            continue
        s += b * w
        den += w
        out["available"] += 1
    if den <= 0:
        return out
    out["score"] = s / den
    out["bias"] = (BULL if out["score"] > 0
                   else (BEAR if out["score"] < 0 else NEUTRAL))
    out["aligned"] = sum(1 for b in biases if b == out["bias"])
    out["ok"] = True
    return out


def narrative_build(bias, structure, liquidity_sweep, near_zone, expanding):
    """Port of QSMC_Narrative::Build (exact string composition)."""
    s = ("Bullish context" if bias == BULL
         else ("Bearish context" if bias == BEAR else "Neutral context"))
    if structure == EVENT_BOS:
        s += "; structure BOS"
    elif structure == EVENT_CHOCH:
        s += "; structure CHoCH"
    elif structure == EVENT_MSS:
        s += "; structure MSS"
    if liquidity_sweep:
        s += "; liquidity event"
    if near_zone:
        s += "; price near active zone"
    s += "; expansion regime" if expanding else "; no confirmed expansion"
    return s


def fund_evaluate(current, previous, now, max_age_seconds):
    """Port of QSMC_Fund::Evaluate (caller-supplied observations only)."""
    out = {"ok": False, "stale": False, "normalized_cot": 0.0,
           "oi_change": 0.0}
    if not current["cot_available"] and not current["oi_available"]:
        return out
    out["stale"] = (max_age_seconds > 0
                    and now - current["asof"] > max_age_seconds)
    if out["stale"]:
        return out
    if current["cot_available"]:
        out["normalized_cot"] = max(-1.0, min(1.0, current["cot_net"]))
    if (current["oi_available"] and previous["oi_available"]
            and previous["open_interest"] != 0):
        out["oi_change"] = (current["open_interest"]
                            / previous["open_interest"] - 1)
    out["ok"] = True
    return out


def strong_score(displacement_atr, retests, fresh):
    """Port of QSMC_Strong::Score (bounded transparent heuristic)."""
    d = max(0.0, min(3.0, displacement_atr)) / 3.0
    rt = 1.0 / (1.0 + max(0, retests))
    return max(0.0, min(1.0, (0.75 * d + 0.25 * rt)
                        * (1.0 if fresh else 0.8)))


def strong_is_strong(score, threshold):
    return score >= threshold


def volume_profile_build(r, n, bins, value_fraction):
    """Port of QSMC_VolumeProfileEngine::Build: POC + value-area expansion."""
    out = {"ok": False, "poc": 0.0, "value_area_high": 0.0,
           "value_area_low": 0.0, "total_volume": 0.0, "bins": 0}
    if n < 1 or bins < 2 or value_fraction <= 0 or value_fraction > 1:
        return out
    lo, hi, tv = math.inf, -math.inf, 0.0
    for i in range(n):
        lo = min(lo, r[i].low)
        hi = max(hi, r[i].high)
        tv += r[i].tick_volume
    if hi <= lo or tv <= 0:
        return out
    v = [0.0] * bins
    for i in range(n):
        p = (r[i].high + r[i].low + r[i].close) / 3.0
        b = bin_index(p, lo, hi, bins)
        v[b] += r[i].tick_volume
    poc = 0
    for b in range(1, bins):
        if v[b] > v[poc]:
            poc = b
    target = tv * value_fraction
    covered = v[poc]
    left = right = poc
    while covered < target and (left > 0 or right < bins - 1):
        lv = v[left - 1] if left > 0 else -1.0
        rv = v[right + 1] if right < bins - 1 else -1.0
        if rv > lv:
            right += 1
            covered += max(0.0, rv)
        else:
            left -= 1
            covered += max(0.0, lv)
    step = (hi - lo) / bins
    out["poc"] = lo + (poc + 0.5) * step
    out["value_area_low"] = lo + left * step
    out["value_area_high"] = lo + (right + 1) * step
    out["total_volume"] = tv
    out["bins"] = bins
    out["ok"] = True
    return out


def tree_decide(structure_bias, zone_bias, liquidity_bias, regime_expanding):
    """Port of QSMC_Tree::Decide -> (bias, score)."""
    score = (int(structure_bias) * 2 + int(zone_bias)
             + int(liquidity_bias))
    if regime_expanding:
        score += 1 if score > 0 else (-1 if score < 0 else 0)
    if score >= 2:
        return BULL, score
    if score <= -2:
        return BEAR, score
    return NEUTRAL, score


def decision_assemble(structure, liquidity, zones, higher_tf):
    """Port of QSMC_Decision::Assemble -> (result, score): strong independent
    confluence => +1/-1 else 0; score = 2*structure + liquidity + zones + htf."""
    score = int(structure) * 2 + int(liquidity) + int(zones) + int(higher_tf)
    if score >= 3:
        return 1, score
    if score <= -3:
        return -1, score
    return 0, score


def v170_evaluate(r, peer, atr_period, structure_bias, zone_bias,
                  liquidity_bias):
    """Port of QSMC_V170::Evaluate - the composite wiring itself. Returns the
    snapshot dict; {"valid": False} on any guard failure (MQL5 false path)."""
    n = len(r)
    peer_n = len(peer)
    o = {"valid": False}
    if n < max(atr_period + 2, 20):
        return o
    atr = atr_sma(r, n - atr_period, atr_period)
    if atr is None:
        return o
    # MQL5 Build hours (0,8,8,13,13,21) are session_build's hardcoded
    # defaults; new_logic=True is MQL5's sentinel behavior on no-prior-day.
    o["sessions"] = session_build(r, True)
    o["regime"], o["regime_ratio"] = regime_detect(r, n, 8, 32, 0.65, 1.35)
    _a = auction_classify(r, n, 20, 2.0)
    o["auction"], o["auction_range_atr"] = _a["state"], _a["range_atr"]
    o["wyckoff"] = wyckoff_detect(r, n, 40, atr * 0.1)
    o["delta"] = delta_estimate(r, n - 20, 20)
    if peer_n > 0:
        o["smt"] = smt_compare(r, peer, 5)
    else:
        o["smt"] = {"available": False, "bullish_divergence": False,
                    "bearish_divergence": False, "event_time": 0,
                    "primary_change": 0.0, "peer_change": 0.0}
    o["hours"] = time_cycles_build(r, n)
    o["nodes"] = nodes_build(r, n, 32)
    o["volume_profile"] = volume_profile_build(r, n, 32, 0.70)
    # MQL5: Assemble(structure, liquidity, zones, NEUTRAL) - liquidity before
    # zones, unlike the confluence array below.
    o["decision"], _ = decision_assemble(structure_bias, liquidity_bias,
                                         zone_bias, NEUTRAL)
    o["midnight"] = mo_get(r, n)
    o["context"] = context_evaluate(r, n, day_start(r[-1].time), 7, 10)
    o["features"] = smcx_extract(r, n, atr)
    # MQL5 confluence: b=[structure, zone, liquidity], w=[2,1,1].
    o["confluence"] = confluence_evaluate([structure_bias, zone_bias,
                                           liquidity_bias], [2.0, 1.0, 1.0])
    o["tree_bias"], _ = tree_decide(structure_bias, zone_bias, liquidity_bias,
                                    o["regime"] == 3)
    o["strength"] = strong_score(abs(o["features"]["return_atr"]), 0, True)
    o["narrative"] = narrative_build(o["confluence"]["bias"], EVENT_NONE,
                                     False, False, o["regime"] == 3)
    o["valid"] = True
    return o


def scen_v170_subsystems():
    """Phase 6: executed coverage of the pure-logic V170 subsystems - every
    expectation hand-computed from the MQL5 source formulas. MQL5 twin:
    Test_V170Subsystems.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [v170-fail] {label}: {detail}")

    def B(o, h, l, c, tv=1):
        return Bar(0, h, l, c, o, tv)  # time filled per-case below

    # ---- Auction ----------------------------------------------------------
    # monotone-up series: window bars 2..5, TR=2.5 each (prev close inside
    # range), hi/lo from bars 2..4 = 105/100.5 -> range_atr = 4.5/2.5 = 1.8
    up = []
    for i, (o, h, l, c) in enumerate([(100, 101, 99, 100), (100, 102, 99.5, 101),
                                      (101, 103, 100.5, 102), (102, 104, 101.5, 103),
                                      (103, 105, 102.5, 104), (104, 106, 103.5, 105)]):
        up.append(B(o, h, l, c))
    a = auction_classify(up, 6, 4, 1.5)
    expect("auction_unknown_over_range", a["state"] == AUCTION_UNKNOWN
           and abs(a["range_atr"] - 1.8) < 1e-12, str(a))
    a = auction_classify(up, 6, 4, 2.0)
    expect("auction_balance_within_max", a["state"] == AUCTION_BALANCE
           and abs(a["range_atr"] - 1.8) < 1e-12, str(a))
    up2 = list(up)
    up2[5] = B(104, 107, 103.5, 106)
    a = auction_classify(up2, 6, 4, 1.5)
    # TR5 = 3.5 -> mean = 11/4 = 2.75; range = 4.5/2.75; close 106 > hi 105
    expect("auction_imbalance_up", a["state"] == AUCTION_IMBALANCE_UP
           and abs(a["range_atr"] - 4.5 / 2.75) < 1e-12, str(a))
    down = []
    for o, h, l, c in [(100, 101, 99, 100), (100, 101, 98.5, 99),
                       (99, 100, 97.5, 98), (98, 99, 96.5, 97),
                       (97, 98, 95.5, 96), (96, 97, 94.5, 95)]:
        down.append(B(o, h, l, c))
    a = auction_classify(down, 6, 4, 1.5)
    expect("auction_imbalance_down", a["state"] == AUCTION_IMBALANCE_DOWN
           and abs(a["range_atr"] - 1.8) < 1e-12, str(a))
    a = auction_classify(up, 4, 4, 1.5)
    expect("auction_guard_n_le_window", not a["ok"]
           and a["range_atr"] == 0.0, str(a))

    # ---- Wyckoff (window=6 over bars 1..5: hi=110 (bar3), lo=100) --------
    wk_base = [(100, 101, 99, 100.5), (100.5, 102, 100, 101),
               (101, 103, 100.5, 102), (102, 110, 101.5, 103),
               (103, 104, 102.5, 103.5), (103.5, 105, 103, 104)]

    def wk(last):
        bars = [B(o, h, l, c) for o, h, l, c in wk_base] + [last]
        return wyckoff_detect(bars, 7, 6, 0.5)

    w = wk(B(104.5, 104.5, 99.4, 100.4))  # low < 100-0.5, close > 100
    expect("wyckoff_spring_C_accum",
           w["ok"] and w["phase"] == WYCKOFF_C and w["accumulation_bias"]
           and abs(w["range_position"] - 0.04) < 1e-12, str(w))
    w = wk(B(104, 110.6, 104, 109.6))     # high > 110+0.5, close < 110
    expect("wyckoff_upthrust_C_dist",
           w["ok"] and w["phase"] == WYCKOFF_C and w["distribution_bias"],
           str(w))
    w = wk(B(110, 112, 110, 111))         # close > hi
    expect("wyckoff_up_D_accum",
           w["ok"] and w["phase"] == WYCKOFF_D and w["accumulation_bias"]
           and abs(w["range_position"] - 1.1) < 1e-12, str(w))
    w = wk(B(98, 100, 98, 99))            # close < lo
    expect("wyckoff_down_D_dist",
           w["ok"] and w["phase"] == WYCKOFF_D and w["distribution_bias"],
           str(w))
    w = wk(B(107, 109, 107, 108))         # rp = 0.8 > 0.75, no breakout
    expect("wyckoff_high_range_B_dist",
           w["ok"] and w["phase"] == WYCKOFF_B and w["distribution_bias"]
           and abs(w["range_position"] - 0.8) < 1e-12, str(w))
    w = wk(B(100, 102, 100, 101))         # rp = 0.1 < 0.25
    expect("wyckoff_low_range_B_accum",
           w["ok"] and w["phase"] == WYCKOFF_B and w["accumulation_bias"],
           str(w))
    w = wk(B(103, 105, 103, 104))         # rp = 0.4 -> A
    expect("wyckoff_mid_range_A",
           w["ok"] and w["phase"] == WYCKOFF_A, str(w))
    expect("wyckoff_guard", not wyckoff_detect(
        [B(1, 1, 1, 1)] * 6, 6, 6, 0.5)["ok"])

    # ---- Delta ------------------------------------------------------------
    d_bars = [B(101, 102, 100, 101, tv=100),   # sf=0, absorbed
              B(102, 104, 100, 104, tv=50),    # sf=+1
              B(102, 103, 101, 101, tv=80)]    # sf=-1
    d = delta_estimate(d_bars, 0, 3)
    expect("delta_exact_values",
           d["ok"] and d["estimated_delta"] == -30
           and d["cumulative_delta"] == -30
           and abs(d["absorption_score"] - 100 / 230) < 1e-12
           and d["bars"] == 3, str(d))
    d_bars.append(B(101.5, 101.5, 101.5, 101.5, tv=7))  # zero range: skipped
    d = delta_estimate(d_bars, 0, 4)
    # MQL5 continues BEFORE total +=, so the zero-range bar contributes
    # nothing at all: score stays 100/230 (only the bar count changes).
    expect("delta_zero_range_bar_skipped",
           d["ok"] and d["estimated_delta"] == -30
           and abs(d["absorption_score"] - 100 / 230) < 1e-12
           and d["bars"] == 4, str(d))
    expect("delta_guard_bounds",
           not delta_estimate(d_bars, 2, 3)["ok"])

    # ---- TimeCycles -------------------------------------------------------
    tc = [Bar(1740960000 + 3600, 102, 98, 100, 100, 10),
          Bar(1740960000 + 3900, 101, 99, 100, 100, 30),
          Bar(1740960000 + 5 * 3600, 104, 98, 102, 100, 50)]
    buckets = time_cycles_build(tc, 3)
    b1, b5, b2 = buckets[1], buckets[5], buckets[2]
    expect("timecycles_hour_means",
           b1["samples"] == 2 and b1["mean_range"] == 3.0
           and b1["mean_tick_volume"] == 20.0
           and b5["samples"] == 1 and b5["mean_range"] == 6.0
           and b5["mean_tick_volume"] == 50.0, str(b1))
    expect("timecycles_empty_hour",
           b2["samples"] == 0 and time_cycles_get(buckets, 2) is None
           and time_cycles_get(buckets, 1) is not None
           and time_cycles_get(buckets, 24) is None)

    # ---- Nodes ------------------------------------------------------------
    n_bars = [B(100, 101, 99, 100, tv=10),
              B(100, 102, 98, 100, tv=10),
              B(100, 103, 97, 100, tv=10)]
    # typical price 100 in all bars; lo=97 hi=103 bins=4 -> bin 2,
    # poc = 97 + 2.5*1.5 = 100.75; only bin 2 non-empty -> hvn == lvn == poc
    nd = nodes_build(n_bars, 3, 4)
    expect("nodes_single_bin_exact",
           nd["ok"] and nd["poc_bin"] == 2
           and abs(nd["poc"] - 100.75) < 1e-12
           and nd["hvn"] == nd["poc"] and nd["lvn"] == nd["poc"], str(nd))
    expect("nodes_guard", not nodes_build(n_bars, 3, 1)["ok"])
    # Phase 8 hardening: distinct bin masses so hvn != lvn is observable
    # (the single-bin fixture above cannot detect an hvn/lvn mix-up).
    # typs 100/100/101 with lo=99 hi=103 bins=4 -> bin1 mass 20, bin2 10 ->
    # poc = hvn = 99+1.5 = 100.5, lvn = 99+2.5 = 101.5
    d_bars = [B(100, 101, 99, 100, tv=10),
              B(100, 101, 99, 100, tv=10),
              B(100, 103, 100, 100, tv=10)]
    nd2 = nodes_build(d_bars, 3, 4)
    expect("nodes_hvn_lvn_diverge",
           nd2["ok"] and nd2["poc_bin"] == 1
           and abs(nd2["poc"] - 100.5) < 1e-12
           and nd2["hvn"] == nd2["poc"]
           and abs(nd2["lvn"] - 101.5) < 1e-12
           and nd2["hvn"] != nd2["lvn"], str(nd2))
    # Phase 11: clamp edge - a flat top bar whose typical price == hi maps to
    # bin `bins` BEFORE clamping; without the clamp this indexes out of range
    # (Python: IndexError; MQL5: silent out-of-bounds write).
    # typs 100 (tv10) / 103 (tv30), lo=99 hi=103 bins=4 -> bin1 vs bin 4->3.
    cl_bars = [B(100, 101, 99, 100, tv=10),
               B(103, 103, 103, 103, tv=30)]
    nd3 = nodes_build(cl_bars, 2, 4)
    expect("nodes_clamp_at_high",
           nd3["ok"] and nd3["poc_bin"] == 3
           and abs(nd3["poc"] - 102.5) < 1e-12, str(nd3))

    # ---- MO ----------------------------------------------------------------
    single_day = [Bar(1740960000 + i * 300, 101, 99, 100, 100)
                  for i in range(5)]
    m = mo_get(single_day, 5)
    expect("mo_not_ready_single_day", not m["ok"] and not m["ready"],
           str(m))
    two_day = single_day + [
        Bar(1740960000 + 86400, 1001, 998, 1000, 999),
        Bar(1740960000 + 86400 + 300, 1003, 1001, 1002, 1000)]
    m = mo_get(two_day, 7)
    expect("mo_midnight_open_two_day",
           m["ok"] and m["midnight_open"] == 999.0
           and m["midnight_time"] == 1740960000 + 86400
           and m["distance"] == 3.0, str(m))

    # ---- Context ----------------------------------------------------------
    cx = [Bar(1740960000 + 2 * 3600, 101, 99, 100, 100, 10),
          Bar(1740960000 + 3 * 3600, 103, 101, 102, 100, 30)]
    c = context_evaluate(cx, 2, cx[0].time, 2, 4)
    # avwap = (100*10 + 102*30) / 40 = 101.5; last hour 3 in [2,4)
    expect("context_avwap_and_killzone",
           c["ok"] and c["kill_zone"] and c["server_hour"] == 3
           and c["avwap_ready"] and abs(c["avwap"] - 101.5) < 1e-12,
           str(c))
    c = context_evaluate(cx, 2, cx[0].time, 5, 12)
    expect("context_outside_window",
           c["ok"] and not c["kill_zone"], str(c))
    expect("context_guard", not context_evaluate(cx, 0, 0, 2, 4)["ok"])

    # ---- SmcX --------------------------------------------------------------
    sx = [B(100, 103, 100, 101), B(102, 106, 101, 101), B(101, 104, 100, 103)]
    # n=3 atr=2: return=(103-101)/2=1; last range 4 -> loc=0.75 body=0.5;
    # prior ranges [3,5], current 4 -> percentile 1/2 = 0.5
    f = smcx_extract(sx, 3, 2.0)
    expect("smcx_features_exact",
           f["ok"] and f["return_atr"] == 1.0
           and f["close_location"] == 0.75 and f["body_ratio"] == 0.5
           and f["range_percentile"] == 0.5, str(f))
    expect("smcx_guard", not smcx_extract(sx, 3, 0.0)["ok"])

    # ---- Confluence --------------------------------------------------------
    cf = confluence_evaluate([BULL, BEAR, NEUTRAL], [2, 1, 4])
    # score = (1*2 + -1*1)/3 = 1/3 -> BULL, available 2, aligned 1
    expect("confluence_weighted_vote",
           cf["ok"] and abs(cf["score"] - 1 / 3) < 1e-12
           and cf["bias"] == BULL and cf["available"] == 2
           and cf["aligned"] == 1, str(cf))
    cf = confluence_evaluate([BULL, BEAR], [1, 1])
    expect("confluence_tie_neutral",
           cf["ok"] and cf["score"] == 0.0 and cf["bias"] == NEUTRAL
           and cf["aligned"] == 0, str(cf))
    expect("confluence_all_neutral_guard",
           not confluence_evaluate([NEUTRAL], [1])["ok"])

    # ---- Narrative ---------------------------------------------------------
    expect("narrative_full_bull",
           narrative_build(BULL, EVENT_BOS, True, False, True)
           == "Bullish context; structure BOS; liquidity event"
              "; expansion regime")
    expect("narrative_neutral_near_zone",
           narrative_build(NEUTRAL, EVENT_NONE, False, True, False)
           == "Neutral context; price near active zone"
              "; no confirmed expansion")

    # ---- Fund ----------------------------------------------------------------
    fresh = {"asof": 1000, "cot_net": 5.0, "open_interest": 110.0,
             "cot_available": True, "oi_available": True}
    prev = {"asof": 900, "cot_net": 0.0, "open_interest": 100.0,
            "cot_available": True, "oi_available": True}
    fu = fund_evaluate(fresh, prev, 1100, 500)
    expect("fund_fresh_clamp_and_oi",
           fu["ok"] and fu["normalized_cot"] == 1.0
           and abs(fu["oi_change"] - 0.1) < 1e-12 and not fu["stale"],
           str(fu))
    fu = fund_evaluate(fresh, prev, 9999, 500)
    expect("fund_stale_rejected", not fu["ok"] and fu["stale"], str(fu))
    none_f = {"asof": 0, "cot_net": 0.0, "open_interest": 0.0,
              "cot_available": False, "oi_available": False}
    expect("fund_no_data_guard", not fund_evaluate(none_f, prev, 1, 0)["ok"])

    # ---- Strong --------------------------------------------------------------
    expect("strong_clamped_full",
           abs(strong_score(3.0, 0, True) - 1.0) < 1e-12
           and abs(strong_score(6.0, 0, True) - 1.0) < 1e-12)
    expect("strong_retest_penalty",
           abs(strong_score(0.0, 1, True) - 0.125) < 1e-12
           and abs(strong_score(0.0, 1, False) - 0.1) < 1e-12)
    expect("strong_threshold",
           not strong_is_strong(0.125, 0.5)
           and strong_is_strong(1.0, 0.5))

    # ---- VolumeProfile ---------------------------------------------------------
    vp = volume_profile_build(n_bars, 3, 4, 0.7)
    # total=30, all mass in bin 2, target 21 <= covered 30 -> no expansion:
    # poc = 100.75, VAL = 97+2*1.5 = 100.0, VAH = 97+3*1.5 = 101.5
    expect("volume_profile_exact_value_area",
           vp["ok"] and abs(vp["poc"] - 100.75) < 1e-12
           and abs(vp["value_area_low"] - 100.0) < 1e-12
           and abs(vp["value_area_high"] - 101.5) < 1e-12
           and vp["total_volume"] == 30.0, str(vp))
    expect("volume_profile_guard",
           not volume_profile_build(n_bars, 3, 4, 1.5)["ok"])

    # ---- Tree ------------------------------------------------------------------
    expect("tree_bull_strong",
           tree_decide(BULL, BULL, NEUTRAL, True) == (BULL, 4))
    expect("tree_bull_threshold",
           tree_decide(BULL, NEUTRAL, NEUTRAL, False) == (BULL, 2)
           and tree_decide(BULL, NEUTRAL, NEUTRAL, True) == (BULL, 3))
    expect("tree_neutral_tie",
           tree_decide(BULL, BEAR, BEAR, False) == (NEUTRAL, 0)
           and tree_decide(NEUTRAL, BEAR, NEUTRAL, False) == (NEUTRAL, -1))
    expect("tree_bear",
           tree_decide(BEAR, BEAR, NEUTRAL, False) == (BEAR, -3))
    return rows


class Integrity:
    """Port of CQSMCIntegrity (QSMC_Buffer.mqh), including the audit L-2
    hardening: the non-overlap branch now (a) checks cross-boundary period-grid
    continuity and (b) runs the gap heuristic over the whole unseen window.
    Hash parity with MQL5 is internal-only (compared within one language);
    the harness Bar has no volume/spread slots, so those fields are omitted
    from the hash - behaviourally irrelevant for reset decisions."""

    def __init__(self):
        self.capacity = 96
        self.tail = []
        self.last_time = 0
        self.ready = False

    def reset(self):
        self.tail = []
        self.last_time = 0
        self.ready = False

    @staticmethod
    def _hash_bar(b):
        h = 1469598103934665603

        def mix(v):
            nonlocal h
            h = ((h ^ (v & 0xFFFFFFFFFFFFFFFF)) * 1099511628211) \
                & 0xFFFFFFFFFFFFFFFF

        mix(int(b.time))
        for x in (b.open, b.high, b.low, b.close):
            mix(int(round(x * 100000000)))
        mix(int(b.tick_volume))
        return h

    def observe(self, bars, expected_period_seconds=0):
        """Returns reset_required (MQL5 out-param); n<1 -> False (MQL5 also
        returns false). State updates mirror Observe exactly."""
        n = len(bars)
        if n < 1:
            return False
        reset_required = False
        new_from = max(0, n - self.capacity)
        if self.ready:
            new_last = bars[n - 1].time
            if new_last < self.last_time:
                reset_required = True
            overlap_start = max(self.tail[0].time, bars[new_from].time)
            overlap_end = min(self.last_time, bars[n - 1].time)
            if overlap_start <= overlap_end:
                old_i, new_i = 0, new_from
                while old_i < len(self.tail) and \
                        self.tail[old_i].time < overlap_start:
                    old_i += 1
                while new_i < n and bars[new_i].time < overlap_start:
                    new_i += 1
                while (old_i < len(self.tail) and new_i < n
                       and self.tail[old_i].time <= overlap_end
                       and bars[new_i].time <= overlap_end
                       and not reset_required):
                    if self.tail[old_i].time != bars[new_i].time:
                        reset_required = True
                    elif self._hash_bar(self.tail[old_i]) != \
                            self._hash_bar(bars[new_i]):
                        reset_required = True
                    old_i += 1
                    new_i += 1
                if (not reset_required and
                        ((old_i < len(self.tail)
                          and self.tail[old_i].time <= overlap_end)
                         or (new_i < n and bars[new_i].time <= overlap_end))):
                    reset_required = True
            if not reset_required and new_last > self.last_time:
                prev = -1
                for j in range(n - 1, new_from - 1, -1):
                    if bars[j].time <= self.last_time:
                        prev = j
                        break
                sec = expected_period_seconds
                if prev >= 0:
                    for j in range(prev + 1, n):
                        dt = bars[j].time - bars[j - 1].time
                        if (sec > 0 and dt > sec * 3 // 2 and dt <= 21600
                                and day_start(bars[j].time)
                                == day_start(bars[j - 1].time)):
                            reset_required = True
                            break
                else:
                    # L-2: old endpoint outside the new bounded tail. Was
                    # silent (replacement undetectable). Grid continuity across
                    # the boundary + gap heuristic over the unseen window.
                    # Grid-aligned forward advancement stays silent (Rolling96
                    # contract); fully grid-aligned replacement remains
                    # observationally equivalent to advancement - documented
                    # residual (see QSMC_Buffer.mqh).
                    dtc = bars[0].time - self.last_time
                    if sec > 0 and dtc % sec != 0:
                        reset_required = True
                    if not reset_required:
                        for j in range(1, n):
                            dt = bars[j].time - bars[j - 1].time
                            if (sec > 0 and dt > sec * 3 // 2 and dt <= 21600
                                    and day_start(bars[j].time)
                                    == day_start(bars[j - 1].time)):
                                reset_required = True
                                break
        if reset_required:
            self.reset()
        frm = max(0, n - self.capacity)
        self.tail = list(bars[frm:])
        self.last_time = bars[n - 1].time
        self.ready = True
        return reset_required


def scen_integrity_l2():
    """Phase 9 (audit L-2): executed coverage of CQSMCIntegrity including the
    non-overlap branch. MQL5 twins: Test_IntegrityCases (3 appended cases) and
    Test_IntegrityRolling96 (contract: aligned slide stays silent)."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [l2-fail] {label}: {detail}")

    T0 = 1740960000  # server midnight anchor

    def st(t, c):
        return Bar(t, c + 1, c - 1, c, c, tick_volume=10)

    # --- MQL5 Test_IntegrityCases parity -----------------------------------
    a = [st(T0 + 36000 + i * 60, 10 + i) for i in range(3)]
    q = Integrity()
    q.observe(a, 60)
    expect("repeated_unchanged", not q.observe(a, 60))
    b = a + [st(T0 + 36000 + 3 * 60, 13)]
    expect("new_closed_bar", not q.observe(b, 60))
    b2 = list(b)
    b2[0] = st(b2[0].time, 8)  # retained-history edit
    expect("old_edit_detected", q.observe(b2, 60))
    q.reset()
    q.observe(b2, 60)
    expect("rewind_detected",
           q.observe([b2[0], b2[1]], 60))  # new_last goes backwards
    q.reset()
    fri = T0 + 4 * 86400 + 16 * 3600          # Friday 16:00
    mon = fri + 3 * 86400 + 17 * 3600          # Monday 09:00, dt > 6h
    q.observe([st(fri, 1)], 60)
    expect("weekend_closure_accepted", not q.observe([st(fri, 1), st(mon, 2)], 60))
    q.reset()
    t = T0 + 36000                             # 10:00, same day
    q.observe([st(t, 1)], 60)
    expect("missing_intraday_detected", q.observe([st(t, 1), st(t + 300, 2)], 60))
    # --- Phase 9: the L-2 non-overlap branch -------------------------------
    # (a) grid break across the boundary: jump of 90s on a 60s grid.
    #     Pre-L-2 this was silent (the audit's undetectable replacement).
    q.reset()
    q.observe([st(T0, 1)], 60)
    win = [st(T0 + 90 + i * 60, 5 + i) for i in range(3)]
    expect("l2_nonoverlap_grid_break", q.observe(win, 60), str([x.time for x in win]))
    # (b) grid-aligned forward slide (Rolling96 contract): MUST stay silent.
    q.reset()
    old5 = [st(T0 + i * 60, i) for i in range(5)]
    q.observe(old5, 60)
    slide = [st(T0 + (105 + i) * 60, i) for i in range(120)]
    expect("l2_aligned_slide_silent", not q.observe(slide, 60))
    # (c) hole inside the never-before-seen window: same-day 600s gap.
    q.reset()
    q.observe([st(T0, 1)], 60)
    hole = [st(T0 + 60, 2), st(T0 + 120, 3), st(T0 + 720, 4), st(T0 + 780, 5)]
    expect("l2_unseen_window_hole", q.observe(hole, 60))
    return rows


def scen_l4_server_day():
    """Phase 9 (audit L-4): server-day boundary under a fractional-hour server
    offset flavour - the timestamps' own %86400 governs grouping. A UTC-aligned
    boundary (split at %86400==19800 for +5:30) would group the day2 00:10 bar
    with day1 and produce pdh=115. MQL5 twin: Test_DayBoundary.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [l4-fail] {label}: {detail}")

    D = 1740960000  # server midnight in the server clock
    bars = [
        Bar(D + 36000, 113, 98, 101, 100, tick_volume=10),        # day1 10:00
        Bar(D + 85800, 112, 99, 100, 100, tick_volume=10),        # day1 23:50
        Bar(D + 86400 + 600, 115, 101, 104, 102, tick_volume=10),  # day2 00:10
        Bar(D + 86400 + 19680, 106, 103, 105, 104, tick_volume=10),  # 05:28
        Bar(D + 86400 + 19980, 107, 104, 106, 105, tick_volume=10),  # 05:33
    ]
    expect("helper_day_start", day_start(D + 86400 + 600) == D + 86400)
    expect("helper_server_hour", server_hour(D + 86400 + 19980) == 5)
    # prior-day scan splits exactly at server midnight. pdh=113 requires the
    # 10:00 and 23:50 bars of the SAME server day to group - a 12h boundary
    # (mutation) or a UTC-aligned boundary (+5:30, split at %86400==19800)
    # splits them and yields 112 / misgrouped sentinels instead.
    s = session_build(bars, True)
    expect("pdh_pdl_server_boundary",
           s["prior_day_ready"] and s["pdh"] == 113.0 and s["pdl"] == 98.0,
           str(s))
    # session windows over day2 hours 0/5/5: asia only; day1 bar excluded
    expect("session_asia_only",
           s["asia_ready"] and s["asia_high"] == 115.0
           and s["asia_low"] == 101.0 and not s["london_ready"]
           and not s["ny_ready"], str(s))
    # MO: first bar at/after server midnight
    m = mo_get(bars, 5)
    expect("mo_server_midnight",
           m["ready"] and m["midnight_time"] == D + 86400 + 600
           and m["midnight_open"] == 102.0 and m["distance"] == 4.0, str(m))
    # context anchored at server day start: day1 bar excluded from avwap.
    # typs day2: 320/3, 314/3, 317/3 -> sum*10/30 = 317/3
    c = context_evaluate(bars, 5, day_start(bars[-1].time), 7, 10)
    expect("context_avwap_excludes_yesterday",
           c["ok"] and c["server_hour"] == 5 and not c["kill_zone"]
           and abs(c["avwap"] - 317.0 / 3.0) < 1e-12, str(c))
    return rows


# Phase 6 registration
ENGINE_SCENARIOS.append(
    ("V170 subsystems: auction/wyckoff/delta/nodes/profile/tree (Phase 6)",
     scen_v170_subsystems))


def scen_v170_composite():
    """Phase 7: QSMC_V170::Evaluate composite wiring, end to end. A 20-step
    staircase (one day, hours 8-9) makes every subsystem value hand-computable
    from the source formulas; MQL5 twin: Test_V170Evaluate.mq5."""
    rows = []

    def expect(label, cond, detail=""):
        rows.append((label, bool(cond)))
        if not cond:
            print(f"    [v170c-fail] {label}: {detail}")

    t0 = 1740960000  # midnight-aligned day
    bars = [Bar(t0 + 8 * 3600 + i * 300, 101 + i, 99 + i, 100.5 + i,
                100 + i, tick_volume=10) for i in range(20)]

    # Guard: n=19 < max(atr_period+2, 20) -> {"valid": False}
    o = v170_evaluate(bars[:19], [], 14, BULL, BULL, NEUTRAL)
    expect("guard_n_19_invalid", o == {"valid": False}, str(o))

    o = v170_evaluate(bars, [], 14, BULL, BULL, NEUTRAL)
    expect("valid_snapshot", o["valid"] is True)
    # sessions: no prior day -> sentinels + flag; hours 8-9 -> london only
    s = o["sessions"]
    expect("sessions_no_prior_day_sentinels",
           s["prior_day_ready"] is False and s["pdh"] == -math.inf
           and s["pdl"] == math.inf, str(s))
    expect("sessions_london_only_high_low",
           s["london_ready"] and s["london_high"] == 120.0
           and s["london_low"] == 99.0 and not s["asia_ready"]
           and not s["ny_ready"], str(s))
    # regime: n=20 <= baseline 32 -> UNKNOWN, ratio 0
    expect("regime_unknown_small_n",
           o["regime"] == 0 and o["regime_ratio"] == 0.0,
           str((o["regime"], o["regime_ratio"])))
    # auction: n == window -> guard -> UNKNOWN, range_atr 0
    expect("auction_guard_n_eq_window",
           o["auction"] == 0 and o["auction_range_atr"] == 0.0,
           str((o["auction"], o["auction_range_atr"])))
    # wyckoff: window 40 > n -> guard -> UNKNOWN
    expect("wyckoff_guard_window_40",
           o["wyckoff"]["phase"] == 0 and o["wyckoff"]["range_position"] == 0.0,
           str(o["wyckoff"]))
    # delta: sf = 2*(c-l)/rng - 1 = 0.5 -> +5/bar -> 100; body 0.5 >
    # rng*0.2 = 0.4 -> nothing qualifies as absorbed -> score 0
    d = o["delta"]
    expect("delta_staircase_values",
           d["ok"] and d["estimated_delta"] == 100.0
           and d["cumulative_delta"] == 100.0
           and d["absorption_score"] == 0.0 and d["bars"] == 20, str(d))
    # smt: no peer -> zeroed fields (MQL5 else-branch)
    sm = o["smt"]
    expect("smt_no_peer_zeroed",
           not sm["available"] and not sm["bullish_divergence"]
           and not sm["bearish_divergence"] and sm["event_time"] == 0
           and sm["primary_change"] == 0.0, str(sm))
    # hours: bars 0-11 -> hour 8, bars 12-19 -> hour 9; range 2, tv 10
    h8, h9 = o["hours"][8], o["hours"][9]
    expect("hours_two_buckets",
           h8["samples"] == 12 and h8["mean_range"] == 2.0
           and h8["mean_tick_volume"] == 10.0 and h9["samples"] == 8
           and h9["mean_range"] == 2.0 and h9["mean_tick_volume"] == 10.0,
           str((h8, h9)))
    # nodes: lo=99 hi=120; typ(i)=(300.5+3i)/3; bin0 = floor(1.778)=1 ->
    # poc = 99 + 1.5*21/32 = 99.984375; all masses 10 -> first max AND
    # first min are bin 1 -> hvn == lvn == poc
    nd = o["nodes"]
    expect("nodes_poc_hvn_lvn",
           nd["poc_bin"] == 1 and abs(nd["poc"] - 99.984375) < 1e-12
           and nd["hvn"] == nd["poc"] and nd["lvn"] == nd["poc"], str(nd))
    vp = o["volume_profile"]
    expect("profile_valid_same_poc",
           vp["ok"] and abs(vp["poc"] - 99.984375) < 1e-12, str(vp))
    # decision: Assemble(structure=BULL, liquidity=NEUTRAL, zones=BULL,
    # htf=NEUTRAL) -> 2*1+0+1+0 = 3 -> +1
    expect("decision_assembled", o["decision"] == 1, str(o["decision"]))
    # midnight: one day only -> not ready
    expect("midnight_not_ready_single_day",
           not o["midnight"]["ready"], str(o["midnight"]))
    # context: last bar hour 9 in [7,10); avwap anchored at day start over
    # typical prices = sum(typ*10)/200 = 329/3
    cx = o["context"]
    expect("context_killzone_hour9_avwap",
           cx["kill_zone"] and cx["server_hour"] == 9
           and abs(cx["avwap"] - 329.0 / 3.0) < 1e-12, str(cx))
    # features: return is SINGLE-BAR (c19-c18)/2 = 0.5; (119.5-118)/2 = 0.75;
    # body 0.5/2 = 0.25; percentile = share of prior ranges <= current
    # (all equal -> 1.0)
    f = o["features"]
    expect("features_staircase_values",
           abs(f["return_atr"] - 0.5) < 1e-12
           and abs(f["close_location"] - 0.75) < 1e-12
           and abs(f["body_ratio"] - 0.25) < 1e-12
           and f["range_percentile"] == 1.0, str(f))
    # confluence: NEUTRAL skipped in the denominator -> (2+1)/(2+1) = 1.0
    cf = o["confluence"]
    expect("confluence_full_bull",
           cf["ok"] and cf["score"] == 1.0 and cf["bias"] == BULL
           and cf["available"] == 2 and cf["aligned"] == 2, str(cf))
    # tree: 2+1+0 = 3, not expanding -> BULL
    expect("tree_bull_score_3",
           o["tree_bias"] == BULL, str(o["tree_bias"]))
    # strength: d = 0.5/3 -> 0.75*(1/6) + 0.25*1 = 0.375
    expect("strength_partial_0375", abs(o["strength"] - 0.375) < 1e-12,
           str(o["strength"]))
    expect("narrative_exact",
           o["narrative"] == "Bullish context; no confirmed expansion",
           str(o["narrative"]))
    # With an identical peer: SMT available, no divergence, equal changes
    o2 = v170_evaluate(bars, list(bars), 14, BULL, BULL, NEUTRAL)
    sm2 = o2["smt"]
    expect("smt_peer_identical_no_divergence",
           sm2["available"] and not sm2["bullish_divergence"]
           and not sm2["bearish_divergence"]
           and sm2["primary_change"] == sm2["peer_change"], str(sm2))
    return rows


# Phase 7 registration
ENGINE_SCENARIOS.append(
    ("V170 composite evaluate end-to-end (Phase 7)", scen_v170_composite))

# Phase 9 registration (audit L-2 / L-4, user-ordered implementation)
ENGINE_SCENARIOS.append(
    ("Integrity non-overlap detection (L-2, Phase 9)", scen_integrity_l2))
ENGINE_SCENARIOS.append(
    ("Server-day boundary under fractional offset (L-4, Phase 9)",
     scen_l4_server_day))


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

    # Phase 1.3: engine scenarios run against the extracted pipeline port
    # (the MQL5 code is NEW-logic only, so no OLD/NEW split here).
    eng_pass = eng_fail = 0
    for name, fn in ENGINE_SCENARIOS:
        print(f"\n--- {name} ---")
        for label, ok in fn():
            eng_pass += 1 if ok else 0
            eng_fail += 0 if ok else 1
            print(f"  {label:<54} {'PASS' if ok else 'FAIL'}")
    print("\n" + "=" * 78)
    print(f"ENGINE TOTALS: {eng_pass} pass / {eng_fail} fail")
    print("=" * 78)
    return 0 if totals["new_fail"] == 0 and eng_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
