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
- `docs/` — reference notes, paper sequence tables, etc.

## Environment

- Windows host with WSL2 distro **`Ubuntu-22.04`** (note: default WSL distro on this host is Ubuntu 26.04, so always target `Ubuntu-22.04`)
- CPU-only (Intel i5-8365U, 4 cores / 8 logical threads, 7.7 GiB RAM, no NVIDIA GPU)
- Build with `colcon build --parallel-workers 2` to avoid exhausting RAM

## Reproduction — Step 1 (ROS 2 Humble Environment)

1. Ensure the ROS 2 Humble apt repository (`http://packages.ros.org/ros2/ubuntu jammy main`) and keyring (`/usr/share/keyrings/ros-archive-keyring.gpg`) are configured following the official ROS 2 Humble Debian-package guide.
2. Install ROS 2 Humble desktop, dev tools, and pip:
   ```bash
   sudo apt update
   sudo apt install -y ros-humble-desktop ros-dev-tools python3-pip
   ```
3. Add ROS 2 setup to `~/.bashrc`:
   ```bash
   echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
   source /opt/ros/humble/setup.bash
   ```
4. Install `evo`:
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

> **Current status (Step 1):** Complete (`ros-humble-desktop`, `ros-dev-tools`, `colcon`, `rosdep`, `pip`, `evo` with pinned `numpy==1.24.4`, `~/.bashrc`, talker/listener, and headless `rviz2` check passed).

## Reproduction — Step 2 (Source Code & EuRoC `MH_01_easy` Data)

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
3. Download `MH_01_easy.zip` (official ETH Zurich Research Collection, DOI `10.3929/ethz-b-000690084`) and extract ground-truth CSVs:
   ```bash
   python3 ~/odometry_project/scripts/download_euroc_mh01.py
   ```
4. Convert `MH_01_easy.zip` to a ROS 2 Humble sqlite3 bag:
   ```bash
   python3 ~/odometry_project/scripts/euroc_zip_to_ros2bag.py \
     --src ~/odometry_project/data/euroc_mh01/MH_01_easy.zip \
     --dst ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2
   ```
5. Verify the bag:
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
ros2 pkg list | grep -i vins
```

Unchanged baseline EuRoC config and calibration files (`euroc_stereo_imu_config.yaml`, `euroc_mono_imu_config.yaml`, `cam0_mei.yaml`, `cam1_mei.yaml`) are stored in `config/`. No source patches were required.

## Reproduction — Step 4 (Headless Stereo+IMU Run on `MH_01_easy`)

```bash
# Playback rate 1.0 (baseline real-time check; CPU-bound, skips frames)
~/odometry_project/scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu

# Playback rate 0.5 (recommended on i5-8365U CPU-only)
~/odometry_project/scripts/run_mh01.sh 0.5 ~/odometry_project/results/mh01_stereo_imu_rate05
```

Note: `vins_fusion_ros2` leaves `vio.csv` empty, so `run_mh01.sh` launches `scripts/record_odom.py` to record `/odometry` (`nav_msgs/msg/Odometry`) into `vio_tum.txt` and `odom_recorded.csv`.

## Reproduction — Step 5 (Trajectory Evaluation with `evo`)

```bash
~/odometry_project/scripts/eval_mh01.sh
```

This converts `data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv` to `results/gt_mh01_tum.txt`, checks timestamp overlap, evaluates both `rate05` (main) and `rate10` (comparison) with SE(3) Umeyama alignment (`-a`, no scale correction) and `delta = 1 m --all_pairs` for RPE, saves text outputs and `.zip` archives (gitignored) in `results/`, and saves PNG plots in `results/plots/` using `MPLBACKEND=Agg`.

## Reproduction — Step 6 (RViz2 Visualization under WSLg)

```bash
# Default rate 0.5 (~6 min 20 s bag playback; matches Step 4 config)
~/odometry_project/scripts/run_mh01_rviz.sh

# Optional lower rate 0.3 (~10 min 30 s; lower CPU while screen-recording)
~/odometry_project/scripts/run_mh01_rviz.sh 0.3
```

Starts `vins_fusion_ros2_node`, `rviz2` with `config/mh01.rviz` (showing `/path`, `/odometry`, `TF`, `/point_cloud`, `/margin_cloud`, `/keyframe_point`, and `/image_track`), and `ros2 bag play --clock`. Logs go to `/tmp/mh01_rviz` and no trajectories are recorded or overwritten. Close RViz2 or press `Ctrl+C` in the terminal to stop all processes cleanly.
