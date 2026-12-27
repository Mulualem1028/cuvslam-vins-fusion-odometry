#!/usr/bin/env bash
set -euo pipefail

RATE="${1:-1.0}"
OUT_DIR="${2:-$HOME/odometry_project/results/mh01_stereo_imu}"
CONFIG="${3:-$HOME/odometry_project/config/euroc_stereo_imu_config_mh01.yaml}"
BAG_DIR="$HOME/odometry_project/data/euroc_mh01/MH_01_easy_ros2"
VINS_BIN="$HOME/odometry_project/ws/install/vins_fusion_ros2/lib/vins_fusion_ros2/vins_fusion_ros2_node"
TOPIC="/odometry"

mkdir -p "$OUT_DIR"
rm -f "$OUT_DIR/vio_tum.txt" "$OUT_DIR/odom_recorded.csv" "$OUT_DIR/vins_node.log" "$OUT_DIR/recorder.log" "$OUT_DIR/bag_play.log" "$OUT_DIR/sys_usage.log"

set +u
source /opt/ros/humble/setup.bash
source "$HOME/odometry_project/ws/install/setup.bash"
set -u

echo "=== run_mh01.sh ==="
echo "rate=$RATE"
echo "config=$CONFIG"
echo "bag=$BAG_DIR"
echo "out_dir=$OUT_DIR"
echo "start=$(date -Iseconds)"

# Start trajectory recorder
python3 "$HOME/odometry_project/scripts/record_odom.py" \
  --topic "$TOPIC" \
  --tum "$OUT_DIR/vio_tum.txt" \
  --csv "$OUT_DIR/odom_recorded.csv" \
  > "$OUT_DIR/recorder.log" 2>&1 &
REC_PID=$!

# Start VINS-Fusion node directly (no ros2 run wrapper) so cleanup leaves no orphan process
"$VINS_BIN" \
  --ros-args -p use_sim_time:=true -p config_file:="$CONFIG" \
  > "$OUT_DIR/vins_node.log" 2>&1 &
VINS_PID=$!

cleanup() {
  for p in "${MON_PID:-}" "${BAG_PID:-}" "${VINS_PID:-}" "${REC_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -INT "$p" 2>/dev/null || true
    fi
  done
  sleep 1
  for p in "${MON_PID:-}" "${BAG_PID:-}" "${VINS_PID:-}" "${REC_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -TERM "$p" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Give node and recorder time to initialize and match DDS discovery
sleep 3
if ! kill -0 "$VINS_PID" 2>/dev/null; then
  echo "ERROR: vins_fusion_ros2_node exited early!"
  cat "$OUT_DIR/vins_node.log"
  exit 1
fi

# Start lightweight CPU/RAM monitor (every 2 s)
(
  echo "timestamp,vins_cpu_pct,vins_mem_pct,vins_rss_kb,mem_used_mb,mem_avail_mb,swap_used_mb"
  while true; do
    ts=$(date +%H:%M:%S)
    ps_line=$(ps -C vins_fusion_ros2_node -o %cpu=,%mem=,rss= --no-headers | head -n 1 | xargs || true)
    if [ -z "$ps_line" ]; then
      ps_line="DEAD DEAD DEAD"
    fi
    cpu=$(echo "$ps_line" | awk '{print $1}')
    memp=$(echo "$ps_line" | awk '{print $2}')
    rss=$(echo "$ps_line" | awk '{print $3}')
    mem_used=$(free -m | awk '/^Mem:/ {print $3}')
    mem_avail=$(free -m | awk '/^Mem:/ {print $7}')
    swap_used=$(free -m | awk '/^Swap:/ {print $3}')
    echo "$ts,$cpu,$memp,$rss,$mem_used,$mem_avail,$swap_used"
    sleep 2
  done
) > "$OUT_DIR/sys_usage.log" 2>&1 &
MON_PID=$!

# Play bag
ros2 bag play "$BAG_DIR" --clock --rate "$RATE" > "$OUT_DIR/bag_play.log" 2>&1 &
BAG_PID=$!
wait "$BAG_PID" || true
unset BAG_PID

# Wait briefly for estimator to finish processing remaining queued frames
sleep 4

# Stop monitor, node, recorder cleanly
kill "$MON_PID" 2>/dev/null || true
wait "$MON_PID" 2>/dev/null || true
unset MON_PID

kill -INT "$VINS_PID" 2>/dev/null || true
sleep 2
kill -TERM "$VINS_PID" 2>/dev/null || true
wait "$VINS_PID" 2>/dev/null || true
unset VINS_PID

kill -INT "$REC_PID" 2>/dev/null || true
wait "$REC_PID" 2>/dev/null || true
unset REC_PID

echo "end=$(date -Iseconds)"
echo "=== RECORDER LOG ==="
cat "$OUT_DIR/recorder.log"
echo "=== OUTPUT FILES ==="
ls -lh "$OUT_DIR"
