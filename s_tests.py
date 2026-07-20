"""
s_tests.py — executes the structural hypotheses EXACTLY as frozen in REGISTRY.json.

Specs were pre-registered before this file was written (Hydra law). Each test implements its
registered prediction and kill criteria; nothing is tuned here. Output: RESULTS.md + console.

Run:  python Hydra/structural/s_tests.py
"""
from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = HERE / "data"
SPLIT = date(2025, 1, 1)

IDX = {
    "nas100": ("Hydra/data/usatechidxusd-m15-bid-2022-01-01-2026-07-01.csv", "America/New_York"),
    "us30":   ("Hydra/data/usa30idxusd-m15-bid-2022-01-01-2026-07-01.csv",   "America/New_York"),
    "sp500":  ("Hydra/data/usa500idxusd-m15-bid-2022-01-01-2026-07-01.csv",  "America/New_York"),
    "dax":    ("Hydra/data/deuidxeur-m15-bid-2022-01-01-2026-07-01.csv",     "Europe/Berlin"),
}

FOMC = [d for d in """2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21
2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20
2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18
2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17
2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17""".split()]
FOMC = [date.fromisoformat(x) for x in FOMC]


# ---------------------------------------------------------------- shared loaders
def m15(name: str) -> pd.DataFrame:
    path, tz = IDX[name]
    m = pd.read_csv(ROOT / path)
    m.index = pd.to_datetime(m["timestamp"], unit="ms", utc=True).dt.tz_convert(tz)
    return m


_daily_cache: dict = {}


def daily_closes(name: str) -> pd.Series:
    if name not in _daily_cache:
        m = m15(name)
        tz = IDX[name][1]
        m = m.between_time(*(("09:30", "15:59") if tz == "America/New_York" else ("09:00", "17:29")))
        _daily_cache[name] = m.groupby(m.index.date)["close"].last()
    return _daily_cache[name]


def composite() -> pd.Series:
    """Equal-weight mean of daily returns of the 4 indices (pre-registered composite)."""
    rets = {}
    for k in IDX:
        c = daily_closes(k)
        rets[k] = c.pct_change()
    df = pd.DataFrame(rets)
    comp = df.mean(axis=1, skipna=True)[df.notna().sum(axis=1) >= 2].dropna()
    comp.index = pd.Index([d if isinstance(d, date) else d.date() for d in comp.index])
    return comp


def fred(fname: str) -> pd.Series:
    p = DATA / fname
    if not p.exists():
        return pd.Series(dtype=float)
    df = pd.read_csv(p)
    df.columns = ["d", "v"]
    df = df[df.v != "."]
    return pd.Series(pd.to_numeric(df.v).values,
                     index=[date.fromisoformat(x) for x in df.d])


def cboe_vix() -> pd.Series:
    """Cboe VIX_History.csv: DATE,OPEN,HIGH,LOW,CLOSE with MM/DD/YYYY dates."""
    p = DATA / "vix_cboe.csv"
    if not p.exists():
        return fred("vix.csv")                              # fallback to FRED file if present
    df = pd.read_csv(p)
    return pd.Series(df["CLOSE"].values,
                     index=[date(int(x[6:]), int(x[:2]), int(x[3:5])) for x in df["DATE"]])


def pnorm(t: float) -> float:
    """One-sided p for the predicted direction (t already signed so + supports prediction)."""
    return 0.5 * math.erfc(t / math.sqrt(2))


def diff_test(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """mean(a)-mean(b), t-stat, one-sided p that mean(a)>mean(b)."""
    da = float(a.mean() - b.mean())
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    t = da / se if se > 0 else 0.0
    return da, t, pnorm(t)


def boot_p(stat_fn, n_boot=10000, seed=7) -> float:
    """Bootstrap P(statistic in predicted direction). stat_fn(rng) returns resampled stat."""
    rng = np.random.default_rng(seed)
    hits = sum(1 for _ in range(n_boot) if stat_fn(rng) > 0)
    return hits / n_boot


# ---------------------------------------------------------------- tests
def s001_tom() -> dict:
    comp = composite()
    days = list(comp.index)
    idx_of = {d: i for i, d in enumerate(days)}

    def window_days(shift: int) -> set:
        w = set()
        for i, d in enumerate(days[:-1]):
            if days[i + 1].month != d.month:                 # d = last trading day of month
                for k in range(4):                            # last 1 + first 3
                    j = i + shift + k
                    if 0 <= j < len(days):
                        w.add(days[j])
        return w

    out = {}
    for seg, mask in [("insample", comp.index < SPLIT), ("holdout", comp.index >= SPLIT)]:
        seg_c = comp[mask]
        w = window_days(0)
        a = seg_c[[d in w for d in seg_c.index]].values
        b = seg_c[[d not in w for d in seg_c.index]].values
        d_, t, p = diff_test(a, b)
        out[seg] = {"n_win": len(a), "diff_bp": round(d_ * 1e4, 2), "t": round(t, 2), "p": round(p, 4)}
    # robustness: +/- 1 day shift, in-sample sign
    ins = comp[comp.index < SPLIT]
    signs = []
    for sh in (-1, 1):
        w = window_days(sh)
        a = ins[[d in w for d in ins.index]].values
        b = ins[[d not in w for d in ins.index]].values
        signs.append(a.mean() - b.mean() > 0)
    out["shift_robust"] = all(signs)
    killed = (out["insample"]["diff_bp"] <= 0 or out["holdout"]["diff_bp"] <= 0
              or not out["shift_robust"])
    out["p_primary"] = out["insample"]["p"]
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s002_vix_trend() -> dict:
    vix = cboe_vix()
    if vix.empty:
        return {"verdict": "PENDING (no VIX data)"}
    med = vix.rolling(60).median()
    strat = {}
    for k in IDX:
        c = daily_closes(k)
        c.index = pd.Index([d if isinstance(d, date) else d.date() for d in c.index])
        sma = c.rolling(200).mean()
        sig = np.where(c > sma, 1.0, -1.0)
        r = c.pct_change().shift(-1)                       # next-day return, no lookahead
        strat[k] = pd.Series(sig, index=c.index) * r
    sdf = pd.DataFrame(strat).mean(axis=1).dropna()
    hi_dates = {d for d in vix.index if not np.isnan(med.get(d, np.nan)) and vix[d] > med[d]}
    out = {}
    for seg, mask in [("insample", sdf.index < SPLIT), ("holdout", sdf.index >= SPLIT)]:
        seg_s = sdf[mask]
        a = seg_s[[d in hi_dates for d in seg_s.index]].values      # HIGH regime
        b = seg_s[[d not in hi_dates for d in seg_s.index]].values  # LOW
        if len(a) < 30 or len(b) < 30:
            out[seg] = {"note": "too few"}
            continue
        d_, t, p = diff_test(a, b)
        out[seg] = {"nH": len(a), "nL": len(b), "diff_bp": round(d_ * 1e4, 2),
                    "t": round(t, 2), "p": round(p, 4)}
    killed = out["insample"].get("diff_bp", -1) <= 0 or out["holdout"].get("diff_bp", -1) <= 0
    out["p_primary"] = out["insample"].get("p", 1.0)
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s003_opex() -> dict:
    comp = composite()
    days = pd.Series(comp.index)

    def third_friday(y, mo):
        d = date(y, mo, 15)
        while d.weekday() != 4:
            d += timedelta(days=1)
        return d if d.day >= 15 else d + timedelta(days=7)

    pairs = []
    months = sorted({(d.year, d.month) for d in comp.index})
    for y, mo in months:
        tf = third_friday(y, mo)
        wk_start = tf - timedelta(days=tf.weekday())         # Monday of opex week
        opex = comp[[wk_start <= d <= wk_start + timedelta(days=4) for d in comp.index]]
        post = comp[[wk_start + timedelta(days=7) <= d <= wk_start + timedelta(days=11)
                     for d in comp.index]]
        if len(opex) >= 3 and len(post) >= 3:
            pairs.append((tf, float(post.std(ddof=1) - opex.std(ddof=1))))
    out = {}
    for seg in ("insample", "holdout"):
        v = np.array([x for d, x in pairs if (d < SPLIT) == (seg == "insample")])
        if len(v) < 5:
            out[seg] = {"note": "too few"}
            continue
        t = v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))
        out[seg] = {"n": len(v), "mean_diff_bp": round(v.mean() * 1e4, 2),
                    "t": round(t, 2), "p": round(pnorm(t), 4)}
    killed = (out["insample"].get("mean_diff_bp", -1) <= 0
              or out["holdout"].get("mean_diff_bp", -1) <= 0)
    out["p_primary"] = out["insample"].get("p", 1.0)
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s005_fomc() -> dict:
    m = m15("sp500").between_time("09:30", "15:59")
    close_at = {}
    for (d, t), v in m.groupby([m.index.date, m.index.time])["close"].last().items():
        close_at[(d, str(t)[:5])] = v
    days = sorted({d for d, _ in close_at})
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}

    def window_ret(d):
        p0 = close_at.get((prev.get(d), "14:00")); p1 = close_at.get((d, "13:45"))
        return (p1 / p0 - 1) if p0 and p1 else None

    ev = np.array([r for d in FOMC if (r := window_ret(d)) is not None])
    base = np.array([r for d in days
                     if d.weekday() in (1, 2) and d not in FOMC
                     and (r := window_ret(d)) is not None])
    d_, t, p = diff_test(ev, base)

    def stat(rng):
        return rng.choice(ev, len(ev)).mean() - rng.choice(base, len(base)).mean()
    bp = boot_p(stat)
    # outlier check: drop top-3 events, sign must hold
    top3 = ev[np.argsort(ev)][:-3] if len(ev) > 5 else ev
    out = {"n_fomc": len(ev), "n_base": len(base), "diff_bp": round(d_ * 1e4, 2),
           "t": round(t, 2), "p": round(p, 4), "boot_P": round(bp, 3),
           "sign_wo_top3": bool(top3.mean() - base.mean() > 0)}
    killed = d_ <= 0 or bp < 0.90 or not out["sign_wo_top3"]
    out["p_primary"] = out["p"]
    out["verdict"] = ("KILLED" if killed else "SURVIVES (weak by design, n small)")
    return out


def s007_qend() -> dict:
    comp = composite()
    dgs = fred("dgs10.csv")
    if dgs.empty:
        return {"verdict": "PENDING (no DGS10 data)"}
    bond_r = -dgs.diff() / 100 * 7.0        # duration proxy; Spearman is scale-invariant
    days = list(comp.index)
    qtrs = sorted({(d.year, (d.month - 1) // 3) for d in days})
    pts = []
    for y, q in qtrs:
        qd = [d for d in days if d.year == y and (d.month - 1) // 3 == q]
        if len(qd) < 20:
            continue
        upto, last3 = qd[:-4], qd[-3:]
        eq_qtd = float(np.nansum(comp[comp.index.isin(upto)]))
        bd = [bond_r.get(d, np.nan) for d in upto]
        bd_qtd = float(np.nansum(bd))
        outcome = float(np.nansum(comp[comp.index.isin(last3)]))
        pts.append((eq_qtd - bd_qtd, outcome))
    x = np.array([a for a, b in pts]); y = np.array([b for a, b in pts])
    rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
    rho = float(np.corrcoef(rx, ry)[0, 1])

    def stat(rng):
        i = rng.integers(0, len(x), len(x))
        return -np.corrcoef(pd.Series(x[i]).rank(), pd.Series(y[i]).rank())[0, 1]
    bp = boot_p(stat)
    out = {"n_qtrs": len(pts), "spearman": round(rho, 3), "boot_P_neg": round(bp, 3)}
    killed = rho >= 0 or bp < 0.90
    t = -rho * math.sqrt(max(len(pts) - 2, 1) / max(1e-9, 1 - rho * rho))
    out["p_primary"] = round(pnorm(t), 4)
    out["verdict"] = "KILLED" if killed else "SURVIVES (weak by design, n small)"
    return out


def mt5_daily(fname: str) -> pd.Series:
    """Daily closes from an MT5 dump (D1 file, or M15 file collapsed to last close per day)."""
    p = DATA / fname
    if not p.exists():
        return pd.Series(dtype=float)
    m = pd.read_csv(p, parse_dates=["time"])
    m["d"] = m.time.dt.date
    return m.groupby("d")["close"].last()


def s008_gold() -> dict:
    g = mt5_daily("xau_d1.csv")                 # registry amendment: MT5 source
    if g.empty:
        return {"verdict": "PENDING (no gold data)"}
    r = g.pct_change().dropna()
    out = {}
    for seg in ("insample", "holdout"):
        seg_r = r[[(d < SPLIT) == (seg == "insample") for d in r.index]]
        a = seg_r[[8 <= d.month <= 10 for d in seg_r.index]].values
        b = seg_r[[not (8 <= d.month <= 10) for d in seg_r.index]].values
        if len(a) < 30:
            out[seg] = {"note": "too few"}
            continue
        d_, t, p = diff_test(a, b)
        out[seg] = {"n_win": len(a), "diff_bp": round(d_ * 1e4, 2), "t": round(t, 2),
                    "p": round(p, 4)}
    killed = (out["insample"].get("diff_bp", -1) <= 0
              or out["holdout"].get("diff_bp", -1) <= 0)
    out["p_primary"] = out["insample"].get("p", 1.0)
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s004_fix() -> dict:
    p = DATA / "eurusd_m15.csv"
    if not p.exists():
        return {"verdict": "PENDING (needs MT5 open to dump EURUSD M15)"}
    m = pd.read_csv(p, parse_dates=["time"]).set_index("time")
    closes = m["close"]
    days = sorted({d.date() for d in closes.index})
    month_end = {days[i] for i in range(len(days) - 1) if days[i + 1].month != days[i].month}
    vals = []
    for d in month_end:
        try:
            c17 = closes[f"{d} 17:00"]; c18 = closes[f"{d} 18:00"]; c19 = closes[f"{d} 19:00"]
        except KeyError:
            continue
        pre, post = c18 / c17 - 1, c19 / c18 - 1
        if pre != 0:
            vals.append(math.copysign(1, pre) * post)
    v = np.array(vals)
    if len(v) < 12:
        return {"verdict": f"PENDING (only {len(v)} month-ends in data)"}
    t = -v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))          # predicted negative
    cost = 0.6e-4
    out = {"n": len(v), "mean_signpre_x_post_bp": round(v.mean() * 1e4, 3),
           "t_for_reversal": round(t, 2), "p": round(pnorm(t), 4)}
    killed = v.mean() >= 0 or abs(v.mean()) <= cost
    out["p_primary"] = out["p"]
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s006_eia() -> dict:
    p = DATA / "usoil_m15.csv"
    if not p.exists():
        return {"verdict": "PENDING (needs MT5 open to dump USOIL M15)"}
    m = pd.read_csv(p, parse_dates=["time"]).set_index("time")
    closes = m["close"]
    days = sorted({d.date() for d in closes.index})
    wed = [d for d in days if d.weekday() == 2]
    conts, rets = [], []
    for d in wed:
        try:
            a = closes[f"{d} 17:30"]; b = closes[f"{d} 18:00"]; c = closes[f"{d} 22:45"]
        except KeyError:
            continue
        init = b / a - 1
        if init == 0:
            continue
        follow = c / b - 1
        conts.append(math.copysign(1, init) == math.copysign(1, follow) if follow != 0 else False)
        rets.append(math.copysign(1, init) * follow)
    if len(conts) < 30:
        return {"verdict": f"PENDING (only {len(conts)} Wednesdays)"}
    k, n = sum(conts), len(conts)
    ph = k / n
    z = (ph - 0.5) / math.sqrt(0.25 / n)
    exp_after_cost = float(np.mean(rets)) - 2e-4
    out = {"n": n, "P_continue": round(ph, 3), "z": round(z, 2), "p": round(pnorm(z), 4),
           "expectancy_after_cost_bp": round(exp_after_cost * 1e4, 2)}
    killed = ph <= 0.5 or exp_after_cost <= 0
    out["p_primary"] = out["p"]
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s009_volume() -> dict:
    """Participation: high-volume day -> 5-session follow-through vs unfiltered baseline."""
    filt, base = [], []
    for k in IDX:
        m = m15(k)
        if "volume" not in m.columns:
            continue                     # registry amendment: nas100 only (others lack volume)
        tz = IDX[k][1]
        m = m.between_time(*(("09:30", "15:59") if tz == "America/New_York" else ("09:00", "17:29")))
        g = m.groupby(m.index.date).agg(close=("close", "last"), vol=("volume", "sum"))
        g["ret"] = g.close.pct_change()
        g["vol20"] = g.vol.shift(1).rolling(20).mean()       # prior sessions only
        g["fwd5"] = g.close.shift(-5) / g.close - 1
        g = g.dropna()
        direction = np.sign(g.ret)
        payoff = direction * g.fwd5
        hot = g.vol > 1.5 * g.vol20
        for seg_name, seg in [("i", g.index < SPLIT), ("h", g.index >= SPLIT)]:
            filt.append((seg_name, payoff[seg & hot & (direction != 0)]))
            base.append((seg_name, payoff[seg & (direction != 0)]))
    out = {}
    for seg_name, label in [("i", "insample"), ("h", "holdout")]:
        f = np.concatenate([v.values for s, v in filt if s == seg_name])
        b = np.concatenate([v.values for s, v in base if s == seg_name])
        d_, t, p = diff_test(f, b)
        out[label] = {"n_signal": len(f), "filtered_bp": round(float(f.mean()) * 1e4, 1),
                      "baseline_bp": round(float(b.mean()) * 1e4, 1),
                      "diff_bp": round(d_ * 1e4, 1), "t": round(t, 2), "p": round(p, 4)}
    killed = (out["insample"]["diff_bp"] <= 0 or out["holdout"]["diff_bp"] <= 0)
    out["p_primary"] = out["insample"]["p"]
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s011_rs() -> dict:
    """Cross-sectional momentum: long best / short worst index, weekly."""
    closes = {}
    for k in IDX:
        c = daily_closes(k)
        c.index = pd.Index([d if isinstance(d, date) else d.date() for d in c.index])
        closes[k] = c
    df = pd.DataFrame(closes).dropna()
    iso = [(d.isocalendar()[0], d.isocalendar()[1]) for d in df.index]
    week_last = {}
    for i, w in enumerate(iso):
        week_last[w] = i                                     # last row index of each ISO week
    ends = sorted(week_last.values())
    spreads = []
    for a, b in zip(ends[:-1], ends[1:]):
        if a < 20:
            continue
        mom = df.iloc[a] / df.iloc[a - 20] - 1               # trailing 20 sessions
        nxt = df.iloc[b] / df.iloc[a] - 1                    # next week per index
        top, bot = mom.idxmax(), mom.idxmin()
        if top != bot:
            spreads.append((df.index[a], float((nxt[top] - nxt[bot]) / 2)))
    out = {}
    for label in ("insample", "holdout"):
        v = np.array([x for d, x in spreads if (d < SPLIT) == (label == "insample")])
        t = v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))
        out[label] = {"n_weeks": len(v), "mean_spread_bp": round(float(v.mean()) * 1e4, 1),
                      "t": round(t, 2), "p": round(pnorm(t), 4)}
    killed = (out["insample"]["mean_spread_bp"] <= 0 or out["holdout"]["mean_spread_bp"] <= 0)
    out["p_primary"] = out["insample"]["p"]
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


def s010_cot() -> dict:
    """COT: extreme WoW change in large-spec net positioning -> next-week same-direction return."""
    import csv as _csv
    import io
    import zipfile
    cot_dir = DATA / "cot"
    if not cot_dir.exists():
        return {"verdict": "PENDING (no COT archives)"}
    CODES = {"088691": "gold", "067651": "oil", "099741": "eur"}
    series: dict[str, dict] = {v: {} for v in CODES.values()}
    for z in sorted(cot_dir.glob("deacot*.zip")):
        raw = zipfile.ZipFile(z).read("annual.txt").decode("utf-8", errors="replace")
        rdr = _csv.reader(io.StringIO(raw))
        header = next(rdr)
        for row in rdr:
            code = row[3].strip().strip('"')
            if code in CODES:
                d = date.fromisoformat(row[2].strip())
                net = float(row[8]) - float(row[9])          # NoncommLong - NoncommShort
                series[CODES[code]][d] = net
    prices = {"gold": mt5_daily("xau_d1.csv"), "oil": mt5_daily("usoil_m15.csv"),
              "eur": mt5_daily("eurusd_m15.csv")}

    pooled = {"insample": [], "holdout": []}
    per_market = {}
    for mkt, s in series.items():
        px = prices[mkt]
        if px.empty or len(s) < 60:
            continue
        px_days = sorted(px.index)
        dates = sorted(s)
        chg = {dates[i]: s[dates[i]] - s[dates[i - 1]] for i in range(1, len(dates))}
        cds = sorted(chg)
        n_sig = 0
        for i, d in enumerate(cds):
            hist = [abs(chg[x]) for x in cds[max(0, i - 156):i]]
            if len(hist) < 52 or abs(chg[d]) < np.percentile(hist, 80):
                continue
            entry_d = next((x for x in px_days if x >= d + timedelta(days=6)), None)
            exit_d = next((x for x in px_days if x >= d + timedelta(days=13)), None)
            if entry_d is None or exit_d is None or entry_d == exit_d:
                continue
            r = math.copysign(1, chg[d]) * (px[exit_d] / px[entry_d] - 1)
            pooled["insample" if d < SPLIT else "holdout"].append(r)
            n_sig += 1
        per_market[mkt] = n_sig
    out: dict = {"signals_per_market": per_market}
    for seg in ("insample", "holdout"):
        v = np.array(pooled[seg])
        if len(v) < 20:
            out[seg] = {"n": len(v), "note": "too few"}
            continue
        t = v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))
        out[seg] = {"n": len(v), "expectancy_bp": round(float(v.mean()) * 1e4, 1),
                    "t": round(t, 2), "p": round(pnorm(t), 4)}
    killed = (out["insample"].get("expectancy_bp", -1) <= 0
              or out["holdout"].get("expectancy_bp", -1) <= 0)
    out["p_primary"] = out["insample"].get("p", 1.0)
    out["verdict"] = "KILLED" if killed else "SURVIVES (pending FDR)"
    return out


# ---------------------------------------------------------------- main
def main() -> None:
    tests = {"S001_turn_of_month": s001_tom, "S002_vix_regime_trend": s002_vix_trend,
             "S003_opex_week": s003_opex, "S004_london_fix": s004_fix,
             "S005_pre_fomc_drift": s005_fomc, "S006_eia_inventory": s006_eia,
             "S007_quarter_end": s007_qend, "S008_gold_seasonal": s008_gold,
             "S009_volume_participation": s009_volume, "S010_cot_positioning": s010_cot,
             "S011_cross_asset_rs": s011_rs}
    results = {}
    for name, fn in tests.items():
        try:
            results[name] = fn()
        except Exception as e:
            results[name] = {"verdict": f"ERROR: {e!r}"}
        print(f"{name}: {results[name].get('verdict')}")

    # BH-FDR q=0.10 across completed tests (registered)
    done = {k: v for k, v in results.items() if "p_primary" in v}
    ps = sorted((v["p_primary"], k) for k, v in done.items())
    m_ = len(ps)
    passed = set()
    thr = 0.0
    for i, (pv, k) in enumerate(ps, 1):
        if pv <= 0.10 * i / m_:
            thr = pv
    for pv, k in ps:
        if thr > 0 and pv <= thr and "SURVIVES" in done[k]["verdict"]:
            passed.add(k)
    for k, v in done.items():
        if "SURVIVES" in v["verdict"]:
            v["verdict"] += " +FDR-PASS" if k in passed else " but FDR-FAIL"

    out = ["# Structural test results — " + pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
           "", f"FDR: BH q=0.10 over {m_} completed tests.", ""]
    for k, v in results.items():
        out.append(f"## {k}\n```json\n{json.dumps(v, indent=2, default=str)}\n```\n")
    (HERE / "RESULTS.md").write_text("\n".join(out), encoding="utf-8")
    print("\nwrote RESULTS.md")


if __name__ == "__main__":
    main()
