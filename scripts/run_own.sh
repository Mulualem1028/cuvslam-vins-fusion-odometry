#!/usr/bin/env bash
set -euo pipefail

# Step 9: End-to-end Part 5 runner for monocular + IMU phone recordings.
# Usage:
#   ~/odometry_project/scripts/run_own.sh <video> <imu.csv> <camera_yaml> [options]
#
# Options:
#   --rate <float>        Bag playback rate (default: 0.5)
#   --rviz                Open RViz2 with config/mh01.rviz
#   --out <dir>           Output directory (default: ~/odometry_project/results/own)
#   --imu-offset <sec>    Added to IMU timestamps: t_imu_aligned = t_imu + offset (default: 0.0)
#   --start-time <sec>    Timestamp assigned to video frame 0 (default: 0.0)
#   --max-width <int>     Optional video downscale max width (passed to video_to_ros2bag.py)
#   --fps <float>         Optional override video FPS metadata
#   --config <yaml>       Base VINS config template (default: config/own_mono_imu_config.yaml)

if [ "$#" -lt 3 ]; then
  echo "Usage: $0 <video> <imu.csv> <camera_yaml> [--rate 0.5] [--rviz] [--out dir] [--imu-offset s] [--start-time s] [--max-width px] [--fps f] [--config yaml]" >&2
  exit 2
fi

VIDEO="$1"
IMU_CSV="$2"
CAM_YAML="$3"
shift 3

PROJ_DIR="${PROJ_DIR:-$HOME/odometry_project}"
RATE="0.5"
USE_RVIZ=0
OUT_DIR="$PROJ_DIR/results/own"
IMU_OFFSET="0.0"
START_TIME="0.0"
MAX_WIDTH=""
FPS_OVERRIDE=""
BASE_CONFIG="$PROJ_DIR/config/own_mono_imu_config.yaml"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --rate) RATE="$2"; shift 2 ;;
    --rviz) USE_RVIZ=1; shift ;;
    --out) OUT_DIR="$2"; shift 2 ;;
    --imu-offset) IMU_OFFSET="$2"; shift 2 ;;
    --start-time) START_TIME="$2"; shift 2 ;;
    --max-width) MAX_WIDTH="$2"; shift 2 ;;
    --fps) FPS_OVERRIDE="$2"; shift 2 ;;
    --config) BASE_CONFIG="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

BAG_DIR="$OUT_DIR/bag"
RUN_CONFIG="$OUT_DIR/own_mono_imu_run.yaml"
CAM_BASENAME="$(basename "$CAM_YAML")"
VINS_BIN="$PROJ_DIR/ws/install/vins_fusion_ros2/lib/vins_fusion_ros2/vins_fusion_ros2_node"
RVIZ_CONFIG="$PROJ_DIR/config/mh01.rviz"

mkdir -p "$OUT_DIR"
rm -f "$OUT_DIR/vio_tum.txt" "$OUT_DIR/odom_recorded.csv" "$OUT_DIR/vins_node.log" \
      "$OUT_DIR/recorder.log" "$OUT_DIR/bag_play.log" "$OUT_DIR/rviz2.log"

echo "=== run_own.sh ==="
echo "video=$VIDEO"
echo "imu_csv=$IMU_CSV"
echo "camera_yaml=$CAM_YAML"
echo "base_config=$BASE_CONFIG"
echo "rate=$RATE  rviz=$USE_RVIZ  imu_offset=$IMU_OFFSET  start_time=$START_TIME"
echo "out_dir=$OUT_DIR"
echo "start=$(date -Iseconds)"

echo "=== 1. Check IMU CSV ==="
python3 "$PROJ_DIR/scripts/check_imu_csv.py" "$IMU_CSV"

echo "=== 2. Convert video + IMU CSV to ROS 2 bag ==="
CONV_ARGS=(
  --video "$VIDEO"
  --imu-csv "$IMU_CSV"
  --dst "$BAG_DIR"
  --imu-offset "$IMU_OFFSET"
  --start-time "$START_TIME"
  --overwrite
)
[ -n "$MAX_WIDTH" ] && CONV_ARGS+=(--max-width "$MAX_WIDTH")
[ -n "$FPS_OVERRIDE" ] && CONV_ARGS+=(--fps "$FPS_OVERRIDE")
python3 "$PROJ_DIR/scripts/video_to_ros2bag.py" "${CONV_ARGS[@]}"

echo "=== 3. Prepare run config & sibling camera YAML ==="
cp -f "$CAM_YAML" "$OUT_DIR/$CAM_BASENAME"
python3 - "$BASE_CONFIG" "$RUN_CONFIG" "$OUT_DIR/$CAM_BASENAME" "$CAM_BASENAME" "$OUT_DIR" <<'PY'
import re, sys
import cv2

base_cfg, out_cfg, cam_path, cam_name, out_dir = sys.argv[1:6]
fs = cv2.FileStorage(cam_path, cv2.FILE_STORAGE_READ)
if not fs.isOpened():
    raise RuntimeError(f"Failed to open camera YAML: {cam_path}")
w = int(fs.getNode("image_width").real())
h = int(fs.getNode("image_height").real())
fs.release()
if w <= 0 or h <= 0:
    raise ValueError(f"Invalid image_width/image_height ({w}x{h}) in {cam_path}")

with open(base_cfg, "r", encoding="utf-8") as f:
    text = f.read()

repls = [
    (r'^output_path:.*$', f'output_path: "{out_dir}"'),
    (r'^cam0_calib:.*$', f'cam0_calib: "{cam_name}"'),
    (r'^image_width:.*$', f'image_width: {w}'),
    (r'^image_height:.*$', f'image_height: {h}'),
    (r'^pose_graph_save_path:.*$', f'pose_graph_save_path: "{out_dir}/pose_graph/"'),
]
for pat, rep in repls:
    text, n = re.subn(pat, rep, text, count=1, flags=re.MULTILINE)
    if n == 0:
        raise RuntimeError(f"Pattern not found in {base_cfg}: {pat}")

with open(out_cfg, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print(f"Wrote {out_cfg} (cam0_calib={cam_name}, {w}x{h})")
PY

set +u
source /opt/ros/humble/setup.bash
source "$PROJ_DIR/ws/install/setup.bash"
set -u

STOPPING=0
cleanup() {
  STOPPING=1
  for p in "${BAG_PID:-}" "${RVIZ_PID:-}" "${VINS_PID:-}" "${REC_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -INT "$p" 2>/dev/null || true
    fi
  done
  sleep 1
  for p in "${BAG_PID:-}" "${RVIZ_PID:-}" "${VINS_PID:-}" "${REC_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -TERM "$p" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "=== 4. Launch recorder, vins_fusion_ros2_node, optional RViz2, and bag play ==="
python3 "$PROJ_DIR/scripts/record_odom.py" \
  --topic "/odometry" \
  --tum "$OUT_DIR/vio_tum.txt" \
  --csv "$OUT_DIR/odom_recorded.csv" \
  > "$OUT_DIR/recorder.log" 2>&1 &
REC_PID=$!

# Invoke binary directly (no ros2 run wrapper) so cleanup leaves zero orphans
"$VINS_BIN" \
  --ros-args -p use_sim_time:=true -p config_file:="$RUN_CONFIG" \
  > "$OUT_DIR/vins_node.log" 2>&1 &
VINS_PID=$!

if [ "$USE_RVIZ" -eq 1 ]; then
  rviz2 -d "$RVIZ_CONFIG" --ros-args -p use_sim_time:=true \
    > "$OUT_DIR/rviz2.log" 2>&1 &
  RVIZ_PID=$!
fi

sleep 3
if ! kill -0 "$VINS_PID" 2>/dev/null; then
  echo "ERROR: vins_fusion_ros2_node exited early!"
  cat "$OUT_DIR/vins_node.log"
  exit 1
fi

ros2 bag play "$BAG_DIR" --clock --rate "$RATE" > "$OUT_DIR/bag_play.log" 2>&1 &
BAG_PID=$!
wait "$BAG_PID" || true
unset BAG_PID

sleep 3

# Stop node and recorder cleanly before computing end-point error
if [ -n "${VINS_PID:-}" ] && kill -0 "$VINS_PID" 2>/dev/null; then
  kill -INT "$VINS_PID" 2>/dev/null || true
  sleep 1
  kill -TERM "$VINS_PID" 2>/dev/null || true
  wait "$VINS_PID" 2>/dev/null || true
fi
unset VINS_PID

if [ -n "${REC_PID:-}" ] && kill -0 "$REC_PID" 2>/dev/null; then
  kill -INT "$REC_PID" 2>/dev/null || true
  wait "$REC_PID" 2>/dev/null || true
fi
unset REC_PID

echo "=== 5. End-point error ==="
POSE_COUNT=$(grep -vcE '^\s*(#|$)' "$OUT_DIR/vio_tum.txt" || true)
echo "Recorded poses: $POSE_COUNT"
if [ "$POSE_COUNT" -ge 2 ]; then
  python3 "$PROJ_DIR/scripts/end_point_error.py" "$OUT_DIR/vio_tum.txt"
else
  echo "NOTE: Fewer than 2 poses recorded (estimator likely did not initialize). Check $OUT_DIR/vins_node.log."
fi

if [ "$USE_RVIZ" -eq 1 ] && [ "$STOPPING" -eq 0 ] && [ -n "${RVIZ_PID:-}" ]; then
  echo "Bag playback finished. Close RViz2 or press Ctrl+C to exit."
  while kill -0 "$RVIZ_PID" 2>/dev/null; do
    sleep 1
  done
fi
echo "end=$(date -Iseconds)"
