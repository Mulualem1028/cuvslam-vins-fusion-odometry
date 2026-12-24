# Setup Log

Exact environment, versions, and commands recorded during setup.

## Host / OS / Hardware (measured 2026-12-22)

- **IMPORTANT — WSL distro:** Always pass `-d Ubuntu-22.04` to every `wsl` command. The default WSL distro (`* Ubuntu`) is Ubuntu 26.04.1 LTS (`resolute`), NOT Ubuntu 22.04.
- OS: `Ubuntu 22.04.5 LTS` (`jammy`)
- Kernel: `Linux Elu 6.18.58.1-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC Tue Oct 27 00:24:11 UTC 2026 x86_64 GNU/Linux`
- Locale: `LANG=en_US.UTF-8`
- CPU: `Intel(R) Core(TM) i5-8365U CPU @ 1.60GHz` (`nproc`: 8 logical threads)
- RAM: `7.7Gi` total, `2.0Gi` swap
- Disk (`/`): `1007G` total, `951G` available
- Display / WSLg: `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, `XDG_RUNTIME_DIR=/run/user/1000`
- OpenGL (`glxinfo -B`): `direct rendering: Yes`, `Accelerated: yes`, `D3D12 (Intel(R) UHD Graphics 620)`, OpenGL core profile `4.1 (Core Profile) Mesa 23.2.1-1ubuntu3.1~22.04.4`

## APT Repository Configuration

- `/etc/apt/sources.list.d/ros2.list`:
  `deb [arch=amd64 signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu jammy main`
- Keyring: `/usr/share/keyrings/ros-archive-keyring.gpg` (1167 bytes, pre-existing from Nov 1)

## Installed Packages & Tool Versions

| Component | Version / Source |
|---|---|
| `ros-humble-desktop` | `0.10.0-1jammy.20260916.003705` (apt; candidate `0.10.0-1jammy.20261123.221435`) |
| `ros-humble-ros2cli` | `0.18.20-1jammy.20260907.215122` (apt) |
| `ros-humble-demo-nodes-cpp` | `0.20.10-1jammy.20260907.223640` (apt) |
| `ros-humble-rviz2` | `11.2.29-1jammy.20260916.003100` (apt) |
| `ros-dev-tools` | `1.0.3` (apt, installed by user via `sudo apt install`) |
| `python3-rosdep` / `rosdep` | `0.27.0-1` / `rosdep --version` → `0.27.0` (apt) |
| `python3-vcstool` | `0.3.0-1` (apt) |
| `python3-colcon-common-extensions` | `0.3.0-100` (apt) |
| `python3-colcon-core` | `0.21.3+upstream-1` (`colcon_core.__version__ == 0.21.3`) |
| `python3-pip` / `pip` | `22.0.2+dfsg-1ubuntu0.7` / `pip 22.0.2` (Python 3.10) |
| `evo` | `1.38.0` (`evo.__version__ == v1.38.0`, user pip at `~/.local/lib/python3.10/site-packages`) |
| `numpy` (user pip, pinned) | `1.24.4` (downgraded from `2.2.6` via `pip install "numpy>=1.23,<1.25"` for SciPy `1.8.0` & ROS 2 Humble ABI compatibility; system `python3-numpy` is `1:1.21.5-1ubuntu22.04.1`) |
| `scipy` (system apt) | `1.8.0-1exp2ubuntu1` |
| `matplotlib` (user pip) | `3.10.9` (shadows system `python3-matplotlib 3.5.1-2build1`; see `LOG.md` `Axes3D` warning) |
| `pandas` (user pip) | `2.3.3` |
| `seaborn` (user pip) | `0.13.2` |
| `rosbags` (user pip) | `0.11.11` |
| `numexpr` (user pip) | `2.14.1` |
| `contourpy` (user pip) | `1.3.2` |
| `build-essential` | `12.9ubuntu3` |
| `g++` | `11.4.0` (`g++ (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0`) |
| `cmake` | `3.22.1` |
| `git` | `2.34.1` |
| `python3` | `3.10.12` |
| `python3-argcomplete` | `1.8.1-1.5` |

## Commands Run (Step 1 completion)

```bash
# User ran interactively:
sudo apt update && sudo apt install -y ros-dev-tools python3-pip

# Assistant ran in Ubuntu-22.04:
pip install evo
pip install "numpy>=1.23,<1.25"
```

## Shell Configuration Changes

- Appended to `~/.bashrc`:
  ```bash
  # ROS 2 Humble setup
  source /opt/ros/humble/setup.bash
  ```
- Verified in interactive shell (`bash -ic 'echo "ROS_DISTRO=$ROS_DISTRO"'`): `ROS_DISTRO=humble`
- Verified `~/.local/bin` is on `PATH` in interactive shell (`evo`, `evo_ape`, `evo_rpe`, `evo_traj`, `evo_res`, `evo_config`, `evo_ipython` installed there).

## Verification Results (Step 1)

- `echo $ROS_DISTRO`: **PASS** (`humble`; `ROS_VERSION=2`, `ROS_PYTHON_VERSION=3`)
- `ros2 --version`: **FAIL (expected CLI limitation in Humble)** — `ros2: error: unrecognized arguments: --version` (exit code 2); version verified via `dpkg -l ros-humble-ros2cli` (`0.18.20-1jammy.20260907.215122`)
- Demo `talker` and `listener`: **PASS** (`Hello World: 1` through `Hello World: 5` published and received)
- `rviz2` under WSLg: **PASS (headless check; user should confirm window visually)** — launched cleanly with `OpenGl version: 4.1 (GLSL 4.1)`, stayed alive until `timeout 8` sent SIGTERM (exit code 124)
- `colcon` version: **PASS** (`colcon_core: 0.21.3`)
- `rosdep --version`: **PASS** (`0.27.0`)
- `pip --version`: **PASS** (`pip 22.0.2 from /usr/lib/python3/dist-packages/pip (python 3.10)`)
- `evo` install & CLI smoke test: **PASS** (`evo` `v1.38.0`; `evo_ape`, `evo_rpe`, `evo_traj`, `evo_res` run cleanly after pinning `numpy==1.24.4`; note `Axes3D` UserWarning from dual matplotlib versions — logged in `LOG.md`)
- `rclpy` & `cv_bridge` import after numpy pin: **PASS** (`rclpy & cv_bridge import OK`)
- `~/odometry_project` layout & git commits: **PASS**

## Git Repositories Used

- None cloned yet (Step 1 only).

## Datasets & Parameter Changes

- None yet (Step 1 only).

## Step 2 — Code & Dataset (2026-12-22)

### Git Repositories Used

| Repository | URL | Branch | Commit Hash | Commit Date | Subject |
|---|---|---|---|---|---|
| `vins_fusion_ros2` | `https://github.com/yangfuyuan/vins_fusion_ros2.git` | `main` | `0cdd0224b210ec40fdd951eca8a1973c18a7dc26` | `2026-03-27` | `docs(readme): update rosbags-convert command usage` |

Cloned into: `~/odometry_project/ws/src/vins_fusion_ros2` (gitignored; not built yet).

### `vins_fusion_ros2` Target & Dependencies

- **Target ROS 2 distro:** ROS 2 Humble (README: "Ubuntu 22.04", "ROS2 humble", "Ported to ROS 2 (Humble and later)")
- **ROS 2 dependencies (`package.xml` / `CMakeLists.txt`):** `ament_cmake`, `rclcpp`, `rcpputils`, `std_msgs`, `geometry_msgs`, `visualization_msgs`, `nav_msgs`, `tf2`, `tf2_ros`, `cv_bridge`, `image_transport`, `message_filters`
  - Verified installed: `ros-humble-rcpputils 2.4.7-1jammy.20260907.193454`, `ros-humble-cv-bridge 3.2.1-1jammy.20260907.220118`, `ros-humble-image-transport 3.1.13-1jammy.20260907.224758`, `ros-humble-message-filters 4.3.20-1jammy.20260907.223809`, `ros-humble-tf2 0.25.24-1jammy.20260915.203746`, `ros-humble-tf2-ros 0.25.24-1jammy.20260915.204410`
- **C++ library dependencies (`vins/CMakeLists.txt` / `README.md`):**
  - OpenCV (`libopencv-dev`): installed `4.5.4+dfsg-9ubuntu4` (README notes CUDA option; CMake uses `find_package(OpenCV REQUIRED)`)
  - Eigen3 (`libeigen3-dev`): installed `3.4.0-2ubuntu2` (README mentions `Eigen-3.3.9`)
  - OpenMP: `find_package(OpenMP REQUIRED)` (provided by `g++ 11.4.0`)
  - Ceres Solver (`libceres-dev`): **NOT INSTALLED** (apt candidate `2.0.0+dfsg1-5`; README mentions `Ceres Solver-2.1.0`)
  - glog (`libgoogle-glog-dev`): **NOT INSTALLED** (apt candidate `0.5.0+really0.4.0-2`)
  - Command for user to run before Step 3 build:
    ```bash
    sudo apt-get install -y libgoogle-glog-dev libceres-dev
    ```
- **Expected input topics (read from config YAML in `src/vins_estimator.cpp`):**
  - `imu_topic`: `/imu0` (`sensor_msgs/msg/Imu`)
  - `image0_topic`: `/cam0/image_raw` (`sensor_msgs/msg/Image`)
  - `image1_topic`: `/cam1/image_raw` (`sensor_msgs/msg/Image`, stereo only when `num_of_cam: 2`)
  - Also subscribes to `/feature_tracker/feature` (`sensor_msgs/msg/PointCloud`)
- **EuRoC configs present in `config/euroc/`:**
  - `euroc_mono_imu_config.yaml` (default in `launch/vins_fusion_ros2.launch.py`, `imu: 1`, `num_of_cam: 1`)
  - `euroc_stereo_imu_config.yaml` (`imu: 1`, `num_of_cam: 2`, `use_gpu: 0`, `use_gpu_acc_flow: 0`, `use_gpu_ceres: 0`)
  - `euroc_stereo_config.yaml` (`imu: 0`, `num_of_cam: 2`, hardcoded `output_path: "/home/tony-ws1/output/"`)
  - Camera calibration files: `cam0_mei.yaml`, `cam1_mei.yaml`, `cam0_pinhole.yaml`, `cam1_pinhole.yaml`
  - Also present in `config/euroc/`: `uzh_davis_config.yaml`

### Dataset: EuRoC MAV `MH_01_easy`

- **Official source:** ETH Zurich Research Collection, *The EuRoC Micro Aerial Vehicle Datasets*, DOI `10.3929/ethz-b-000690084` (`https://www.research-collection.ethz.ch/handle/20.500.11850/690084`)
- **Archive bitstream:** `machine_hall.zip` (`12,683,729,426` bytes) at `https://www.research-collection.ethz.ch/server/api/core/bitstreams/7b2419c1-62b5-4714-b7f8-485e5fe3e5fe/content`
- **Legacy URL status:** `http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset/machine_hall/MH_01_easy/MH_01_easy.bag` timed out (see `LOG.md`)
- **Download method:** `scripts/download_euroc_mh01.py` fetched only member `machine_hall/MH_01_easy/MH_01_easy.zip` via HTTP Range requests (compressed `1,571,131,855` bytes, inflated `1,571,292,346` bytes, CRC32 `0xa1c54dd7` verified OK)
- **Conversion method:** `scripts/euroc_zip_to_ros2bag.py` using `rosbags 0.11.11` (`Writer(version=8, StoragePlugin.SQLITE3)`, `Stores.ROS2_HUMBLE`) — `117.8s`
- **Local files (gitignored under `~/odometry_project/data/euroc_mh01/`):**
  - `MH_01_easy.zip` (`1.5G`)
  - `MH_01_easy_ros2/` (`2.5G`, sqlite3 `.db3`)
  - `mav0/state_groundtruth_estimate0/data.csv` (`6.0M`, `36,383` lines = header + `36,382` 6-DoF poses) + `sensor.yaml` (`489` bytes)
  - `mav0/leica0/data.csv` (`240K`, `3,100` lines = header + `3,099` 3D Leica points) + `sensor.yaml` (`388` bytes)

### `ros2 bag info ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2`

```text
Files:             MH_01_easy_ros2.db3
Bag size:          2.5 GiB
Storage id:        sqlite3
Duration:          187.756000000s
Start:             Jun 24 2014 22:02:58.922881280 (1403636578.922881280)
End:               Jun 24 2014 22:06:06.678881280 (1403636766.678881280)
Messages:          47283
Topic information: Topic: /cam0/image_raw | Type: sensor_msgs/msg/Image | Count: 3682 | Serialization Format: cdr
                   Topic: /cam1/image_raw | Type: sensor_msgs/msg/Image | Count: 3682 | Serialization Format: cdr
                   Topic: /imu0 | Type: sensor_msgs/msg/Imu | Count: 36820 | Serialization Format: cdr
                   Topic: /leica/position | Type: geometry_msgs/msg/PointStamped | Count: 3099 | Serialization Format: cdr
```

## Step 3 — Build `vins_fusion_ros2` (2026-12-22)

### Additional Dependencies Verified Before Build

| Package | Installed Version |
|---|---|
| `libceres-dev` | `2.0.0+dfsg1-5` |
| `libgoogle-glog-dev` | `0.5.0+really0.4.0-2` |
| `libeigen3-dev` | `3.4.0-2ubuntu2` |
| `libopencv-dev` | `4.5.4+dfsg-9ubuntu4` |

### Build Command & Timing

```bash
source /opt/ros/humble/setup.bash
cd ~/odometry_project/ws
colcon build --symlink-install --parallel-workers 2 --cmake-args -DCMAKE_BUILD_TYPE=Release
```

- Start: `2026-12-22T23:24:58+03:00`
- End: `2026-12-22T23:33:08+03:00`
- Total wall time: `490 s` (package build time reported by colcon: `7min 45s`, summary: `7min 48s`)
- Exit code: `0`
- Source modifications / patches: **none** (`ws/src/vins_fusion_ros2` working tree is clean)

### Colcon Output Summary

```text
Starting >>> vins_fusion_ros2
--- stderr: vins_fusion_ros2
(42 compiler warnings, 0 errors: 28 -Wdeprecated-copy, 7 -Wvla, 6 -Wuninitialized, 1 -Wsign-compare)
---
Finished <<< vins_fusion_ros2 [7min 45s]

Summary: 1 package finished [7min 48s]
  1 package had stderr output: vins_fusion_ros2
```

### Post-Build Verification

```text
$ source /opt/ros/humble/setup.bash && source ~/odometry_project/ws/install/setup.bash
$ ros2 pkg list | grep -i vins
vins_fusion_ros2
$ ros2 pkg executables vins_fusion_ros2
vins_fusion_ros2 vins_fusion_ros2_node
```

### Unchanged EuRoC Config Files Copied to `~/odometry_project/config/`

Verified identical via `sha256sum` against `ws/src/vins_fusion_ros2/config/euroc/`:

| File | SHA-256 |
|---|---|
| `euroc_stereo_imu_config.yaml` | `e05307036295c6174a3e69ed771237faf5d3555152fdaff9aa1d3ffd0136dc64` |
| `euroc_mono_imu_config.yaml` | `2aea6be6b5377de1432e14a01f1eb6ccee4fb80c664701cd3b331adf9b2825a8` |
| `cam0_mei.yaml` | `cf80ecac499664460eb52159de38786058c7cfb5eee81ab6489dea37a5d64059` |
| `cam1_mei.yaml` | `2a435db6a6fbd286c0fe0706792af4b08efd4ffdc6b7a22b8b261256d6e49963` |

No parameters have been modified yet.

## Step 4 — Headless Run on EuRoC `MH_01_easy` (2026-12-22)

### Launch & Output Findings (from `vins_fusion_ros2` source)

- Node executable: `vins_fusion_ros2 vins_fusion_ros2_node` (node name `vins_estimator`, uses `rclcpp::executors::MultiThreadedExecutor`).
- Launch parameters: `use_sim_time:=true`, `config_file:=/home/zbook/odometry_project/config/euroc_stereo_imu_config_mh01.yaml`.
- Calibration lookup (`vins/include/vins/estimator/parameters.h`): `cam0_calib` and `cam1_calib` are resolved **relative to the directory containing `config_file`**, so `euroc_stereo_imu_config_mh01.yaml` automatically loads `~/odometry_project/config/cam0_mei.yaml` and `~/odometry_project/config/cam1_mei.yaml`.
- **Important — `vio.csv` is NOT written:** `parameters.h:117-121` opens `output_path + "/vio.csv"` and immediately closes it (`fout.close()`). No code anywhere in `vins_fusion_ros2` writes poses to `vio.csv` (verified: `results/mh01_stereo_imu/vio.csv` is `0` bytes).
- **Published odometry topic recorded instead:** `/odometry` (`nav_msgs/msg/Odometry`, `frame_id: "world"`, `child_frame_id: "body"`, published with queue depth `1` on a `20 ms` wall timer in `src/vins_estimator.cpp`). Recorded via `scripts/record_odom.py` (QoS `RELIABLE`, `KEEP_LAST`, depth `2000`) to:
  - `vio_tum.txt` (TUM format, columns: `# timestamp tx ty tz qx qy qz qw`)
  - `odom_recorded.csv` (columns: `timestamp_ns,tx,ty,tz,qw,qx,qy,qz,vx,vy,vz`)

### Changed Config Parameters

Created copy `config/euroc_stereo_imu_config_mh01.yaml` (original `config/euroc_stereo_imu_config.yaml` left untouched):

| Parameter | Old Value | New Value | Reason |
|---|---|---|---|
| `output_path` | `"~/output/"` | `"/home/zbook/odometry_project/results/mh01_stereo_imu"` | Direct node output path to project results folder (note: `vio.csv` remains 0 bytes) |

All other parameters (including `use_gpu: 0`, `use_gpu_acc_flow: 0`, `use_gpu_ceres: 0`, `multiple_thread: 1`, `freq: 10`, `max_cnt: 150`, etc.) were left unchanged.

### Playback Rate Comparison (Measured)

Script: `scripts/run_mh01.sh <rate> <out_dir>`

| Metric | Rate `1.0` (`results/mh01_stereo_imu/`) | Rate `0.5` (`results/mh01_stereo_imu_rate05/`) |
|---|---|---|
| Start → End | `23:35:55` → `23:39:22` (`3m 27s`) | `23:39:46` → `23:46:29` (`6m 43s`) |
| Poses recorded | `2,095` | `3,173` |
| First timestamp (s) | `1403636580.413555384` | `1403636580.363555670` |
| Last timestamp (s) | `1403636763.813555479` | `1403636763.813555479` |
| Time span (s) | `183.400000` | `183.450000` |
| Duplicates / non-monotonic | `0` | `0` |
| `dt` min / median / max (s) | `0.050000` / `0.050000` / `0.500000` | `0.050000` / `0.050000` / `0.250000` |
| `dt == 0.05 s` count | `1,141` (`54.5%`) | `2,750` (`86.7%`) |
| Gaps `> 0.15 s` / `> 0.25 s` | `137` / `28` | `13` / `0` |
| `vins_fusion_ros2_node` CPU (min / avg / max) | `11.0%` / `359.2%` / `392.0%` | `12.0%` / `291.6%` / `329.0%` |
| `vins_fusion_ros2_node` RSS (min / avg / max) | `70.6` / `160.9` / `183.8 MiB` | `70.4` / `161.7` / `181.1 MiB` |
| System RAM used (min / max) | `1000` / `1298 MiB` | `977` / `1268 MiB` |
| System RAM avail (min / max) | `6323` / `6623 MiB` | `6357` / `6648 MiB` |
| Crashes / dead samples | `0` (`92/92` alive) | `0` (`182/182` alive) |

Note: On both runs `vins_node.log` reported clean initialization (`Initialization complete. Switching to NON_LINEAR mode.`) with no runtime warnings or errors.

## Step 5 — Trajectory Evaluation with `evo` (2026-12-23)

Script: `scripts/eval_mh01.sh` (runs with `MPLBACKEND=Agg` and temporary `sitecustomize.py` shim on `PYTHONPATH` for the dual-matplotlib `mpl_toolkits` collision; see `LOG.md`).

### Evaluation Settings & Exact Commands

- Ground-truth conversion (EuRoC CSV → TUM, timestamps in seconds):
  ```bash
  evo_traj euroc data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv --save_as_tum --no_warnings
  # moved data.tum -> results/gt_mh01_tum.txt (36,382 poses, 80.626 m)
  ```
- Alignment: SE(3) Umeyama without scale correction (`-a`), `--t_max_diff 0.01` (`max_match_diff_ms = 0.000` for both runs).
- RPE mode: `--delta 1 --delta_unit m --all_pairs` (applied identically to both runs and both translation and rotation RPE).
- Commands executed per run (`<tag>` in `{rate05, rate10}`, `<est>` in `{results/mh01_stereo_imu_rate05/vio_tum.txt, results/mh01_stereo_imu/vio_tum.txt}`):
  ```bash
  evo_traj tum <est> --ref results/gt_mh01_tum.txt -a --t_max_diff 0.01 \
    --plot_mode xy --save_plot results/plots/traj_xy_mh01_<tag>.png --no_warnings
  evo_traj tum <est> --ref results/gt_mh01_tum.txt -a --t_max_diff 0.01 \
    --plot_mode xz --save_plot results/plots/traj_xz_mh01_<tag>.png --no_warnings
  evo_ape tum results/gt_mh01_tum.txt <est> -a -r trans_part --t_max_diff 0.01 \
    --plot_mode xy --plot_x_dimension seconds \
    --save_plot results/plots/ape_mh01_<tag>.png \
    --save_results results/ape_mh01_<tag>.zip --no_warnings -v
  evo_rpe tum results/gt_mh01_tum.txt <est> -a -r trans_part --delta 1 --delta_unit m --all_pairs \
    --t_max_diff 0.01 --plot_mode xy --plot_x_dimension seconds \
    --save_plot results/plots/rpe_trans_mh01_<tag>.png \
    --save_results results/rpe_trans_mh01_<tag>.zip --no_warnings -v
  evo_rpe tum results/gt_mh01_tum.txt <est> -a -r angle_deg --delta 1 --delta_unit m --all_pairs \
    --t_max_diff 0.01 --plot_mode xy --plot_x_dimension seconds \
    --save_plot results/plots/rpe_rot_mh01_<tag>.png \
    --save_results results/rpe_rot_mh01_<tag>.zip --no_warnings -v
  ```

### Summary Metrics (SE(3) Umeyama, no scale; RPE `delta = 1 m`, `--all_pairs`)

- Ground truth path length: `80.626212 m` (`36,382` poses, `181.905 s`).
- Matched poses (`t_max_diff = 0.01 s`, `max_match_diff = 0.000 ms`):
  - `rate05` (MAIN): `3,153 / 3,173` (`7` before GT, `13` after GT); path length `78.128880 m` full (`77.747 m` matched); `3,079` RPE pairs.
  - `rate10` (comparison): `2,077 / 2,095` (`4` before GT, `14` after GT); path length `77.902126 m` full (`77.519 m` matched); `2,024` RPE pairs.
- Note: `.zip` result archives are generated locally under `results/` by `scripts/eval_mh01.sh` and gitignored by `*.zip`.

## Step 6 — RViz2 Visualization Setup (2026-12-24)

- Script: `scripts/run_mh01_rviz.sh [rate] [log_dir] [config]` (default `rate=0.5`, `log_dir=/tmp/mh01_rviz`, `config=config/euroc_stereo_imu_config_mh01.yaml` — same estimator config as Step 4; does NOT record trajectories or overwrite Step 4 results).
- RViz config: `config/mh01.rviz` (derived from `ws/src/vins_fusion_ros2/config/vins_rviz_config.rviz`; Fixed Frame `world`, `Frame Rate: 15`, window `1600x900`).
- Live `ros2 topic list -t` verified during WSLg smoke test:
  - Estimator-published topics: `/path` (`nav_msgs/msg/Path`), `/odometry` (`nav_msgs/msg/Odometry`), `/imu_propagate` (`nav_msgs/msg/Odometry`), `/keyframe_pose` (`nav_msgs/msg/Odometry`), `/image_track` (`sensor_msgs/msg/Image`), `/point_cloud` (`sensor_msgs/msg/PointCloud`), `/margin_cloud` (`sensor_msgs/msg/PointCloud`), `/keyframe_point` (`sensor_msgs/msg/PointCloud`), `/tf` (`tf2_msgs/msg/TFMessage`: `world -> body -> camera`).
  - Bag/other topics: `/cam0/image_raw`, `/cam1/image_raw`, `/imu0`, `/leica/position`, `/clock`, `/feature_tracker/feature`.
- Displays in `config/mh01.rviz`:
  - Enabled: `Grid`, `TF` (`world`, `body`, `camera`), `Path` (`/path`), `Odometry` (`/odometry`, `Keep: 1` arrow), `PointCloud (current)` (`/point_cloud`), `PointCloud (margin)` (`/margin_cloud`), `PointCloud (keyframe)` (`/keyframe_point`), `Image (track)` (`/image_track`).
  - Disabled by default: `Image (cam0 raw)` (`/cam0/image_raw`).
  - Removed vs upstream: `/camera_pose_visual` (not published by `vins_fusion_ros2_node`).
- WSLg verification (`DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, OpenGL `4.1 (GLSL 4.1)` on `1920x1080`):
  - `rate=0.5` (default, `~6m 16s` bag playback): `vins_fusion_ros2_node` `283%–292%` CPU, `rviz2` `46.8%–48.7%` CPU, `/path` grew (`32 -> 136`, `13.96 Hz` sim early; `1070 -> 1134`, `12.87 Hz` sim active flight).
  - `rate=0.3` (optional lower-CPU, `~10m 26s` bag playback): `vins_fusion_ros2_node` `156%–195%` CPU, `rviz2` `40.7%–42.1%` CPU, `/path` `63 -> 141` (`18.80 Hz` sim).
  - Clean shutdown verified (`SIGTERM` leaves zero orphan `vins_fusion_ros2_node`, `rviz2`, or `ros2 bag play` processes).

## Step 8 — Part 5 Handheld Camera Tools (2026-12-24)

No real handheld recording exists yet; tools were prepared and verified on synthetic test data only (temporary files created under `/tmp` and deleted automatically). No `sudo` or extra packages were required (`cv2 4.5.4`, `numpy 1.24.4`, `rosbags 0.11.11` already installed).

### New Scripts & Config Template

- `scripts/calibrate_camera.py` — OpenCV checkerboard calibration (`cv2.findChessboardCorners`, `cv2.cornerSubPix`, `cv2.calibrateCamera` with `CALIB_FIX_K3` by default so the 4 distortion coefficients match `vins_fusion_ros2`'s `PinholeCamera.cc`; optional `--allow-k3`). Prints `K`, distortion coeffs, RMS and mean L2 reprojection error, writes `%YAML:1.0` `PINHOLE` YAML matching `ws/src/vins_fusion_ros2/config/euroc/cam0_pinhole.yaml`, and re-opens the written YAML with `cv2.FileStorage` to confirm validity.
- `scripts/video_to_ros2bag.py` — converts video to ROS 2 Humble sqlite3 bag (`Writer(version=8, StoragePlugin.SQLITE3)`, `Stores.ROS2_HUMBLE`) with `/cam0/image_raw` (`sensor_msgs/msg/Image`, `mono8`, timestamps derived from FPS). Optionally reads `--imu-csv` (`timestamp, gx, gy, gz, ax, ay, az`) and writes interleaved `/imu0` (`sensor_msgs/msg/Imu`), with `--imu-time-unit {auto,s,ms,us,ns}`, `--fps`, `--start-time`, `--max-width`, and `--overwrite`.
- `scripts/end_point_error.py` — reads a TUM format trajectory and prints pose count, duration, start/end positions, `(dx, dy, dz)`, closed-loop end-point error (`m`), total path length (`m`), and error as `%` of path length (optional `--json`).
- `config/own_mono_config.yaml` — monocular template derived from `config/euroc_mono_imu_config.yaml`. Note: `vins_fusion_ros2` has no `isMonoWithoutImu()` initialization branch (see `LOG.md`).

### Parameter Differences: `config/own_mono_config.yaml` vs `config/euroc_mono_imu_config.yaml`

| Parameter | Old Value (`euroc_mono_imu_config.yaml`) | New Value (`own_mono_config.yaml`) | Reason |
|---|---|---|---|
| `imu` | `1` | `0` | Default template with no IMU (see `LOG.md` limitation) |
| `output_path` | `"~/output/"` | `"/home/zbook/odometry_project/results/own_mono"` | Project results folder placeholder (`# TODO:`) |
| `cam0_calib` | `"cam0_mei.yaml"` | `"own_cam0_pinhole.yaml"` | Pinhole YAML filename resolved relative to `config/` (`# TODO:`) |
| `cam1_calib` | `"cam1_mei.yaml"` | commented out | Unused when `num_of_cam: 1` |
| `image_width` | `752` | `640` | Placeholder resolution (`# TODO:`) |
| `image_height` | `480` | `480` (marked `# TODO:`) | Placeholder resolution |
| `use_gpu`, `use_gpu_acc_flow`, `use_gpu_ceres` | absent | `0`, `0`, `0` | Explicitly disabled for CPU-only WSL2 (matches stereo config) |
| `body_T_cam0` | EuRoC 4x4 camera-in-IMU matrix | 4x4 identity matrix | Placeholder when `imu: 0` (`# TODO:` if `imu: 1`) |
| `pose_graph_save_path` | `"~/output/pose_graph/"` | `"/home/zbook/odometry_project/results/own_mono/pose_graph/"` | Project results folder placeholder (`# TODO:`) |

All other parameters (`num_of_cam: 1`, `imu_topic`, `image0_topic`, `image1_topic`, `estimate_extrinsic: 0`, `multiple_thread: 1`, `max_cnt: 150`, `min_dist: 30`, `freq: 10`, `F_threshold: 1.0`, `show_track: 1`, `flow_back: 1`, `max_solver_time: 0.04`, `max_num_iterations: 8`, `keyframe_parallax: 10.0`, `acc_n`, `gyr_n`, `acc_w`, `gyr_w`, `g_norm`, `estimate_td: 0`, `td: 0.0`, `load_previous_pose_graph: 0`, `save_image: 1`) are unchanged. Validated readable by `cv2.FileStorage`.

### Synthetic Verification Results (2026-12-24)

- `scripts/video_to_ros2bag.py` (video only, synthetic `640x480` `20 FPS` MJPG `.avi`, `30` frames): `0.21s`, `ros2 bag info` confirmed `30` msgs on `/cam0/image_raw`, duration `1.450 s`, `8.8 MiB`, `sqlite3`.
- `scripts/video_to_ros2bag.py` (video + synthetic `200 Hz` IMU CSV, `300` rows): `0.24s`, `ros2 bag info` confirmed `330` msgs (`30` `/cam0/image_raw`, `300` `/imu0`), duration `1.495 s`, `8.9 MiB`. `rosbags` read-back confirmed `mono8`, `640x480`, `step=640`, `307200` bytes/frame, `dt_cam = 50.0 ms` (`0.0..1.45 s`), `dt_imu = 5.0 ms` (`0.0..1.495 s`).
- `scripts/end_point_error.py`:
  - Synthetic 5-pose loop (`(0,0,0)->(10,0,0)->(10,10,0)->(0,10,0)->(0.3,0.4,0)`): `End-point error = 0.500000 m`, `Path length = 39.604686 m`, `Error = 1.2625%` (exact match to analytical values).
  - Read-only sanity check on `results/mh01_stereo_imu_rate05/vio_tum.txt`: `3,173` poses, `End-point error = 0.526662 m`, `Path length = 78.128880 m`, `Error = 0.6741%`.
- `scripts/calibrate_camera.py` (8 synthetic warped `640x480` checkerboard images, `7x5` inner corners, `square_size=0.025 m`, true `fx=fy=500, cx=320, cy=240, k1=-0.10, k2=0.02, p1=p2=0`): `8/8` detected, recovered `fx=500.136723`, `fy=500.002520`, `cx=319.629893`, `cy=240.290959`, `k1=-0.10338816`, `k2=0.03085703`, RMS reprojection error `0.172361 px`, mean L2 `0.137755 px`; output YAML re-opened cleanly with `cv2.FileStorage`.

## Step 9 — Part 5 Monocular + IMU Pipeline (2026-12-24)

Replaced `config/own_mono_config.yaml` (no-IMU template, removed via `git rm`) with `config/own_mono_imu_config.yaml` (`imu: 1, num_of_cam: 1`). Verified in `vins_fusion_ros2` source: `ExtrinsicEstimationMode::INITIALIZE = 2` (`parameters.h:32`, `estimator.cpp:412-422`) and `estimate_td: 1` (`parameters.h:173, 208`) are both supported.

### New / Updated Files

- `config/own_mono_imu_config.yaml` — monocular + IMU template derived from `config/euroc_mono_imu_config.yaml`.
- `scripts/check_imu_csv.py` — inspects IMU CSV (`timestamp,gx,gy,gz,ax,ay,az`): sample rate, `dt` min/median/max, monotonicity, gaps (`> 2.5x median dt`), first-2s `|accel|` magnitude, unit guesses & warnings, and optional conversion (`--g-to-ms2`, `--deg-to-rad`, `--flip-accel`, `--time-unit`, `--out`).
- `scripts/video_to_ros2bag.py` — added `--imu-offset <sec>` (`t_imu_aligned = t_imu + imu_offset`), negative-timestamp/overlap warnings, and tap-alignment docstring.
- `scripts/run_own.sh <video> <imu.csv> <camera_yaml>` — runs `check_imu_csv.py`, converts via `video_to_ros2bag.py`, writes a run config copying `<camera_yaml>` alongside it, launches `vins_fusion_ros2_node` directly (no `ros2 run` wrapper), records `/odometry` to `<out>/vio_tum.txt`, optionally launches `rviz2 -d config/mh01.rviz` (`--rviz`), plays the bag at `--rate` (default `0.5`), and runs `scripts/end_point_error.py` if `>= 2` poses were recorded.
- `docs/part5_howto.md` — concise checklist for calibration, recording with tap sync, IMU checking, and running `run_own.sh`.

### Parameter Differences: `config/own_mono_imu_config.yaml` vs `config/euroc_mono_imu_config.yaml`

| Parameter | Old Value (`euroc_mono_imu_config.yaml`) | New Value (`own_mono_imu_config.yaml`) | Reason |
|---|---|---|---|
| `output_path` | `"~/output/"` | `"/home/zbook/odometry_project/results/own"` | Project results folder (`# TODO:`) |
| `cam0_calib` | `"cam0_mei.yaml"` | `"own_cam0_pinhole.yaml"` | Pinhole calibration YAML filename (`# TODO:`) |
| `cam1_calib` | `"cam1_mei.yaml"` | commented out | Unused when `num_of_cam: 1` |
| `image_width` | `752` | `640` | Placeholder resolution (`# TODO:`) |
| `image_height` | `480` | `480` (marked `# TODO:`) | Placeholder resolution |
| `use_gpu`, `use_gpu_acc_flow`, `use_gpu_ceres` | absent | `0`, `0`, `0` | Explicitly disabled for CPU-only WSL2 |
| `estimate_extrinsic` | `0` | `2` | Online rotation calibration for unknown phone camera–IMU transform |
| `body_T_cam0` | EuRoC 4x4 matrix | 4x4 identity matrix | Neutral initial guess (code uses `I, 0` when `estimate_extrinsic: 2`) |
| `g_norm` | `9.81007` | `9.81` | Standard gravity magnitude (`# TODO:` optional local `g`) |
| `estimate_td` | `0` | `1` | Online camera–IMU time-offset estimation |
| `pose_graph_save_path` | `"~/output/pose_graph/"` | `"/home/zbook/odometry_project/results/own/pose_graph/"` | Project results folder (`# TODO:`) |

Unchanged from `euroc_mono_imu_config.yaml`: `imu: 1`, `num_of_cam: 1`, `imu_topic: "/imu0"`, `image0_topic: "/cam0/image_raw"`, `image1_topic: "/cam1/image_raw"`, `multiple_thread: 1`, `max_cnt: 150`, `min_dist: 30`, `freq: 10`, `F_threshold: 1.0`, `show_track: 1`, `flow_back: 1`, `max_solver_time: 0.04`, `max_num_iterations: 8`, `keyframe_parallax: 10.0`, `acc_n: 0.1`, `gyr_n: 0.01`, `acc_w: 0.001`, `gyr_w: 0.0001`, `td: 0.0`, `load_previous_pose_graph: 0`, `save_image: 1`. (IMU noise values match all 4 upstream IMU configs in `ws/src/vins_fusion_ros2/config/`: `euroc_mono_imu`, `realsense_d435i`, `mynteye`, `A3_ptgrey`, which also comment higher-noise alternatives `acc_n=0.2`, `gyr_n=0.05`, `acc_w=0.002/0.02`.)

### Synthetic End-to-End Verification Results (2026-12-24)

- `scripts/check_imu_csv.py`:
  - `imu_good.csv` (`200 Hz`, `|accel|=9.81`, `|gyro| max=0.02`): `Status: OK (no warnings)`.
  - `imu_bad.csv` (`-1.0 g`, `25 deg/s` max, 1 dropped sample): emitted both `g` and `deg/s` warnings; converted with `--g-to-ms2 --deg-to-rad --flip-accel --out` → `|accel|=9.806650`, `[0, 0, +9.8066]`, `|gyro| max=0.4363 rad/s`, `Status: OK (no warnings)`.
  - `imu_nograv.csv` (`|accel|=0.024495`): emitted gravity-removed warning.
- `scripts/run_own.sh` (synthetic `640x480` `20 FPS` `100`-frame video + `1050`-row `200 Hz` IMU CSV + synthetic `PINHOLE` YAML, `--rate 0.5 --imu-offset 0.25`, temp output under `/tmp`):
  - Exit code `0`; bag created in `0.44s` (`100` frames `[0.000, 4.950]s`, `1050` IMU msgs shifted to `[0.250, 5.495]s`, overlap `4.700s`).
  - `vins_fusion_ros2_node` logged `USE_IMU: 1`, `STEREO: 0`, `Average acceleration: 0 0 9.81`, `init R0: Identity`, and exited cleanly on `SIGINT/SIGTERM` with `NONE` leftover processes.
  - Recorded poses: `0` (expected: synthetic 2D-shifted frames lack 3D parallax/motion for initialization; `run_own.sh` handled this gracefully).
