# Odometry from Papers to Real Data (Combination 17)

Engineering workspace for replicating **VINS-Fusion** (Paper 9) in ROS 2 Humble on CPU-only WSL2 (Ubuntu 22.04), using:
- VINS-Fusion ROS 2 port: `https://github.com/yangfuyuan/vins_fusion_ros2`
- Evaluation tool: `https://github.com/MichaelGrupp/evo`

(Paper 7, cuVSLAM, requires an NVIDIA GPU and is not run on this machine.)

## Repository Layout

- `README.md` — reproduction instructions (kept up to date per step)
- `SETUP.md` — exact versions, sources, commit hashes, and parameter changes
- `LOG.md` — append-only log of failures, diagnoses, and fixes/attempts
- `config/` — configuration files and modified parameters
- `scripts/` — runnable scripts to reproduce experiments and plots
- `results/` — raw trajectory outputs, `evo` outputs, and plots
- `docs/` — reference notes, paper sequence tables, `report_facts.md`, `part5_howto.md`

## Environment & Fresh-Clone Prerequisite

- Place/clone this repository at `~/odometry_project` (scripts default to `$HOME/odometry_project`; `eval_mh01.sh` also accepts `PROJ_DIR`).
- Windows host with WSL2 distro **`Ubuntu-22.04`** (note: default WSL distro on this host is Ubuntu 26.04, so always target `Ubuntu-22.04` via `wsl -d Ubuntu-22.04`)
- CPU-only (Intel i5-8365U, 4 cores / 8 logical threads, 7.7 GiB RAM, no NVIDIA GPU)
- Build with `colcon build --parallel-workers 2` to avoid exhausting RAM

## Reproduction — Step 1 (ROS 2 Humble Environment)

1. Ensure the ROS 2 Humble apt repository (`http://packages.ros.org/ros2/ubuntu jammy main`) and keyring (`/usr/share/keyrings/ros-archive-keyring.gpg`) are configured following the official ROS 2 Humble Debian-package guide (`https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html`).
2. Install ROS 2 Humble desktop (includes `libopencv-dev` and `libeigen3-dev`), dev tools, and pip:
   ```bash
   sudo apt update
   sudo apt install -y ros-humble-desktop ros-dev-tools python3-pip
   ```
3. Add ROS 2 setup to `~/.bashrc`:
   ```bash
   echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
   source /opt/ros/humble/setup.bash
   ```
4. Install `evo` (which also installs `rosbags` and `Pillow`, needed by `euroc_zip_to_ros2bag.py`):
   ```bash
   pip install evo
   pip install "numpy>=1.23,<1.25"   # required for Ubuntu 22.04 scipy 1.8.0 & ROS 2 Humble ABI
   ```
5. Verify installation:
   ```bash
   echo $ROS_DISTRO                                     # expects: humble
   dpkg -l ros-humble-desktop ros-humble-ros2cli        # ros2cli 0.18.20 has no --version flag
   python3 -c "import colcon_core; print(colcon_core.__version__)"
   python3 -c "import evo; print(evo.__version__)"
   ```
6. Run the demo talker and listener in two terminals:
   ```bash
   ros2 run demo_nodes_cpp talker
   ros2 run demo_nodes_cpp listener
   ```
7. Launch `rviz2` to verify WSLg rendering:
   ```bash
   rviz2
   ```

> **Current status:** Steps 1–10 complete (`ros-humble-desktop`, `ros-dev-tools`, `evo` with pinned `numpy==1.24.4`, `vins_fusion_ros2` build, EuRoC `MH_01_easy` bag, headless runs at rates `1.0` and `0.5`, `evo` evaluation, RViz2 script, `docs/report_facts.md`, Part 5 monocular+IMU pipeline tested on synthetic data, and Step 10 verification audit).

## Reproduction — Step 2 (Source Code & EuRoC `MH_01_easy` Data)

Both `ws/src/vins_fusion_ros2/` and `data/` are gitignored and must be fetched locally on a fresh clone.

1. Clone `vins_fusion_ros2` at the recorded commit:
   ```bash
   mkdir -p ~/odometry_project/ws/src
   cd ~/odometry_project/ws/src
   git clone https://github.com/yangfuyuan/vins_fusion_ros2.git
   cd vins_fusion_ros2
   git checkout 0cdd0224b210ec40fdd951eca8a1973c18a7dc26
   ```
2. Install missing C++ dependencies (required before building in Step 3):
   ```bash
   sudo apt-get install -y libgoogle-glog-dev libceres-dev
   ```
3. Download `MH_01_easy.zip` (official ETH Zurich Research Collection, DOI `10.3929/ethz-b-000690084`; stdlib Python only) and extract ground-truth CSVs:
   ```bash
   python3 ~/odometry_project/scripts/download_euroc_mh01.py
   ```
4. Convert `MH_01_easy.zip` to a ROS 2 Humble sqlite3 bag (requires `numpy`, `Pillow`, and `rosbags`, installed via `evo` in Step 1; add `--overwrite` if regenerating):
   ```bash
   python3 ~/odometry_project/scripts/euroc_zip_to_ros2bag.py \
     --src ~/odometry_project/data/euroc_mh01/MH_01_easy.zip \
     --dst ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2
   ```
5. Verify the bag (expects `47283` messages across `/cam0/image_raw`, `/cam1/image_raw`, `/imu0`, `/leica/position`):
   ```bash
   ros2 bag info ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2
   ```

## Reproduction — Step 3 (Build `vins_fusion_ros2`)

```bash
source /opt/ros/humble/setup.bash
cd ~/odometry_project/ws
colcon build --symlink-install --parallel-workers 2 \
  --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
ros2 pkg list | grep -i vins   # expects: vins_fusion_ros2
```

Unchanged baseline EuRoC config and calibration files (`euroc_stereo_imu_config.yaml`, `euroc_mono_imu_config.yaml`, `cam0_mei.yaml`, `cam1_mei.yaml`) plus the Step 4/6 configs (`euroc_stereo_imu_config_mh01.yaml`, `mh01.rviz`) are already committed in `config/`. No source patches were required.

## Reproduction — Step 4 (Headless Stereo+IMU Run on `MH_01_easy`)

`config/euroc_stereo_imu_config_mh01.yaml` differs from `euroc_stereo_imu_config.yaml` only in `output_path`, which is set to `/home/zbook/odometry_project/results/mh01_stereo_imu`. If your username differs from `zbook`, update it first:

```bash
sed -i "s|/home/zbook|$HOME|g" ~/odometry_project/config/euroc_stereo_imu_config_mh01.yaml
```

Then run (scripts source ROS 2 Humble and the workspace overlay internally, and overwrite existing outputs in `<out_dir>`):

```bash
# Playback rate 1.0 (baseline real-time check; CPU-bound, skips frames)
~/odometry_project/scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu

# Playback rate 0.5 (recommended on i5-8365U CPU-only)
~/odometry_project/scripts/run_mh01.sh 0.5 ~/odometry_project/results/mh01_stereo_imu_rate05
```

Note: `vins_fusion_ros2` leaves `vio.csv` empty (0 bytes inside `output_path` from the YAML config), so `run_mh01.sh` launches `scripts/record_odom.py` to record `/odometry` (`nav_msgs/msg/Odometry`) into `<out_dir>/vio_tum.txt` and `<out_dir>/odom_recorded.csv`.

## Reproduction — Step 5 (Trajectory Evaluation with `evo`)

```bash
~/odometry_project/scripts/eval_mh01.sh
# Or for a clone at another location:
#   PROJ_DIR=/path/to/clone /path/to/clone/scripts/eval_mh01.sh
```

This converts `data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv` to `results/gt_mh01_tum.txt`, checks timestamp overlap (`results/timestamp_overlap.txt`, `results/traj_info.txt`), evaluates both `rate05` (main) and `rate10` (comparison) with SE(3) Umeyama alignment (`-a`, no scale correction), `--t_max_diff 0.01`, and `--delta 1 --delta_unit m --all_pairs` for RPE, saves text outputs (`ape_mh01_*.txt`, `rpe_trans_mh01_*.txt`, `rpe_rot_mh01_*.txt`) and `.zip` archives (gitignored) in `results/`, and saves 28 PNG plots in `results/plots/` using `MPLBACKEND=Agg` and a temporary `sitecustomize.py` shim for the Ubuntu 22.04 dual-matplotlib `mpl_toolkits` collision.

## Reproduction — Step 6 (RViz2 Visualization under WSLg)

Requires WSLg (`DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0` inside `Ubuntu-22.04`).

```bash
# Default rate 0.5 (~6 min 20 s bag playback; matches Step 4 config)
~/odometry_project/scripts/run_mh01_rviz.sh

# Optional lower rate 0.3 (~10 min 30 s; lower CPU while screen-recording)
~/odometry_project/scripts/run_mh01_rviz.sh 0.3
```

Starts `vins_fusion_ros2_node` directly (no `ros2 run` wrapper, so shutdown leaves no orphan process), `rviz2` with `config/mh01.rviz` (showing `/path`, `/odometry`, `TF`, `/point_cloud`, `/margin_cloud`, `/keyframe_point`, and `/image_track`), and `ros2 bag play --clock`. Logs go to `/tmp/mh01_rviz` and no trajectories are recorded or overwritten. Close RViz2 or press `Ctrl+C` in the terminal to stop all processes cleanly.

## Reproduction — Steps 8–9 (Part 5 Monocular + IMU Phone Pipeline)

Prepared and verified on synthetic data only (no real handheld recording yet). See **`docs/part5_howto.md`** for the full checklist.

1. **Calibrate camera from checkerboard images** (`PINHOLE` YAML matching `vins_fusion_ros2`):
   ```bash
   python3 ~/odometry_project/scripts/calibrate_camera.py \
     --images /path/to/checkerboard_images \
     --cols 9 --rows 6 --square-size 0.025 \
     --out ~/odometry_project/config/own_cam0_pinhole.yaml
   ```
   (`--allow-k3` estimates `k3`, though `vins_fusion_ros2`'s `PINHOLE` model reads only `k1, k2, p1, p2`.)
2. **Inspect (and if needed convert) the phone IMU CSV** (`timestamp,gx,gy,gz,ax,ay,az`):
   ```bash
   python3 ~/odometry_project/scripts/check_imu_csv.py /path/to/imu.csv
   # Example unit conversion if warned:
   #   --g-to-ms2 --deg-to-rad --flip-accel --out /path/to/imu_clean.csv
   ```
3. **Run the full pipeline** (converts video + IMU CSV to a ROS 2 bag with optional `--imu-offset`, prepares a run config from `config/own_mono_imu_config.yaml` with `imu: 1`, `estimate_extrinsic: 2`, `estimate_td: 1`, launches `vins_fusion_ros2_node` and `record_odom.py`, plays at `--rate 0.5` by default, optionally opens RViz2 with `--rviz`, and computes closed-loop end-point error):
   ```bash
   ~/odometry_project/scripts/run_own.sh \
     /path/to/recording.mp4 \
     /path/to/imu_clean.csv \
     ~/odometry_project/config/own_cam0_pinhole.yaml \
     --imu-offset <t_tap_video_minus_t_tap_imu>
   # Outputs go to ~/odometry_project/results/own/ (override with --out, --rate, --rviz)
   ```
4. **Standalone tools** (also called by `run_own.sh`):
   - `scripts/video_to_ros2bag.py --video ... --imu-csv ... --imu-offset ... --dst ...`
   - `scripts/end_point_error.py /path/to/vio_tum.txt`
