# Structural test results — 2026-07-17 21:54 UTC

FDR: BH q=0.10 over 10 completed tests.

## S001_turn_of_month
```json
{
  "insample": {
    "n_win": 141,
    "diff_bp": -3.13,
    "t": -0.4,
    "p": 0.6551
  },
  "holdout": {
    "n_win": 71,
    "diff_bp": -2.1,
    "t": -0.2,
    "p": 0.5803
  },
  "shift_robust": false,
  "p_primary": 0.6551,
  "verdict": "KILLED"
}
```

## S002_vix_regime_trend
```json
{
  "insample": {
    "nH": 353,
    "nL": 743,
    "diff_bp": -3.42,
    "t": -0.62,
    "p": 0.7315
  },
  "holdout": {
    "nH": 185,
    "nL": 360,
    "diff_bp": -0.99,
    "t": -0.13,
    "p": 0.552
  },
  "p_primary": 0.7315,
  "verdict": "KILLED"
}
```

## S003_opex_week
```json
{
  "insample": {
    "n": 36,
    "mean_diff_bp": -7.66,
    "t": -1.01,
    "p": 0.8426
  },
  "holdout": {
    "n": 18,
    "mean_diff_bp": 1.46,
    "t": 0.14,
    "p": 0.4438
  },
  "p_primary": 0.8426,
  "verdict": "KILLED"
}
```

## S004_london_fix
```json
{
  "n": 75,
  "mean_signpre_x_post_bp": 0.258,
  "t_for_reversal": -0.19,
  "p": 0.5768,
  "p_primary": 0.5768,
  "verdict": "KILLED"
}
```

## S005_pre_fomc_drift
```json
{
  "n_fomc": 36,
  "n_base": 434,
  "diff_bp": 26.45,
  "t": 2.18,
  "p": 0.0147,
  "boot_P": 0.986,
  "sign_wo_top3": true,
  "p_primary": 0.0147,
  "verdict": "SURVIVES (weak by design, n small) but FDR-FAIL"
}
```

## S006_eia_inventory
```json
{
  "n": 311,
  "P_continue": 0.482,
  "z": -0.62,
  "p": 0.7336,
  "expectancy_after_cost_bp": -6.9,
  "p_primary": 0.7336,
  "verdict": "KILLED"
}
```

## S007_quarter_end
```json
{
  "verdict": "PENDING (no DGS10 data)"
}
```

## S008_gold_seasonal
```json
{
  "insample": {
    "n_win": 854,
    "diff_bp": -3.95,
    "t": -1.26,
    "p": 0.8969
  },
  "holdout": {
    "n_win": 79,
    "diff_bp": 18.79,
    "t": 1.21,
    "p": 0.1136
  },
  "p_primary": 0.8969,
  "verdict": "KILLED"
}
```

## S009_volume_participation
```json
{
  "insample": {
    "n_signal": 17,
    "filtered_bp": 37.1,
    "baseline_bp": -12.6,
    "diff_bp": 49.7,
    "t": 0.52,
    "p": 0.3006
  },
  "holdout": {
    "n_signal": 8,
    "filtered_bp": -116.2,
    "baseline_bp": -3.1,
    "diff_bp": -113.0,
    "t": -0.6,
    "p": 0.7246
  },
  "p_primary": 0.3006,
  "verdict": "KILLED"
}
```

## S010_cot_positioning
```json
{
  "signals_per_market": {
    "gold": 100,
    "oil": 80,
    "eur": 85
  },
  "insample": {
    "n": 234,
    "expectancy_bp": -35.8,
    "t": -1.05,
    "p": 0.8537
  },
  "holdout": {
    "n": 31,
    "expectancy_bp": 112.9,
    "t": 1.21,
    "p": 0.1126
  },
  "p_primary": 0.8537,
  "verdict": "KILLED"
}
```

## S011_cross_asset_rs
```json
{
  "insample": {
    "n_weeks": 152,
    "mean_spread_bp": -2.1,
    "t": -0.22,
    "p": 0.5888
  },
  "holdout": {
    "n_weeks": 78,
    "mean_spread_bp": -10.6,
    "t": -0.8,
    "p": 0.7882
  },
  "p_primary": 0.5888,
  "verdict": "KILLED"
}
```
