#!/usr/bin/env python3
"""Recreate Figures 3 and 4 from the report using the saved MH_01_easy results.

Outputs (by default into results/plots/):
  - fig3_traj_error_rate05.png  (top view: estimate vs GT + error-colored estimate)
  - fig4_ape_time_rate05.png    (absolute position error over time + RMSE line)

Uses only numpy and matplotlib (no evo dependency at runtime). Performs
nearest-timestamp matching (t_max_diff = 0.01 s) and rigid SE(3) Umeyama
alignment without scale correction, matching scripts/eval_mh01.sh.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GT = REPO_ROOT / "results" / "gt_mh01_tum.txt"
DEFAULT_EST = REPO_ROOT / "results" / "mh01_stereo_imu_rate05" / "vio_tum.txt"
DEFAULT_OUT_DIR = REPO_ROOT / "results" / "plots"


def load_tum_xyz(path: Path) -> tuple[np.ndarray, np.ndarray]:
    data = np.loadtxt(path)
    return data[:, 0].astype(np.float64), data[:, 1:4].astype(np.float64)


def match_timestamps(
    t_gt: np.ndarray,
    p_gt: np.ndarray,
    t_est: np.ndarray,
    p_est: np.ndarray,
    t_max_diff: float = 0.01,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    idx = np.clip(np.searchsorted(t_gt, t_est), 1, len(t_gt) - 1)
    left = np.abs(t_est - t_gt[idx - 1])
    right = np.abs(t_est - t_gt[idx])
    choose_right = right < left
    best_idx = np.where(choose_right, idx, idx - 1)
    diffs = np.where(choose_right, right, left)
    mask = diffs <= t_max_diff
    return t_est[mask], p_gt[best_idx[mask]], p_est[mask]


def umeyama_se3(src: np.ndarray, dst: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rigid SE(3) alignment (no scale) minimizing sum ||R @ src_i + t - dst_i||^2."""
    mu_src = src.mean(axis=0)
    mu_dst = dst.mean(axis=0)
    src_c = src - mu_src
    dst_c = dst - mu_dst
    cov = (dst_c.T @ src_c) / float(len(src))
    u, _, vt = np.linalg.svd(cov)
    d = np.eye(3)
    if np.linalg.det(u) * np.linalg.det(vt) < 0.0:
        d[2, 2] = -1.0
    rot = u @ d @ vt
    trans = mu_dst - rot @ mu_src
    return rot, trans


def make_figure3(
    p_gt_all: np.ndarray,
    p_est_aligned: np.ndarray,
    errors: np.ndarray,
    out_path: Path,
) -> None:
    plt.rcParams.update({"font.family": "serif", "font.size": 10})
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.2, 4.4), sharex=True, sharey=True, constrained_layout=True
    )

    # Panel (a): Estimate and ground truth
    ax1.plot(p_gt_all[:, 0], p_gt_all[:, 1], "k--", linewidth=0.9, label="Ground truth", zorder=1)
    ax1.plot(
        p_est_aligned[:, 0],
        p_est_aligned[:, 1],
        color="#1f77b4",
        linewidth=1.1,
        label="VINS-Fusion estimate",
        zorder=2,
    )
    ax1.scatter(
        p_est_aligned[0, 0], p_est_aligned[0, 1], color="#2ca02c", s=45, label="Start", zorder=3
    )
    ax1.scatter(
        p_est_aligned[-1, 0],
        p_est_aligned[-1, 1],
        color="#d62728",
        marker="s",
        s=42,
        label="End",
        zorder=3,
    )
    ax1.set_title("(a) Estimate and ground truth")
    ax1.set_xlabel("x (m)")
    ax1.set_ylabel("y (m)")
    ax1.set_aspect("equal", adjustable="box")
    ax1.grid(True, linestyle="-", linewidth=0.4, alpha=0.45)
    ax1.legend(loc="upper right", fontsize=8.5, framealpha=0.95)

    # Panel (b): Position error along the estimate
    pts = p_est_aligned[:, :2].reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    seg_err = 0.5 * (errors[:-1] + errors[1:])
    lc = LineCollection(segs, cmap="viridis", linewidth=1.35)
    lc.set_array(seg_err)
    lc.set_clim(float(errors.min()), float(errors.max()))
    ax2.add_collection(lc)
    ax2.autoscale_view()
    ax2.set_title("(b) Position error along the estimate")
    ax2.set_xlabel("x (m)")
    ax2.set_aspect("equal", adjustable="box")
    ax2.grid(True, linestyle="-", linewidth=0.4, alpha=0.45)

    cbar = fig.colorbar(lc, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("error (m)")

    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_figure4(t_rel: np.ndarray, errors: np.ndarray, rmse: float, out_path: Path) -> None:
    plt.rcParams.update({"font.family": "serif", "font.size": 10})
    fig, ax = plt.subplots(figsize=(8.6, 2.35), constrained_layout=True)
    ax.plot(t_rel, errors, color="#1f77b4", linewidth=0.95, label="Position error")
    ax.axhline(rmse, color="#d62728", linestyle="--", linewidth=1.0, label="RMSE")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Error (m)")
    ax.set_xlim(0.0, float(t_rel[-1]))
    ax.set_ylim(0.0, max(0.42, float(errors.max()) * 1.08))
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.5)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.95)
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Generate Figures 3 and 4 for the report from saved MH_01_easy results."
    )
    ap.add_argument("--gt", type=Path, default=DEFAULT_GT, help="Ground truth TUM trajectory")
    ap.add_argument("--est", type=Path, default=DEFAULT_EST, help="Estimated TUM trajectory")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output plot directory")
    ap.add_argument("--t-max-diff", type=float, default=0.01, help="Max timestamp diff (s)")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    t_gt, p_gt = load_tum_xyz(args.gt)
    t_est, p_est = load_tum_xyz(args.est)

    t_m, p_gt_m, p_est_m = match_timestamps(t_gt, p_gt, t_est, p_est, t_max_diff=args.t_max_diff)
    rot, trans = umeyama_se3(p_est_m, p_gt_m)
    p_est_aligned = (rot @ p_est_m.T).T + trans

    errors = np.linalg.norm(p_est_aligned - p_gt_m, axis=1)
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    t_rel = t_m - t_m[0]

    fig3_path = args.out_dir / "fig3_traj_error_rate05.png"
    fig4_path = args.out_dir / "fig4_ape_time_rate05.png"
    make_figure3(p_gt, p_est_aligned, errors, fig3_path)
    make_figure4(t_rel, errors, rmse, fig4_path)

    print(f"Matched poses: {len(t_m)} / {len(t_est)} (t_max_diff={args.t_max_diff} s)")
    print(
        f"ATE trans (m): rmse={rmse:.6f} mean={errors.mean():.6f} "
        f"median={np.median(errors):.6f} min={errors.min():.6f} max={errors.max():.6f}"
    )
    print(f"Saved: {fig3_path}")
    print(f"Saved: {fig4_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
