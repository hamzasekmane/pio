#!/usr/bin/env python3
"""Preregistered analytical zone reaction measurement; NOT trading profitability.
Input CSVs are broker bid bars and contemporaneously exported observations.
No model fitting and no threshold search. See docs/QSMC_RESEARCH_PROTOCOL.md.
"""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path


@dataclass(frozen=True)
class Bar:
    time: int
    open: float
    high: float
    low: float
    close: float
    spread: float


@dataclass(frozen=True)
class Observation:
    id: str
    symbol: str
    period_seconds: int
    available_at: int
    direction: int
    low: float
    high: float
    invalidation: float
    session: str = 'unspecified'
    regime: str = 'unspecified'


def validate(bars, observations, point, horizon, reaction):
    if not math.isfinite(point) or point <= 0 or horizon < 2 or not math.isfinite(reaction) or reaction <= 0:
        raise ValueError('positive finite point/reaction and horizon >=2 required')
    prior = 0
    for b in bars:
        if b.time <= prior or not all(math.isfinite(v) for v in (b.open, b.high, b.low, b.close, b.spread)):
            raise ValueError('nonfinite or nonchronological bars')
        if b.spread < 0 or b.low > min(b.open, b.close) or b.high < max(b.open, b.close) or b.low > b.high:
            raise ValueError('invalid OHLC/spread')
        if not all(math.isfinite(x) for x in (b.high - b.low, b.high + b.spread * point, b.low + b.spread * point)):
            raise ValueError('unrepresentable quote arithmetic')
        prior = b.time
    ids = set()
    keys = {(o.symbol, o.period_seconds) for o in observations}
    if len(keys) > 1:
        raise ValueError('one symbol/timeframe per bar file; do not pool incompatible markets')
    for o in observations:
        key = (o.symbol, o.period_seconds, o.id)
        if not o.id or not o.symbol or key in ids or o.available_at <= 0 or o.period_seconds <= 0 or o.direction not in (-1, 1):
            raise ValueError('duplicate identity or invalid observation metadata')
        ids.add(key)
        if not all(math.isfinite(x) for x in (o.low, o.high, o.invalidation, o.high-o.low)) or o.low >= o.high:
            raise ValueError('invalid zone geometry')
        if o.direction == 1 and o.invalidation > o.low or o.direction == -1 and o.invalidation < o.high:
            raise ValueError('invalidation must be outside the adverse zone edge')


def measure(bars, o, horizon, point, reaction):
    """Validate first with validate(); future labels never feed detection/Engine."""
    forward = [b for b in bars if b.time >= o.available_at][:horizon]
    base = dict(id=o.id, symbol=o.symbol, period_seconds=o.period_seconds, available_at=o.available_at,
                session=o.session, regime=o.regime, direction=o.direction)
    if len(forward) != horizon:
        return dict(base, status='censored', label_end=forward[-1].time + o.period_seconds if forward else o.available_at)
    # Missing history within a measurement window is not a quiet market bar.
    if any(b.time - a.time != o.period_seconds for a, b in zip(forward, forward[1:])) or forward[0].time != o.available_at:
        return dict(base, status='gapped', label_end=forward[-1].time + o.period_seconds)
    end = forward[-1].time + o.period_seconds
    anchor = o.high if o.direction == 1 else o.low
    contact = None
    mfe = mae = 0.0
    reaction_time = None
    invalidated = False
    for i, b in enumerate(forward):
        shift = b.spread * point if o.direction == 1 else 0
        touch = b.low + shift <= o.high and b.high + shift >= o.low
        invalid = b.low <= o.invalidation if o.direction == 1 else b.high + b.spread*point >= o.invalidation
        if contact is None:
            if touch:
                contact = i
            if invalid:
                invalidated = True
                if contact is not None:
                    mae = max(0.0, anchor-o.invalidation if o.direction == 1 else o.invalidation-anchor)
                break
            continue  # Unknown contact-bar path: exclude its excursion.
        if invalid:
            invalidated = True
            mae = max(mae, anchor-o.invalidation if o.direction == 1 else o.invalidation-anchor)
            break  # Conservative same-bar precedence; no impossible post-invalidation reaction.
        if o.direction == 1:
            favorable, adverse = b.high-anchor, anchor-b.low
        else:
            favorable, adverse = anchor-(b.low+b.spread*point), b.high+b.spread*point-anchor
        if not math.isfinite(favorable) or not math.isfinite(adverse):
            raise ValueError('unrepresentable excursion')
        mfe, mae = max(mfe, favorable), max(mae, adverse)
        if reaction_time is None and favorable >= reaction:
            reaction_time = b.time
    status = 'invalidated' if invalidated and reaction_time is None else 'reaction' if reaction_time is not None else 'no_contact' if contact is None else 'no_reaction'
    return dict(base, status=status, label_end=end, contact_at=forward[contact].time if contact is not None else None,
                reaction_at=reaction_time, time_to_reaction_seconds=reaction_time-forward[contact].time if reaction_time is not None else None,
                mfe=mfe, mae=mae, invalidated=invalidated)


def wilson(successes, total):
    if not isinstance(successes,int) or not isinstance(total,int) or not 0 <= successes <= total:
        raise ValueError('integer counts 0 <= successes <= total required')
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    denom = 1 + z*z/total
    center = (p + z*z/(2*total))/denom
    width = z*math.sqrt(p*(1-p)/total + z*z/(4*total*total))/denom
    return [max(0.0, center-width), min(1.0, center+width)]


def summarize(rows):
    complete = [r for r in rows if r['status'] not in ('censored', 'gapped', 'overlap_excluded', 'split_purged')]
    contacts = [r for r in complete if r.get('contact_at') is not None]
    hits = sum(r['status'] == 'reaction' for r in contacts)
    return dict(observations=len(rows), complete=len(complete), contacts=len(contacts), reactions=hits,
                contacted_nonreactions=len(contacts)-hits, invalidations=sum(r.get('invalidated',False) for r in complete),
                mean_time_to_reaction_seconds=sum(r['time_to_reaction_seconds'] for r in contacts if r['reaction_at'] is not None)/hits if hits else None,
                statuses={s: sum(r['status'] == s for r in rows) for s in sorted({r['status'] for r in rows})},
                conditional_reaction_fraction=hits/len(contacts) if contacts else None,
                descriptive_wilson95=wilson(hits, len(contacts)),
                mean_mfe=sum(r['mfe'] for r in contacts)/len(contacts) if contacts else None,
                mean_mae=sum(r['mae'] for r in contacts)/len(contacts) if contacts else None)


def evaluate(bars, observations, point, horizon, reaction):
    validate(bars, observations, point, horizon, reaction)
    ordered = sorted(observations, key=lambda o: (o.available_at, o.id))
    # Split times use event availability ONLY, never outcomes. Fixed 60/20/20.
    boundaries = [ordered[int(len(ordered)*fraction)].available_at for fraction in (.6, .8)] if ordered else []
    rows = []
    busy_until = 0
    for o in ordered:
        r = measure(bars, o, horizon, point, reaction)
        if o.available_at < busy_until:
            r['status'] = 'overlap_excluded'
        else:
            busy_until = r['label_end']
            if any(o.available_at < boundary < r['label_end'] for boundary in boundaries):
                r['status'] = 'split_purged'
        r['partition'] = 'train' if not boundaries or o.available_at < boundaries[0] else 'validation' if o.available_at < boundaries[1] else 'test'
        rows.append(r)
    groups = {}
    for axis in ('partition', 'session', 'regime', 'direction'):
        groups[axis] = {str(value): summarize([r for r in rows if r[axis] == value]) for value in sorted({r[axis] for r in rows})}
    return dict(scope='Analytical reaction labels, NOT executable profitability or calibrated probabilities',
                parameters=dict(point=point, horizon=horizon, reaction_distance=reaction),
                summary=summarize(rows), groups=groups, observations=rows,
                limitations=['No tick-path/fill proof; spread approximation only',
                             'Wilson intervals descriptive; independence/stationarity not established',
                             'No calibrated confidence, profitability, missed-opportunity or trigger-lead-time estimate',
                             'Fixed chronological 60/20/20 partitions; no threshold optimization'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bars', type=Path, required=True)
    parser.add_argument('--observations', type=Path, required=True)
    parser.add_argument('--point', type=float, required=True)
    parser.add_argument('--horizon', type=int, required=True)
    parser.add_argument('--reaction', type=float, required=True, help='Preregistered quote-price distance')
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    with args.bars.open(newline='',encoding='utf-8-sig') as f:
        bars=[Bar(int(r['time']),*(float(r[k]) for k in ('open','high','low','close','spread'))) for r in csv.DictReader(f)]
    with args.observations.open(newline='',encoding='utf-8-sig') as f:
        obs=[Observation(r['id'],r['symbol'],int(r['period_seconds']),int(r['available_at']),int(r['direction']),
                         *(float(r[k]) for k in ('low','high','invalidation')),r.get('session','unspecified'),r.get('regime','unspecified')) for r in csv.DictReader(f)]
    result=evaluate(bars, obs, args.point, args.horizon, args.reaction)
    result['input_sha256']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.bars,args.observations)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # JSON disallows NaN/Infinity; fail rather than produce unverifiable statistics.
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(result['summary'], indent=2, allow_nan=False))


if __name__=='__main__':main()
