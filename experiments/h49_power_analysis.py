#!/usr/bin/env python3
"""H49 power analysis: identified-receiver response test.

Simulation-based, recalculated for the H49 design (not carried over from
label-level H21/H24-H48 targets). Each eligible sender event yields a
binary receiver response in the (0.5, 2.0] s window and a matched control
window for the same receiver/session. Events cluster within sessions and
sender-receiver pairs via latent random intercepts (ICC on the logistic
scale). The analysis simulated here is the preregistered one in reduced
form: risk difference with session-cluster-robust (CRVE) standard error,
two-sided alpha 0.05, plus the estimate must reach the meaningful bar
only for the 'supported' verdict (power reported for significance; the
bar-clearing rate at the headline point is printed separately).

Usage: python3 -I experiments/h49_power_analysis.py
Deterministic (fixed seeds). No external data.
"""
import time

import numpy as np

ALPHA_Z = 1.959964
PAIRS_PER_SESSION = 6  # distinct sender-receiver pairs contributing events


def latent_sd(icc):
    # logistic latent variance pi^2/3; ICC = sd^2 / (sd^2 + pi^2/3) per level,
    # split equally between session and pair levels.
    total = icc / (1.0 - icc) * (np.pi**2 / 3.0)
    return np.sqrt(total / 2.0)


def simulate_power(n_sessions, events_per_session, baseline, effect, icc,
                   reps, seed):
    rng = np.random.default_rng(seed)
    sd = latent_sd(icc)
    base_logit = np.log(baseline / (1 - baseline))
    # effect on logit scale chosen so marginal RD approx = effect at baseline
    p1 = baseline + effect
    eff_logit = np.log(p1 / (1 - p1)) - base_logit
    hits = 0
    bar_hits = 0
    for _ in range(reps):
        sess_eff = rng.normal(0, sd, n_sessions)
        pair_eff = rng.normal(0, sd, (n_sessions, PAIRS_PER_SESSION))
        # assign events to pairs round-robin-ish random
        pair_idx = rng.integers(0, PAIRS_PER_SESSION,
                                 (n_sessions, events_per_session))
        re = sess_eff[:, None] + pair_eff[np.arange(n_sessions)[:, None],
                                          pair_idx]
        p_ctrl = 1 / (1 + np.exp(-(base_logit + re)))
        p_resp = 1 / (1 + np.exp(-(base_logit + eff_logit + re)))
        y_ctrl = (rng.random(p_ctrl.shape) < p_ctrl).astype(float)
        y_resp = (rng.random(p_resp.shape) < p_resp).astype(float)
        d = y_resp - y_ctrl  # per-event paired difference
        rd = d.mean()
        # session-cluster-robust SE of the mean difference
        sess_mean = d.mean(axis=1)
        var = sess_mean.var(ddof=1) / n_sessions
        se = np.sqrt(var)
        if se > 0 and rd / se > ALPHA_Z:  # directional prediction
            hits += 1
        if rd >= effect:
            bar_hits += 1
    return hits / reps, bar_hits / reps


def required(baseline, effect, icc, eps, target, reps=400):
    for n_sess in range(5, 401, 5):
        power, _ = simulate_power(n_sess, eps, baseline, effect, icc,
                                  reps, seed=4900 + n_sess)
        if power >= target:
            return n_sess, n_sess * eps, power
    return None, None, power


def analytic_check():
    """Independent recount/check: unclustered two-proportion sample size
    (normal approx, paired-difference variance) vs simulation at ICC~0."""
    baseline, effect = 0.08, 0.05
    p0, p1 = baseline, baseline + effect
    var_d = p1 * (1 - p1) + p0 * (1 - p0)  # independent windows approx
    n_analytic = ((ALPHA_Z + 0.841621) ** 2) * var_d / effect**2
    # simulate near-zero ICC, many sessions, 20 events/session
    n_sess = int(np.ceil(n_analytic / 20))
    power, _ = simulate_power(n_sess, 20, baseline, effect, 0.001,
                              reps=800, seed=12345)
    print(f"check: analytic unclustered events={n_analytic:.0f} "
          f"-> sessions={n_sess} (20 ev/sess); simulated power at "
          f"ICC~0 = {power:.3f} (expect ~0.80)")
    assert 0.70 <= power <= 0.90, "analytic/simulation mismatch"
    print("check: PASS")


def main():
    t0 = time.time()
    print("H49 power analysis (simulation, clustered session+pair)")
    print("design: paired response/control windows, RD, cluster-robust SE,")
    print("one-sided rejection at two-sided alpha 0.05 (directional).")
    analytic_check()
    print()
    print(f"{'base':>5} {'eff':>5} {'ICC':>5} {'ev/sess':>7} "
          f"{'sess80':>7} {'events80':>9} {'sess90':>7} {'events90':>9}")
    headline = None
    for baseline in (0.05, 0.08, 0.12):
        for effect in (0.03, 0.05, 0.08):
            for icc in (0.02, 0.05, 0.10):
                for eps in (20, 40):
                    s80, e80, _ = required(baseline, effect, icc, eps, 0.80)
                    s90, e90, _ = required(baseline, effect, icc, eps, 0.90)
                    print(f"{baseline:5.2f} {effect:5.2f} {icc:5.2f} "
                          f"{eps:7d} {str(s80):>7} {str(e80):>9} "
                          f"{str(s90):>7} {str(e90):>9}")
                    if (baseline, effect, icc, eps) == (0.08, 0.05, 0.05, 20):
                        headline = (s80, e80, s90, e90)
    print()
    s80, e80, s90, e90 = headline
    power, bar = simulate_power(s80, 20, 0.08, 0.05, 0.05, reps=1000,
                                seed=777)
    print(f"headline (baseline 0.08, effect +0.05, ICC 0.05, "
          f"20 events/session): 80% power at {s80} sessions / {e80} "
          f"eligible sender events; 90% at {s90} sessions / {e90} events.")
    print(f"headline recheck (1000 reps): power={power:.3f}, "
          f"P(estimate >= +0.05 bar)={bar:.3f}")
    print("note: eligible events are after localization/presence/flag "
          "attrition; raw sender whistles needed will be larger. "
          "Recalculate with pilot ICC/baseline from development sessions "
          "before sealing the test set.")
    print(f"runtime_s={time.time()-t0:.1f}")
    print("plan verdict: inconclusive (design ready, test not yet runnable)")


if __name__ == "__main__":
    main()
