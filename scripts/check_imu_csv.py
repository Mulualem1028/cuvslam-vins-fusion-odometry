#!/usr/bin/env python3
"""Inspect (and optionally convert) a phone IMU CSV file for VINS-Fusion.

Expected CSV columns: timestamp, gx, gy, gz, ax, ay, az
  - Gyroscope target units for VINS-Fusion:     rad/s
  - Accelerometer target units for VINS-Fusion: m/s^2 (including gravity, ~9.81 at rest)

Reports sample rate, gaps, monotonicity, unit guesses, and mean accelerometer
magnitude over the first 2 seconds. Supports writing a converted CSV with
--g-to-ms2, --deg-to-rad, and --flip-accel.
"""
import argparse
import csv
import math
import os
import sys

import numpy as np

G_STD = 9.80665


def to_seconds(val_str, unit):
    v = float(val_str)
    if unit == "s":
        return v
    if unit == "ms":
        return v * 1e-3
    if unit == "us":
        return v * 1e-6
    if unit == "ns":
        return v * 1e-9
    av = abs(v)
    if av >= 1e17:
        return v * 1e-9
    if av >= 1e14:
        return v * 1e-6
    if av >= 1e11:
        return v * 1e-3
    return v


def detect_time_unit(first_str, requested):
    if requested != "auto":
        return requested
    av = abs(float(first_str))
    if av >= 1e17:
        return "ns"
    if av >= 1e14:
        return "us"
    if av >= 1e11:
        return "ms"
    return "s"


def load_imu_csv(path, time_unit):
    times = []
    gyros = []
    accels = []
    detected_unit = None
    skipped = 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for lineno, row in enumerate(reader, 1):
            if not row:
                continue
            first = row[0].strip()
            if not first or first.startswith("#"):
                continue
            try:
                if detected_unit is None:
                    detected_unit = detect_time_unit(first, time_unit)
                t_s = to_seconds(first, detected_unit)
                vals = [float(x.strip()) for x in row[1:7]]
            except ValueError:
                skipped += 1
                continue
            if len(vals) != 6:
                raise ValueError(
                    f"{path}:{lineno}: expected 7 columns (timestamp,gx,gy,gz,ax,ay,az), got {len(row)}"
                )
            times.append(t_s)
            gyros.append(vals[0:3])
            accels.append(vals[3:6])
    if len(times) < 2:
        raise ValueError(f"{path}: need at least 2 numeric IMU rows, found {len(times)}")
    return (
        np.asarray(times, dtype=np.float64),
        np.asarray(gyros, dtype=np.float64),
        np.asarray(accels, dtype=np.float64),
        detected_unit,
        skipped,
    )


def summarize(label, times, gyros, accels, unit):
    dts = np.diff(times)
    non_mono = int(np.sum(dts <= 0.0))
    pos_dts = dts[dts > 0.0]
    med_dt = float(np.median(pos_dts)) if len(pos_dts) else 0.0
    mean_dt = float(np.mean(pos_dts)) if len(pos_dts) else 0.0
    min_dt = float(np.min(dts))
    max_dt = float(np.max(dts))
    rate_med = (1.0 / med_dt) if med_dt > 0.0 else 0.0
    rate_mean = (1.0 / mean_dt) if mean_dt > 0.0 else 0.0
    gap_thresh = 2.5 * med_dt if med_dt > 0.0 else float("inf")
    n_gaps = int(np.sum(dts > gap_thresh))
    duration = float(times[-1] - times[0])

    # First 2 seconds accelerometer magnitude
    mask_2s = (times - times[0]) <= 2.0
    accel_2s = accels[mask_2s]
    n_2s = int(len(accel_2s))
    a_mag_2s = np.linalg.norm(accel_2s, axis=1)
    a_mean_mag = float(np.mean(a_mag_2s))
    a_std_mag = float(np.std(a_mag_2s))
    a_mean_vec = np.mean(accel_2s, axis=0)

    # Gyro magnitude heuristics
    g_mag = np.linalg.norm(gyros, axis=1)
    g_max = float(np.max(g_mag))
    g_p99 = float(np.percentile(g_mag, 99))

    # Unit guesses
    warnings = []
    if 7.5 <= a_mean_mag <= 12.5:
        accel_guess = "m/s^2 (includes gravity — OK for VINS-Fusion)"
    elif 0.7 <= a_mean_mag <= 1.3:
        accel_guess = "g (LIKELY NEEDS --g-to-ms2)"
        warnings.append(
            f"Mean accel magnitude in first 2s is {a_mean_mag:.4f} (~1.0): looks like g, NOT m/s^2! "
            "VINS-Fusion expects m/s^2 (~9.81 at rest). Re-run with --g-to-ms2 --out <clean.csv>."
        )
    elif a_mean_mag < 0.7:
        accel_guess = "linear acceleration / gravity removed (BAD for VINS-Fusion)"
        warnings.append(
            f"Mean accel magnitude in first 2s is {a_mean_mag:.4f} (~0): gravity appears removed! "
            "VINS-Fusion requires RAW accelerometer data INCLUDING gravity (~9.81 m/s^2 at rest)."
        )
    else:
        accel_guess = f"unknown (mean magnitude {a_mean_mag:.3f} far from 9.81 and 1.0)"
        warnings.append(
            f"Mean accel magnitude in first 2s is {a_mean_mag:.4f} (unexpected; expected ~9.81 m/s^2 at rest)."
        )

    if g_max > 15.0 or g_p99 > 8.0:
        gyro_guess = "deg/s (LIKELY NEEDS --deg-to-rad)"
        warnings.append(
            f"Gyro magnitude max={g_max:.3f}, p99={g_p99:.3f}: looks like deg/s, NOT rad/s! "
            "VINS-Fusion expects rad/s. Re-run with --deg-to-rad --out <clean.csv>."
        )
    else:
        gyro_guess = "rad/s (or stationary/slow motion; verify in your logging app)"

    if non_mono > 0:
        warnings.append(f"Found {non_mono} non-monotonic or duplicate timestamp step(s) (dt <= 0).")
    if n_gaps > 0:
        warnings.append(
            f"Found {n_gaps} timestamp gap(s) > {gap_thresh * 1000:.2f} ms (2.5x median dt; max dt = {max_dt * 1000:.2f} ms)."
        )
    if rate_med < 50.0:
        warnings.append(f"Median sample rate is {rate_med:.1f} Hz (< 50 Hz); VINS-Fusion works best at >= 100-200 Hz.")

    print(f"=== {label} ===")
    print(f"Rows:                    {len(times)}")
    print(f"Time unit:               {unit}")
    print(f"Time range (s):          [{times[0]:.6f}, {times[-1]:.6f}] (duration {duration:.3f} s)")
    print(f"Sample rate (median dt): {rate_med:.2f} Hz (mean dt: {rate_mean:.2f} Hz)")
    print(f"dt min / med / max (ms): {min_dt * 1000:.3f} / {med_dt * 1000:.3f} / {max_dt * 1000:.3f}")
    print(f"Non-mono/dup steps:      {non_mono}")
    print(f"Gaps (> 2.5x med dt):    {n_gaps}")
    print(f"First-2s accel rows:     {n_2s}")
    print(f"First-2s |accel| mean:   {a_mean_mag:.6f} (std {a_std_mag:.6f})")
    print(f"First-2s accel mean vec: [{a_mean_vec[0]:.4f}, {a_mean_vec[1]:.4f}, {a_mean_vec[2]:.4f}]")
    print(f"Accel units guess:       {accel_guess}")
    print(f"Gyro |omega| p99 / max:  {g_p99:.4f} / {g_max:.4f}")
    print(f"Gyro units guess:        {gyro_guess}")
    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print(f"  [WARNING] {w}")
    else:
        print("Status: OK (no warnings)")
    return warnings


def main():
    ap = argparse.ArgumentParser(
        description="Inspect and optionally convert a phone IMU CSV (timestamp,gx,gy,gz,ax,ay,az)."
    )
    ap.add_argument("imu_csv", help="Input IMU CSV file")
    ap.add_argument(
        "--time-unit",
        choices=("auto", "s", "ms", "us", "ns"),
        default="auto",
        help="Input timestamp unit (default: auto)",
    )
    ap.add_argument("--g-to-ms2", action="store_true", help=f"Multiply accelerometer values by {G_STD}")
    ap.add_argument("--deg-to-rad", action="store_true", help="Multiply gyroscope values by pi/180")
    ap.add_argument("--flip-accel", action="store_true", help="Negate accelerometer values (flip sign)")
    ap.add_argument("--out", default=None, help="Output path for converted CSV (timestamps written in seconds)")
    args = ap.parse_args()

    if not os.path.isfile(args.imu_csv):
        raise FileNotFoundError(f"IMU CSV not found: {args.imu_csv}")

    times, gyros, accels, unit, skipped = load_imu_csv(args.imu_csv, args.time_unit)
    if skipped:
        print(f"Note: skipped {skipped} non-numeric/header row(s).")

    summarize(f"Input: {args.imu_csv}", times, gyros, accels, unit)

    want_convert = args.g_to_ms2 or args.deg_to_rad or args.flip_accel
    if want_convert and not args.out:
        print(
            "\n[WARNING] Conversion flag(s) specified without --out; no file written.",
            file=sys.stderr,
        )
        return

    if args.out:
        out_g = gyros.copy()
        out_a = accels.copy()
        ops = []
        if args.deg_to_rad:
            out_g *= math.pi / 180.0
            ops.append("gyro deg/s -> rad/s")
        if args.g_to_ms2:
            out_a *= G_STD
            ops.append(f"accel g -> m/s^2 (*{G_STD})")
        if args.flip_accel:
            out_a = -out_a
            ops.append("accel sign flipped")
        order = np.argsort(times, kind="mergesort")
        times_s = times[order]
        out_g = out_g[order]
        out_a = out_a[order]

        parent = os.path.dirname(os.path.abspath(args.out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["#timestamp_s", "gx_rad_s", "gy_rad_s", "gz_rad_s", "ax_m_s2", "ay_m_s2", "az_m_s2"])
            for t_s, g, a in zip(times_s, out_g, out_a):
                w.writerow([
                    f"{t_s:.9f}",
                    f"{g[0]:.9f}", f"{g[1]:.9f}", f"{g[2]:.9f}",
                    f"{a[0]:.9f}", f"{a[1]:.9f}", f"{a[2]:.9f}",
                ])
        print(f"\nWrote converted CSV: {args.out} ({', '.join(ops) if ops else 'normalized timestamps to s & sorted'})")
        summarize(f"Output: {args.out}", times_s, out_g, out_a, "s")


if __name__ == "__main__":
    main()
