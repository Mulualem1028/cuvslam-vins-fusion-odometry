#!/usr/bin/env bash
set -euo pipefail

# Step 5: Evaluate VINS-Fusion stereo+IMU trajectories on EuRoC MH_01_easy with evo.
# Usage: ~/odometry_project/scripts/eval_mh01.sh

PROJ_DIR="${PROJ_DIR:-$HOME/odometry_project}"
RESULTS_DIR="$PROJ_DIR/results"
PLOTS_DIR="$RESULTS_DIR/plots"
GT_CSV="$PROJ_DIR/data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv"
GT_TUM="$RESULTS_DIR/gt_mh01_tum.txt"
EST_RATE05="$RESULTS_DIR/mh01_stereo_imu_rate05/vio_tum.txt"
EST_RATE10="$RESULTS_DIR/mh01_stereo_imu/vio_tum.txt"
T_MAX_DIFF="0.01"

export PATH="$HOME/.local/bin:$PATH"
export MPLBACKEND=Agg

mkdir -p "$RESULTS_DIR" "$PLOTS_DIR"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# Non-destructive workaround for Ubuntu 22.04 dual-matplotlib collision:
# /usr/lib/python3/dist-packages/matplotlib-3.5.1-nspkg.pth pre-registers system
# mpl_toolkits at startup, shadowing pip matplotlib 3.10.9's PEP 420 mpl_toolkits.
cat <<'PY' > "$TMP_DIR/sitecustomize.py"
import os, site, sys
_user_mpl_tk = os.path.join(site.getusersitepackages(), "mpl_toolkits")
if os.path.isdir(_user_mpl_tk) and "mpl_toolkits" in sys.modules:
    sys.modules["mpl_toolkits"].__path__ = [_user_mpl_tk]
PY
export PYTHONPATH="$TMP_DIR${PYTHONPATH:+:$PYTHONPATH}"

echo "=== 1. Convert EuRoC ground truth to TUM format (timestamps in seconds) ==="
(
  cd "$TMP_DIR"
  evo_traj euroc "$GT_CSV" --save_as_tum --no_warnings
)
mv -f "$TMP_DIR/data.tum" "$GT_TUM"

echo "=== 2. Trajectory checks & path lengths ==="
{
  echo "# Ground Truth: $GT_TUM"
  evo_traj tum "$GT_TUM" --full_check --no_warnings
  echo
  echo "# Estimate (rate 0.5, MAIN): $EST_RATE05"
  evo_traj tum "$EST_RATE05" --full_check --no_warnings
  echo
  echo "# Estimate (rate 1.0, comparison): $EST_RATE10"
  evo_traj tum "$EST_RATE10" --full_check --no_warnings
} | tee "$RESULTS_DIR/traj_info.txt"

echo "=== 3. Timestamp overlap check ==="
python3 - "$GT_TUM" "$EST_RATE05" "$EST_RATE10" <<'PY' | tee "$RESULTS_DIR/timestamp_overlap.txt"
import sys
import numpy as np

gt_path, est05_path, est10_path = sys.argv[1:4]
t_max_diff = 0.01
gt = np.loadtxt(gt_path)
t_gt = gt[:, 0]
q_norms = np.linalg.norm(gt[:, 4:8], axis=1)
print(f"GT poses: {len(gt)}, t=[{t_gt[0]:.9f}, {t_gt[-1]:.9f}], duration={t_gt[-1]-t_gt[0]:.6f} s")
print(f"GT quaternion norm range: [{q_norms.min():.9f}, {q_norms.max():.9f}], max_abs_err={np.max(np.abs(q_norms-1.0)):.3e}")

for label, path in [("rate05", est05_path), ("rate10", est10_path)]:
    est = np.loadtxt(path)
    t_est = est[:, 0]
    in_range = (t_est >= t_gt[0] - t_max_diff) & (t_est <= t_gt[-1] + t_max_diff)
    idx = np.clip(np.searchsorted(t_gt, t_est[in_range]), 1, len(t_gt) - 1)
    diffs = np.minimum(np.abs(t_est[in_range] - t_gt[idx - 1]), np.abs(t_est[in_range] - t_gt[idx]))
    matched = int((diffs <= t_max_diff).sum())
    print(f"{label}: est_poses={len(est)}, t=[{t_est[0]:.9f}, {t_est[-1]:.9f}], duration={t_est[-1]-t_est[0]:.6f} s")
    print(f"  overlap=[{max(t_gt[0], t_est[0]):.9f}, {min(t_gt[-1], t_est[-1]):.9f}], "
          f"before_gt={int((t_est < t_gt[0]-t_max_diff).sum())}, after_gt={int((t_est > t_gt[-1]+t_max_diff).sum())}, "
          f"matched(t_max_diff={t_max_diff}s)={matched}/{len(est)}, max_match_diff_ms={diffs.max()*1000:.3f}")
PY

eval_run() {
  local tag="$1"
  local est="$2"

  echo "=== 4. Evaluating $tag ($est) ==="

  # Clean previous zip/plot files for deterministic re-runs
  rm -f "$RESULTS_DIR/ape_mh01_${tag}.zip" \
        "$RESULTS_DIR/rpe_trans_mh01_${tag}.zip" \
        "$RESULTS_DIR/rpe_rot_mh01_${tag}.zip" \
        "$PLOTS_DIR/traj_xy_mh01_${tag}"*.png \
        "$PLOTS_DIR/traj_xz_mh01_${tag}"*.png \
        "$PLOTS_DIR/ape_mh01_${tag}"*.png \
        "$PLOTS_DIR/rpe_trans_mh01_${tag}"*.png \
        "$PLOTS_DIR/rpe_rot_mh01_${tag}"*.png

  # Trajectory overlay plots (top view xy and side view xz)
  evo_traj tum "$est" --ref "$GT_TUM" -a --t_max_diff "$T_MAX_DIFF" \
    --plot_mode xy --save_plot "$PLOTS_DIR/traj_xy_mh01_${tag}.png" --no_warnings
  evo_traj tum "$est" --ref "$GT_TUM" -a --t_max_diff "$T_MAX_DIFF" \
    --plot_mode xz --save_plot "$PLOTS_DIR/traj_xz_mh01_${tag}.png" --no_warnings

  # ATE (translation part, SE(3) Umeyama alignment, no scale correction)
  evo_ape tum "$GT_TUM" "$est" -a -r trans_part --t_max_diff "$T_MAX_DIFF" \
    --plot_mode xy --plot_x_dimension seconds \
    --save_plot "$PLOTS_DIR/ape_mh01_${tag}.png" \
    --save_results "$RESULTS_DIR/ape_mh01_${tag}.zip" \
    --no_warnings -v | tee "$RESULTS_DIR/ape_mh01_${tag}.txt"

  # RPE translation part (delta = 1 m, --all_pairs, SE(3) Umeyama alignment)
  evo_rpe tum "$GT_TUM" "$est" -a -r trans_part --delta 1 --delta_unit m --all_pairs \
    --t_max_diff "$T_MAX_DIFF" --plot_mode xy --plot_x_dimension seconds \
    --save_plot "$PLOTS_DIR/rpe_trans_mh01_${tag}.png" \
    --save_results "$RESULTS_DIR/rpe_trans_mh01_${tag}.zip" \
    --no_warnings -v | tee "$RESULTS_DIR/rpe_trans_mh01_${tag}.txt"

  # RPE rotation angle in degrees (delta = 1 m, --all_pairs, SE(3) Umeyama alignment)
  evo_rpe tum "$GT_TUM" "$est" -a -r angle_deg --delta 1 --delta_unit m --all_pairs \
    --t_max_diff "$T_MAX_DIFF" --plot_mode xy --plot_x_dimension seconds \
    --save_plot "$PLOTS_DIR/rpe_rot_mh01_${tag}.png" \
    --save_results "$RESULTS_DIR/rpe_rot_mh01_${tag}.zip" \
    --no_warnings -v | tee "$RESULTS_DIR/rpe_rot_mh01_${tag}.txt"
}

eval_run "rate05" "$EST_RATE05"
eval_run "rate10" "$EST_RATE10"

echo "=== 5. Done. Generated files ==="
ls -lh "$RESULTS_DIR"/*.txt "$RESULTS_DIR"/*.zip "$PLOTS_DIR"/*.png
