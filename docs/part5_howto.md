# Part 5 How-To — Monocular + IMU on a Handheld Phone Recording

Short step-by-step checklist. Run all commands inside WSL **`Ubuntu-22.04`**.

## 1. Calibrate the Phone Camera (Checkerboard)

1. Print a flat checkerboard (or display it on a flat matte screen) and measure one square's side length in **meters** (e.g., `0.025`). Count **inner corners** `(cols, rows)` (squares minus 1).
2. Lock focus, zoom, and resolution on your phone camera app (**same** resolution/FOV you will record the walk with; disable video stabilization / OIS / EIS if possible).
3. Capture 15–25 sharp photos (or extract frames from a slow video) covering the whole frame, multiple tilts, and distances.
4. Run calibration and save the YAML into `config/`:
   ```bash
   python3 ~/odometry_project/scripts/calibrate_camera.py \
     --images ~/odometry_project/data/own_calib_imgs \
     --cols 9 --rows 6 --square-size 0.025 \
     --out ~/odometry_project/config/own_cam0_pinhole.yaml
   ```
5. Check the printed RMS / mean L2 reprojection error (target `< ~0.5–1.0 px`) and that `image_width x image_height` matches your recording video.

## 2. Record Video and IMU Together

1. Use an app that logs **raw** gyroscope (`rad/s`) and **raw** accelerometer **including gravity** (`~9.81 m/s^2` at rest) at `>= 100 Hz` (ideally `200 Hz`), such as Sensor Logger / Physics Toolbox / HyperIMU (export CSV columns: `timestamp, gx, gy, gz, ax, ay, az`).
2. Start IMU logging and video recording **at the same resolution and fixed FPS** you calibrated with.
3. **At the start:**
   - Leave the phone **completely still for ~2 seconds** (makes the gravity/units check unambiguous).
   - Give the phone **one sharp tap** (creates a clear spike in gyro and motion bump in video for timestamp alignment).
4. Walk a smooth **closed loop** (return to the exact starting spot and hold still for 1–2 s). Avoid fast pans, pure rotation, and featureless walls. Include some lateral + vertical motion so `estimate_extrinsic: 2` can initialize camera–IMU rotation.
5. Copy `<video>.mp4` and `<imu>.csv` into `~/odometry_project/data/own_run/`.

## 3. Inspect IMU Units & Align Timestamps

1. Check the IMU CSV (sample rate, gaps, units, first-2s `|accel|` magnitude):
   ```bash
   python3 ~/odometry_project/scripts/check_imu_csv.py ~/odometry_project/data/own_run/imu.csv
   ```
   - Fix any warnings before running VINS:
     - If `|accel| ~ 1.0`: add `--g-to-ms2`
     - If gyro looks like `deg/s`: add `--deg-to-rad`
     - If accel sign is inverted: add `--flip-accel`
     - Write cleaned file with `--out ~/odometry_project/data/own_run/imu_clean.csv`
   - If `|accel| ~ 0.0`: gravity was removed — **re-record with raw accelerometer**.
2. Align timestamps using the sharp tap:
   - Find `t_tap_video` (seconds from video frame 0, e.g., frame index / FPS) and `t_tap_imu` (seconds in the IMU CSV where the gyro spike peaks).
   - Compute `offset = t_tap_video - t_tap_imu`. Passing `--imu-offset <offset>` sets `t_imu_aligned = t_imu + offset`. (If `t_tap_video < t_tap_imu`, use `--start-time` to keep timestamps `>= 0`.)
3. Optionally review `config/own_mono_imu_config.yaml` (e.g., IMU noise values for your phone; `run_own.sh` automatically fills `cam0_calib`, `image_width`, `image_height`, `output_path`, and `pose_graph_save_path` into a run copy under `<out>/`).

## 4. Run the Pipeline

```bash
# Headless (default playback rate 0.5, outputs to ~/odometry_project/results/own/)
~/odometry_project/scripts/run_own.sh \
  ~/odometry_project/data/own_run/video.mp4 \
  ~/odometry_project/data/own_run/imu_clean.csv \
  ~/odometry_project/config/own_cam0_pinhole.yaml \
  --imu-offset <offset>

# Optional: open RViz2 (config/mh01.rviz) or adjust playback rate
~/odometry_project/scripts/run_own.sh \
  ~/odometry_project/data/own_run/video.mp4 \
  ~/odometry_project/data/own_run/imu_clean.csv \
  ~/odometry_project/config/own_cam0_pinhole.yaml \
  --imu-offset <offset> --rate 0.5 --rviz
```
(Only pass `--max-width <px>` if your camera YAML was also calibrated at that downscaled width, since intrinsics `fx, fy, cx, cy` are in pixels.)

Outputs in `~/odometry_project/results/own/`:
- `bag/` — converted ROS 2 Humble sqlite3 bag (`/cam0/image_raw`, `/imu0`)
- `own_mono_imu_run.yaml` — exact config used for the run
- `vio_tum.txt`, `odom_recorded.csv` — recorded `/odometry` trajectory
- `vins_node.log`, `recorder.log`, `bag_play.log` — logs
- Terminal prints closed-loop end-point error (`m`), total path length (`m`), and drift (`%` of path) via `scripts/end_point_error.py`.
