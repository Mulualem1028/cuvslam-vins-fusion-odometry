#!/usr/bin/env bash
set -euo pipefail

# Step 6: Launch VINS-Fusion stereo+IMU + RViz2 + EuRoC MH_01_easy bag playback.
# Usage: ~/odometry_project/scripts/run_mh01_rviz.sh [rate] [log_dir] [config]
# Does NOT record trajectories or overwrite Step 4 results.

RATE="${1:-0.5}"
LOG_DIR="${2:-/tmp/mh01_rviz}"
CONFIG="${3:-$HOME/odometry_project/config/euroc_stereo_imu_config_mh01.yaml}"
RVIZ_CONFIG="$HOME/odometry_project/config/mh01.rviz"
BAG_DIR="$HOME/odometry_project/data/euroc_mh01/MH_01_easy_ros2"
VINS_BIN="$HOME/odometry_project/ws/install/vins_fusion_ros2/lib/vins_fusion_ros2/vins_fusion_ros2_node"

mkdir -p "$LOG_DIR"
rm -f "$LOG_DIR/vins_node.log" "$LOG_DIR/rviz2.log" "$LOG_DIR/bag_play.log" "$LOG_DIR/sys_usage.log"

set +u
source /opt/ros/humble/setup.bash
source "$HOME/odometry_project/ws/install/setup.bash"
set -u

STOPPING=0
cleanup() {
  STOPPING=1
  for p in "${MON_PID:-}" "${BAG_PID:-}" "${RVIZ_PID:-}" "${VINS_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -INT "$p" 2>/dev/null || true
    fi
  done
  sleep 1
  for p in "${MON_PID:-}" "${BAG_PID:-}" "${RVIZ_PID:-}" "${VINS_PID:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill -TERM "$p" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "=== run_mh01_rviz.sh ==="
echo "rate=$RATE"
echo "config=$CONFIG"
echo "rviz_config=$RVIZ_CONFIG"
echo "bag=$BAG_DIR"
echo "log_dir=$LOG_DIR"
echo "start=$(date -Iseconds)"

# Launch vins_fusion_ros2_node binary directly so cleanup stops it cleanly (no orphan child)
"$VINS_BIN" \
  --ros-args -p use_sim_time:=true -p config_file:="$CONFIG" \
  > "$LOG_DIR/vins_node.log" 2>&1 &
VINS_PID=$!

# Start RViz2 with saved config
rviz2 -d "$RVIZ_CONFIG" --ros-args -p use_sim_time:=true \
  > "$LOG_DIR/rviz2.log" 2>&1 &
RVIZ_PID=$!

# Wait for node and RViz2 to initialize under WSLg and complete DDS discovery
sleep 5
if ! kill -0 "$VINS_PID" 2>/dev/null; then
  echo "ERROR: vins_fusion_ros2_node exited early!"
  cat "$LOG_DIR/vins_node.log"
  exit 1
fi
if ! kill -0 "$RVIZ_PID" 2>/dev/null; then
  echo "ERROR: rviz2 exited early!"
  cat "$LOG_DIR/rviz2.log"
  exit 1
fi

# Lightweight CPU/RAM monitor (every 2 s)
(
  echo "timestamp,vins_cpu_pct,vins_rss_kb,rviz_cpu_pct,rviz_rss_kb,mem_used_mb,mem_avail_mb"
  while true; do
    ts=$(date +%H:%M:%S)
    v_line=$(ps -p "$VINS_PID" -o %cpu=,rss= --no-headers | xargs || true)
    r_line=$(ps -p "$RVIZ_PID" -o %cpu=,rss= --no-headers | xargs || true)
    [ -z "$v_line" ] && v_line="DEAD DEAD"
    [ -z "$r_line" ] && r_line="DEAD DEAD"
    v_cpu=$(echo "$v_line" | awk '{print $1}')
    v_rss=$(echo "$v_line" | awk '{print $2}')
    r_cpu=$(echo "$r_line" | awk '{print $1}')
    r_rss=$(echo "$r_line" | awk '{print $2}')
    mem_used=$(free -m | awk '/^Mem:/ {print $3}')
    mem_avail=$(free -m | awk '/^Mem:/ {print $7}')
    echo "$ts,$v_cpu,$v_rss,$r_cpu,$r_rss,$mem_used,$mem_avail"
    sleep 2
  done
) > "$LOG_DIR/sys_usage.log" 2>&1 &
MON_PID=$!

# Play bag at requested rate
echo "Playing bag at rate $RATE (RViz2 will stay open after bag finishes until closed or Ctrl+C)..."
ros2 bag play "$BAG_DIR" --clock --rate "$RATE" > "$LOG_DIR/bag_play.log" 2>&1 &
BAG_PID=$!
wait "$BAG_PID" || true
unset BAG_PID

if [ "$STOPPING" -eq 0 ]; then
  echo "Bag playback finished at $(date -Iseconds). Keep exploring RViz2, or close RViz2 / press Ctrl+C to stop."
  while kill -0 "$RVIZ_PID" 2>/dev/null; do
    sleep 1
  done
  echo "RViz2 closed at $(date -Iseconds). Exiting."
fi
