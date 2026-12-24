# Report Facts — VINS-Fusion on EuRoC `MH_01_easy`

Facts copied from `SETUP.md`, `LOG.md`, `scripts/`, `config/`, and `results/` (snapshot as of Step 7, prior to Part 5 tools and 2 `LOG.md` entries added in Steps 8–9). No interpretation, no paper comparison, no report prose.

## 1. Hardware and Software

| Item | Value |
|---|---|
| Host WSL version | `WSL version: 3.0.5.0`, `Kernel version: 6.18.58.1-1`, `WSLg version: 1.0.79`, `Windows version: 10.0.26300.10251` |
| WSL distro (WSL 2) | `Ubuntu-22.04` (default WSL distro is `Ubuntu` 26.04.1 LTS; always pass `-d Ubuntu-22.04`) |
| OS | `Ubuntu 22.04.5 LTS` (`jammy`) |
| Kernel (inside WSL) | `Linux Elu 6.18.58.1-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC Tue Oct 27 00:24:11 UTC 2026 x86_64 GNU/Linux` |
| Locale | `LANG=en_US.UTF-8` |
| CPU | `Intel(R) Core(TM) i5-8365U CPU @ 1.60GHz` (4 cores / 8 logical threads, `nproc`: 8) |
| GPU | None (no NVIDIA GPU; VINS-Fusion runs CPU-only). WSLg OpenGL (`glxinfo -B`): `direct rendering: Yes`, `Accelerated: yes`, `D3D12 (Intel(R) UHD Graphics 620)`, OpenGL core profile `4.1 (Core Profile) Mesa 23.2.1-1ubuntu3.1~22.04.4` |
| RAM | `7.7Gi` total, `2.0Gi` swap |
| Disk (`/`) | `1007G` total, `951G` available (measured `2026-12-22`) |
| Display / WSLg | `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, `XDG_RUNTIME_DIR=/run/user/1000` |
| ROS 2 distribution | ROS 2 Humble (`ROS_DISTRO=humble`, `ROS_VERSION=2`, `ROS_PYTHON_VERSION=3`) |
| `ros-humble-desktop` | `0.10.0-1jammy.20260916.003705` (apt) |
| `ros-humble-ros2cli` | `0.18.20-1jammy.20260907.215122` (apt) |
| `ros-humble-rviz2` | `11.2.29-1jammy.20260916.003100` (apt) |
| `ros-dev-tools` | `1.0.3` (apt) |
| Compiler (`g++`) | `11.4.0` (`g++ (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0`); `build-essential 12.9ubuntu3` |
| CMake | `3.22.1` |
| OpenCV (`libopencv-dev`) | `4.5.4+dfsg-9ubuntu4` |
| Eigen (`libeigen3-dev`) | `3.4.0-2ubuntu2` |
| Ceres (`libceres-dev`) | `2.0.0+dfsg1-5` |
| glog (`libgoogle-glog-dev`) | `0.5.0+really0.4.0-2` |
| `evo` | `1.38.0` (`v1.38.0`, user pip at `~/.local/lib/python3.10/site-packages`) |
| `numpy` | `1.24.4` (user pip, pinned via `"numpy>=1.23,<1.25"`); system `python3-numpy` is `1:1.21.5-1ubuntu22.04.1` |
| `scipy` (system apt) | `1.8.0-1exp2ubuntu1` |
| `matplotlib` | `3.10.9` (user pip); system `python3-matplotlib` is `3.5.1-2build1` |
| `rosbags` (user pip) | `0.11.11` (dependency of `evo 1.38.0`) |
| `Pillow` | `9.0.1` (dependency of `evo 1.38.0` and `matplotlib`) |
| `pandas` / `seaborn` / `numexpr` / `contourpy` | `2.3.3` / `0.13.2` / `2.14.1` / `1.3.2` (user pip) |
| `python3` / `pip` / `git` | `3.10.12` / `22.0.2` (`22.0.2+dfsg-1ubuntu0.7`) / `2.34.1` |
| `colcon_core` / `rosdep` / `vcstool` | `0.21.3` (`0.21.3+upstream-1`) / `0.27.0` (`0.27.0-1`) / `0.3.0-1` |

## 2. Code and Data Versions

### Repository

| Field | Value |
|---|---|
| Repository | `vins_fusion_ros2` |
| URL | `https://github.com/yangfuyuan/vins_fusion_ros2.git` |
| Branch | `main` |
| Commit hash | `0cdd0224b210ec40fdd951eca8a1973c18a7dc26` |
| Commit date | `2026-03-27` |
| Commit subject | `docs(readme): update rosbags-convert command usage` |
| Local path | `~/odometry_project/ws/src/vins_fusion_ros2` (gitignored) |
| Source modifications / patches | None (clean tree) |

Baseline config files copied from `ws/src/vins_fusion_ros2/config/euroc/` into `config/` (unchanged SHA-256):
- `euroc_stereo_imu_config.yaml`: `e05307036295c6174a3e69ed771237faf5d3555152fdaff9aa1d3ffd0136dc64`
- `euroc_mono_imu_config.yaml`: `2aea6be6b5377de1432e14a01f1eb6ccee4fb80c664701cd3b331adf9b2825a8`
- `cam0_mei.yaml`: `cf80ecac499664460eb52159de38786058c7cfb5eee81ab6489dea37a5d64059`
- `cam1_mei.yaml`: `2a435db6a6fbd286c0fe0706792af4b08efd4ffdc6b7a22b8b261256d6e49963`

### Dataset

| Field | Value |
|---|---|
| Dataset name | The EuRoC Micro Aerial Vehicle Datasets |
| Official source | ETH Zurich Research Collection (`https://www.research-collection.ethz.ch/handle/20.500.11850/690084`) |
| DOI | `10.3929/ethz-b-000690084` |
| Archive bitstream | `machine_hall.zip` (`12,683,729,426` bytes) at `https://www.research-collection.ethz.ch/server/api/core/bitstreams/7b2419c1-62b5-4714-b7f8-485e5fe3e5fe/content` |
| Sequence | `MH_01_easy` (member `machine_hall/MH_01_easy/MH_01_easy.zip`) |
| Source ZIP size | `1.5G` (compressed `1,571,131,855` bytes, inflated `1,571,292,346` bytes, CRC32 `0xa1c54dd7`) |
| Converted ROS 2 bag | `data/euroc_mh01/MH_01_easy_ros2/MH_01_easy_ros2.db3` (`sqlite3`, `rosbags 0.11.11`, `Writer(version=8)`, `Stores.ROS2_HUMBLE`) |
| Bag file size | `2.5 GiB` |
| Bag duration | `187.756000000s` |
| Bag start / end | `Jun 24 2014 22:02:58.922881280` (`1403636578.922881280`) / `Jun 24 2014 22:06:06.678881280` (`1403636766.678881280`) |
| Number of messages | `47,283` |
| Ground truth file (source) | `data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv` (`6.0M`, `36,383` lines = header + `36,382` 6-DoF poses) |
| Ground truth file (converted TUM) | `results/gt_mh01_tum.txt` (`36,382` poses, `t=[1403636580.838555574, 1403636762.743555546]`, `181.905000 s`, `80.626212 m`) |
| Additional extracted file (not used by `evo`) | `data/euroc_mh01/mav0/leica0/data.csv` (`240K`, `3,100` lines = header + `3,099` 3D Leica points) |

Topics in `MH_01_easy_ros2`:

| Topic | Type | Count | Serialization |
|---|---|---|---|
| `/cam0/image_raw` | `sensor_msgs/msg/Image` | `3682` | `cdr` |
| `/cam1/image_raw` | `sensor_msgs/msg/Image` | `3682` | `cdr` |
| `/imu0` | `sensor_msgs/msg/Imu` | `36820` | `cdr` |
| `/leica/position` | `geometry_msgs/msg/PointStamped` | `3099` | `cdr` |

## 3. Parameters and Settings Changed from Default

| Area | Parameter / Setting | Default / Old Value | New Value | Notes |
|---|---|---|---|---|
| Config (`euroc_stereo_imu_config_mh01.yaml`) | `output_path` | `"~/output/"` | `"/home/zbook/odometry_project/results/mh01_stereo_imu"` | Only line changed vs `config/euroc_stereo_imu_config.yaml`. All other YAML parameters unchanged (`use_gpu: 0`, `use_gpu_acc_flow: 0`, `use_gpu_ceres: 0`, `multiple_thread: 1`, `max_cnt: 150`, `min_dist: 30`, `freq: 10`, `F_threshold: 1.0`, `show_track: 1`, `flow_back: 1`, `max_solver_time: 0.04`, `max_num_iterations: 8`, `keyframe_parallax: 10.0`, `acc_n: 0.1`, `gyr_n: 0.01`, `acc_w: 0.001`, `gyr_w: 0.0001`, `g_norm: 9.81007`, `estimate_extrinsic: 0`, `estimate_td: 0`, `td: 0.0`, `load_previous_pose_graph: 0`, `save_image: 1`). |
| Node ROS parameter | `use_sim_time` | `false` | `true` | Passed on `vins_fusion_ros2_node` and `rviz2`. |
| Node ROS parameter | `config_file` | unset | `/home/zbook/odometry_project/config/euroc_stereo_imu_config_mh01.yaml` | Loads sibling `cam0_mei.yaml` and `cam1_mei.yaml` from same directory. |
| Build (`colcon build`) | `--parallel-workers` | default (CPU count) | `2` | With `--symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release`. |
| Bag playback | `--clock` | disabled | enabled | Publishes `/clock` for `use_sim_time:=true`. |
| Bag playback (Step 4 comparison) | `--rate` | `1.0` | `1.0` | Recorded in `results/mh01_stereo_imu/`. |
| Bag playback (Step 4 main) | `--rate` | `1.0` | `0.5` | Recorded in `results/mh01_stereo_imu_rate05/`. |
| Bag playback (Step 6 RViz optional) | `--rate` | `0.5` (`run_mh01_rviz.sh` default) | `0.3` | Tested as optional lower-CPU visualization rate. |
| `evo` (APE, RPE, `evo_traj`) | `-a` / `--align` | `False` | `True` | SE(3) Umeyama alignment, no scale correction. |
| `evo` (APE, RPE) | `-s` / `--correct_scale` | `False` | `False` (unchanged) | Scale factor reported as `1.0`. |
| `evo` (APE, RPE, `evo_traj`) | `--t_max_diff` | `0.01` | `0.01` (explicit, unchanged) | Seconds; nearest-time matching. |
| `evo` (APE, RPE trans) | `-r` / `--pose_relation` | `trans_part` | `trans_part` (explicit, unchanged) | Translation part (`m`). |
| `evo` (RPE rot) | `-r` / `--pose_relation` | `trans_part` | `angle_deg` | Rotation angle (`deg`). |
| `evo` (RPE) | `--delta` | `1` | `1` (explicit, unchanged) | Relative pose step. |
| `evo` (RPE) | `--delta_unit` | `f` (frames) | `m` (meters) | 1 m travel delta. |
| `evo` (RPE) | `--all_pairs` | `False` | `True` | All pairs within `--delta_tol` (`0.1`, default unchanged). |
| `evo` (APE, RPE) | `--plot_x_dimension` | `seconds` | `seconds` (explicit, unchanged) | Raw plot x-axis. |
| `evo` (plots) | `--plot_mode` | `SETTINGS.plot_mode_default` | `xy` (APE, RPE, `traj_xy`); `xz` (`traj_xz`) | Saved with `--save_plot`. |
| Python (user pip) | `numpy` | `2.2.6` (pulled by `pip install evo`) | `1.24.4` (`"numpy>=1.23,<1.25"`) | Compatibility with system `scipy 1.8.0` and ROS 2 Humble ABI. |
| Environment (`eval_mh01.sh`) | `MPLBACKEND` | default | `Agg` | Headless PNG generation. |
| Environment (`eval_mh01.sh`) | `PYTHONPATH` | default | temp `sitecustomize.py` prepended | Overrides `sys.modules["mpl_toolkits"].__path__` to user site-packages during eval only. |
| RViz (`config/mh01.rviz`) | `Frame Rate` | `30` (upstream `vins_rviz_config.rviz`) | `15` | Lower CPU under WSLg. |
| RViz (`config/mh01.rviz`) | Window `Width x Height` | `1848 x 1016` | `1600 x 900` | Fits `1920x1080` WSLg display. |
| RViz (`config/mh01.rviz`) | Displays | `MarkerArray` (`/camera_pose_visual`) enabled; no `TF`, `Odometry`, or `/point_cloud` | Removed `/camera_pose_visual`; added `TF` (`world`, `body`, `camera`), `Odometry` (`/odometry`, `Arrow`), `PointCloud` (`/point_cloud`); kept `Grid`, `Path` (`/path`), `PointCloud` (`/margin_cloud`, `/keyframe_point`), `Image` (`/image_track`); disabled `Image` (`/cam0/image_raw`) | Matches topics actually published by `vins_fusion_ros2_node`. |

## 4. Problems Encountered (All Entries from `LOG.md`)

| Date | Problem | Symptom (exact error text, short) | Diagnosis | Fix or Workaround | Solved? |
|---|---|---|---|---|---|
| 2026-12-22 | Default WSL distro is Ubuntu 26.04 | `Description: Ubuntu 26.04.1 LTS` (`resolute`), no `/opt/ros`, no `colcon` | `wsl -l -v` shows default (`*`) is `Ubuntu` (26.04), not `Ubuntu-22.04` | Explicitly pass `-d Ubuntu-22.04` to every `wsl` command | Yes |
| 2026-12-22 | `sudo` password required (`ros-dev-tools`, `python3-pip`) | `sudo: a password is required`; `ModuleNotFoundError: No module named 'ensurepip'` | Packages and `ensurepip`/`python3-venv` missing; non-interactive shell cannot supply password | Listed command for user; user ran `sudo apt update && sudo apt install -y ros-dev-tools python3-pip` (logged in resolution entry) | Yes (user ran `sudo`) |
| 2026-12-22 | `ros2 --version` unsupported in Humble | `ros2: error: unrecognized arguments: --version` (exit 2) | `ros-humble-ros2cli 0.18.20` has no top-level `--version` flag | Check `$ROS_DISTRO` and `dpkg -l ros-humble-desktop ros-humble-ros2cli` | Workaround |
| 2026-12-22 | `colcon version-check` hung (> 60 s) | No output for > 1 min; task cancelled | Queries remote PyPI index for every colcon plugin and stalled | Read local versions via `dpkg -l` and `colcon_core.__version__` (`0.21.3`) | Workaround |
| 2026-12-22 | PowerShell quoting / UTF-8 BOM with `wsl` | `ROS_DISTRO=` (expanded by PowerShell); `bash: line 1: \ufeffset: command not found` | PowerShell double-quote expansion and default UTF-8 BOM on piped strings | Normalize to LF and base64-encode multi-line bash scripts | Yes |
| 2026-12-22 | `evo` crashed after `pip install evo` (`numpy` ABI) | `ValueError: numpy.dtype size changed, may indicate binary incompatibility. Expected 96 from C header, got 88 from PyObject` | `pip install evo` installed `numpy 2.2.6`, incompatible with system `scipy 1.8.0` (`>=1.17.3,<1.25.0`) | Ran `pip install "numpy>=1.23,<1.25"` (installed `numpy==1.24.4`) | Yes |
| 2026-12-22 | `evo_* --version` rejected | `evo_ape: error: the following arguments are required: subcommand` | `evo 1.38.0` CLI entry points require a subcommand and lack top-level `--version` | Check via `python3 -c "import evo; print(evo.__version__)"` or `pip show evo` | Workaround |
| 2026-12-22 | Matplotlib `Axes3D` warning | `UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed...` | User pip `matplotlib 3.10.9` coexists with system `python3-matplotlib 3.5.1-2build1` | Logged initially; later worked around during Step 5 via `sitecustomize.py` shim (see 2026-12-23 entry) | Workaround (dual installs remain) |
| 2026-12-22 | Legacy ETH Zurich EuRoC URL timed out | `Connection timed out after 15000 milliseconds` / `curl: (28) Connection timed out` | `robotics.ethz.ch/~asl-datasets/` retired; dataset migrated to ETH Research Collection (DOI `10.3929/ethz-b-000690084`, `machine_hall.zip` 11.81 GiB) | Wrote `scripts/download_euroc_mh01.py` using HTTP Range requests (`206 Partial Content`) to fetch only `MH_01_easy.zip` (CRC32 verified), converted via `scripts/euroc_zip_to_ros2bag.py` | Yes |
| 2026-12-22 | Missing apt deps for `vins_fusion_ros2` build | `libgoogle-glog-dev` and `libceres-dev` not installed (apt `0.5.0+really0.4.0-2` and `2.0.0+dfsg1-5`; README mentions Ceres `2.1.0`) | Dependencies absent before Step 3; `sudo` not run by assistant | User ran `sudo apt-get install -y libgoogle-glog-dev libceres-dev`; built cleanly with Ceres `2.0.0+dfsg1-5` (`42` non-fatal warnings: `28 -Wdeprecated-copy`, `7 -Wvla`, `6 -Wuninitialized`, `1 -Wsign-compare`) | Yes (user ran `sudo`; 42 warnings left) |
| 2026-12-22 | `vins_fusion_ros2` writes empty `vio.csv` | `vio.csv` is created empty (`0` bytes) | `parameters.h:117-121` opens `OUTPUT_FOLDER + "/vio.csv"` and immediately calls `fout.close()`; nothing writes poses to it | Added `scripts/record_odom.py` subscribing to `/odometry` to write `vio_tum.txt` and `odom_recorded.csv` | Workaround (upstream bug unchanged) |
| 2026-12-22 | `run_mh01.sh` failed under `set -u` | `/opt/ros/humble/setup.bash: line 8: AMENT_TRACE_SETUP_FILES: unbound variable` (exit 1) | ROS 2 Humble `setup.bash` references unset variables, aborting under `set -euo pipefail` | Wrapped `source` lines with `set +u` / `set -u` | Yes |
| 2026-12-22 | CPU-bound frame skipping at rate `1.0` | `2,095` poses over `183.400 s` (`~11.4 Hz` vs `20 Hz` input); `137` gaps `> 0.15 s`, `28` gaps `> 0.25 s`, `max_gap = 0.500 s`, avg CPU `359.2%` | 4-core i5-8365U cannot sustain real-time `20 Hz` stereo+IMU playback; `/odometry` queue depth is `1` | Re-ran at rate `0.5`: `3,173` poses (`86.7%` at `dt=0.05 s`), `13` gaps `> 0.15 s`, `0` gaps `> 0.25 s`, `max_gap = 0.250 s`, avg CPU `291.6%` | Mitigated (rate `0.5` still has 13 gaps `> 0.15 s`) |
| 2026-12-23 | `evo` plotting crashed on `matplotlib.docstring` | `ImportError: cannot import name 'docstring' from 'matplotlib'` | System `/usr/lib/python3/dist-packages/matplotlib-3.5.1-nspkg.pth` pre-registers system `mpl_toolkits`, mixing `3.5.1` `mplot3d` with pip `matplotlib 3.10.9` | Added temporary `sitecustomize.py` shim in `scripts/eval_mh01.sh` setting `sys.modules["mpl_toolkits"].__path__` to user site-packages | Workaround (dual installs remain) |
| 2026-12-23 | `gt_mh01_tum.txt` failed unit-quaternion check | `quaternions: invalid (must be unit quaternions)` | `state_groundtruth_estimate0/data.csv` quaternion norms in `[0.999999222, 1.000067541]`, `max_abs_err = 6.754e-05` (worst row `2849`) | Verified normalizing GT changes no printed metric to 6 decimals on `rate05`; kept unmodified `evo_traj euroc --save_as_tum` output | Unchanged (verified no effect to 6 decimals) |
| 2026-12-24 | `run_mh01_rviz.sh` left orphan `vins_fusion_ros2_node` | `vins_fusion_ros2_node` (PID `17585`, `293%` CPU) stayed alive after `cleanup()` | `ros2 run` spawns C++ binary as child of Python wrapper; signaling wrapper left child running | Invoke installed `vins_fusion_ros2_node` binary directly and add `STOPPING` flag in `cleanup()`; verified `NONE` left over on SIGTERM | Yes |
| 2026-12-24 | Upstream `vins_rviz_config.rviz` uses unpublished topic | Enables `MarkerArray` on `/camera_pose_visual` (not published) and omits `/odometry` | Confirmed in `src/vins_estimator.cpp` and live `ros2 topic list -t` | Created `config/mh01.rviz` removing `/camera_pose_visual`, adding `TF`, `Odometry`, `/point_cloud`, lowering `Frame Rate` to `15`, resizing window to `1600x900` | Yes |
| 2026-12-24 | RViz startup warnings & CPU check under WSLg | `Stereo is NOT SUPPORTED`; `Detected jump back in time. Resetting RViz.` / `Clearing TF buffer.` | Expected startup messages when bag `/clock` begins; no crash or rendering error | Observed only; kept default rate `0.5`, documented optional `0.3` for lower CPU during screen recording | Noted (harmless) |

## 5. Results (Step 5 — Checked Against `results/*.txt`)

Settings: SE(3) Umeyama alignment (`-a`, no scale correction, scale = `1.0`), `--t_max_diff 0.01`, `max_match_diff_ms = 0.000`. RPE uses `--delta 1 --delta_unit m --all_pairs`.

Ground truth (`results/gt_mh01_tum.txt`): `36,382` poses, duration `181.905000 s`, full path length `80.626212 m` (`80.62621184727759 m`).

| Metric | Rate `0.5` — MAIN (`results/mh01_stereo_imu_rate05/`) | Rate `1.0` — Comparison (`results/mh01_stereo_imu/`) |
|---|---|---|
| Estimated poses | `3,173` | `2,095` |
| Matched poses (vs GT) | `3,153` (`before_gt=7`, `after_gt=13`) | `2,077` (`before_gt=4`, `after_gt=14`) |
| Duration (`s`) | `183.450000` | `183.400000` |
| Est. path length, full (`m`) | `78.128880` (`78.12887998208116`) | `77.902126` (`77.90212646998133`) |
| Est. path length, matched (`m`) | `77.747136` | `77.519362` |
| GT path length, full (`m`) | `80.626212` | `80.626212` |
| GT path length, matched stamps (`m`) | `80.467902` | `80.285054` |
| **APE trans (`m`)** — pairs | `3,153` | `2,077` |
| APE trans `rmse` (`m`) | `0.248062` | `0.227985` |
| APE trans `mean` (`m`) | `0.236381` | `0.217525` |
| APE trans `median` (`m`) | `0.244074` | `0.239288` |
| APE trans `std` (`m`) | `0.075223` | `0.068265` |
| APE trans `min` (`m`) | `0.080921` | `0.068573` |
| APE trans `max` (`m`) | `0.383460` | `0.399718` |
| APE trans `sse` (`m^2`) | `194.018375` | `107.956769` |
| **RPE trans (`m`, 1 m all pairs)** — pairs | `3,079` | `2,024` |
| RPE trans `rmse` (`m`) | `0.037515` | `0.036517` |
| RPE trans `mean` (`m`) | `0.033131` | `0.032120` |
| RPE trans `median` (`m`) | `0.031154` | `0.028606` |
| RPE trans `std` (`m`) | `0.017599` | `0.017373` |
| RPE trans `min` (`m`) | `0.000792` | `0.001293` |
| RPE trans `max` (`m`) | `0.081955` | `0.089633` |
| RPE trans `sse` (`m^2`) | `4.333264` | `2.699050` |
| **RPE rot (`deg`, 1 m all pairs)** — pairs | `3,079` | `2,024` |
| RPE rot `rmse` (`deg`) | `1.241007` | `0.817100` |
| RPE rot `mean` (`deg`) | `0.656403` | `0.482633` |
| RPE rot `median` (`deg`) | `0.280835` | `0.269386` |
| RPE rot `std` (`deg`) | `1.053201` | `0.659331` |
| RPE rot `min` (`deg`) | `0.016212` | `0.039929` |
| RPE rot `max` (`deg`) | `7.520685` | `7.040293` |
| RPE rot `sse` (`deg^2`) | `4741.959352` | `1351.327204` |

Source files checked: `results/ape_mh01_rate05.txt`, `results/ape_mh01_rate10.txt`, `results/rpe_trans_mh01_rate05.txt`, `results/rpe_trans_mh01_rate10.txt`, `results/rpe_rot_mh01_rate05.txt`, `results/rpe_rot_mh01_rate10.txt`, `results/timestamp_overlap.txt`, `results/traj_info.txt`.

## 6. Run Statistics

### Headless Runs (`scripts/run_mh01.sh`, verified against `sys_usage.log` and `vio_tum.txt`)

| Metric | Rate `1.0` (`results/mh01_stereo_imu/`) | Rate `0.5` (`results/mh01_stereo_imu_rate05/`) |
|---|---|---|
| Wall-clock start → end | `23:35:55` → `23:39:22` (`3m 27s`) | `23:39:46` → `23:46:29` (`6m 43s`) |
| `sys_usage.log` samples (alive / dead) | `92` (`92` / `0`), `[23:35:58, 23:39:17]` | `182` (`182` / `0`), `[23:39:50, 23:46:24]` |
| `vins_fusion_ros2_node` CPU (min / avg / max) | `11.0%` / `359.2%` / `392.0%` | `12.0%` / `291.6%` / `329.0%` |
| `vins_fusion_ros2_node` RSS (min / avg / max) | `70.6` / `160.9` / `183.8 MiB` | `70.4` / `161.7` / `181.1 MiB` |
| System RAM used (min / max) | `1000` / `1298 MiB` | `977` / `1268 MiB` |
| System RAM available (min / max) | `6323` / `6623 MiB` | `6357` / `6648 MiB` |
| Recorded poses | `2,095` | `3,173` |
| First / last timestamp (`s`) | `1403636580.413555384` / `1403636763.813555479` | `1403636580.363555670` / `1403636763.813555479` |
| Time span (`s`) | `183.400000` | `183.450000` |
| Duplicates / non-monotonic | `0` | `0` |
| `dt` min / median / avg / max (`s`) | `0.050000` / `0.050000` / `0.087584` / `0.500000` | `0.050000` / `0.050000` / `0.057834` / `0.250000` |
| `dt == 0.05 s` count (`%` of `N-1` intervals) | `1,141` (`54.5%` of `2,094`) | `2,750` (`86.7%` of `3,172`) |
| Gaps `> 0.15 s` | `137` | `13` |
| Gaps `> 0.25 s` | `28` | `0` |

### RViz2 WSLg Runs (`scripts/run_mh01_rviz.sh`, recorded in `SETUP.md` / `LOG.md`)

| Metric | Rate `0.5` (default) | Rate `0.3` (optional lower-CPU) |
|---|---|---|
| Bag playback wall time | `~6m 16s` | `~10m 26s` |
| `vins_fusion_ros2_node` CPU / RSS | `283%–292%` / `167–192 MiB` | `156%–195%` / `137–156 MiB` |
| `rviz2` CPU / RSS | `46.8%–48.7%` / `230–234 MiB` | `40.7%–42.1%` / `223 MiB` |
| System RAM used / available | `657–744 MiB` / `~6.9 GiB` | `667–688 MiB` / `~7.0 GiB` |
| `/path` effective sim rate (vs `20.0 Hz` max) | `13.96 Hz` (early steady), `12.87 Hz` (active flight ~2 min in) | `18.80 Hz` |

## 7. Files in `results/plots/` (28 PNG Files)

Note: `evo_traj` emits `rpy`, `speeds`, and `xyz` plots identically regardless of `--plot_mode`; SHA-256 confirmed `traj_xy_*_{rpy,speeds,xyz}.png` and `traj_xz_*_{rpy,speeds,xyz}.png` are byte-identical pairs for each rate.

1. `ape_mh01_rate05_map.png` — Rate `0.5` trajectory (`xy`) colored by translation APE (`m`) against GT.
2. `ape_mh01_rate05_raw.png` — Rate `0.5` translation APE (`m`) vs time (`seconds`) with summary statistics.
3. `ape_mh01_rate10_map.png` — Rate `1.0` trajectory (`xy`) colored by translation APE (`m`) against GT.
4. `ape_mh01_rate10_raw.png` — Rate `1.0` translation APE (`m`) vs time (`seconds`) with summary statistics.
5. `rpe_rot_mh01_rate05_map.png` — Rate `0.5` trajectory (`xy`) colored by 1 m rotation RPE (`deg`).
6. `rpe_rot_mh01_rate05_raw.png` — Rate `0.5` 1 m rotation RPE (`deg`) vs time (`seconds`) with summary statistics.
7. `rpe_rot_mh01_rate10_map.png` — Rate `1.0` trajectory (`xy`) colored by 1 m rotation RPE (`deg`).
8. `rpe_rot_mh01_rate10_raw.png` — Rate `1.0` 1 m rotation RPE (`deg`) vs time (`seconds`) with summary statistics.
9. `rpe_trans_mh01_rate05_map.png` — Rate `0.5` trajectory (`xy`) colored by 1 m translation RPE (`m`).
10. `rpe_trans_mh01_rate05_raw.png` — Rate `0.5` 1 m translation RPE (`m`) vs time (`seconds`) with summary statistics.
11. `rpe_trans_mh01_rate10_map.png` — Rate `1.0` trajectory (`xy`) colored by 1 m translation RPE (`m`).
12. `rpe_trans_mh01_rate10_raw.png` — Rate `1.0` 1 m translation RPE (`m`) vs time (`seconds`) with summary statistics.
13. `traj_xy_mh01_rate05_rpy.png` — Rate `0.5` aligned roll/pitch/yaw vs time compared to GT (from `--plot_mode xy` run).
14. `traj_xy_mh01_rate05_speeds.png` — Rate `0.5` aligned speed vs time compared to GT (from `--plot_mode xy` run).
15. `traj_xy_mh01_rate05_trajectories.png` — Rate `0.5` SE(3)-aligned trajectory overlay vs GT, top view (`xy`).
16. `traj_xy_mh01_rate05_xyz.png` — Rate `0.5` aligned `x`/`y`/`z` position vs time compared to GT (from `--plot_mode xy` run).
17. `traj_xy_mh01_rate10_rpy.png` — Rate `1.0` aligned roll/pitch/yaw vs time compared to GT (from `--plot_mode xy` run).
18. `traj_xy_mh01_rate10_speeds.png` — Rate `1.0` aligned speed vs time compared to GT (from `--plot_mode xy` run).
19. `traj_xy_mh01_rate10_trajectories.png` — Rate `1.0` SE(3)-aligned trajectory overlay vs GT, top view (`xy`).
20. `traj_xy_mh01_rate10_xyz.png` — Rate `1.0` aligned `x`/`y`/`z` position vs time compared to GT (from `--plot_mode xy` run).
21. `traj_xz_mh01_rate05_rpy.png` — Duplicate of `traj_xy_mh01_rate05_rpy.png` (from `--plot_mode xz` run).
22. `traj_xz_mh01_rate05_speeds.png` — Duplicate of `traj_xy_mh01_rate05_speeds.png` (from `--plot_mode xz` run).
23. `traj_xz_mh01_rate05_trajectories.png` — Rate `0.5` SE(3)-aligned trajectory overlay vs GT, side view (`xz`).
24. `traj_xz_mh01_rate05_xyz.png` — Duplicate of `traj_xy_mh01_rate05_xyz.png` (from `--plot_mode xz` run).
25. `traj_xz_mh01_rate10_rpy.png` — Duplicate of `traj_xy_mh01_rate10_rpy.png` (from `--plot_mode xz` run).
26. `traj_xz_mh01_rate10_speeds.png` — Duplicate of `traj_xy_mh01_rate10_speeds.png` (from `--plot_mode xz` run).
27. `traj_xz_mh01_rate10_trajectories.png` — Rate `1.0` SE(3)-aligned trajectory overlay vs GT, side view (`xz`).
28. `traj_xz_mh01_rate10_xyz.png` — Duplicate of `traj_xy_mh01_rate10_xyz.png` (from `--plot_mode xz` run).

## 8. Exact Commands to Reproduce from a Fresh Clone

Run inside WSL `Ubuntu-22.04` (from Windows: `wsl -d Ubuntu-22.04`), with this repository placed at `~/odometry_project`.

### 8.1 Environment (ROS 2 Humble, build deps, `evo`, pinned `numpy`)

```bash
# Ensure official ROS 2 Humble apt repo and keyring are configured for jammy, then:
sudo apt update
sudo apt install -y ros-humble-desktop ros-dev-tools python3-pip libgoogle-glog-dev libceres-dev

echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source /opt/ros/humble/setup.bash

pip install evo
pip install "numpy>=1.23,<1.25"
# (evo 1.38.0 pulls in rosbags and Pillow, required by euroc_zip_to_ros2bag.py)
```

### 8.2 Clone `vins_fusion_ros2` (gitignored)

```bash
mkdir -p ~/odometry_project/ws/src
cd ~/odometry_project/ws/src
git clone https://github.com/yangfuyuan/vins_fusion_ros2.git
cd vins_fusion_ros2
git checkout 0cdd0224b210ec40fdd951eca8a1973c18a7dc26
```

### 8.3 Build `vins_fusion_ros2`

```bash
source /opt/ros/humble/setup.bash
cd ~/odometry_project/ws
colcon build --symlink-install --parallel-workers 2 \
  --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
ros2 pkg list | grep -i vins
```

### 8.4 Download and Convert EuRoC `MH_01_easy` Data

```bash
python3 ~/odometry_project/scripts/download_euroc_mh01.py

python3 ~/odometry_project/scripts/euroc_zip_to_ros2bag.py \
  --src ~/odometry_project/data/euroc_mh01/MH_01_easy.zip \
  --dst ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2

ros2 bag info ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2
```

### 8.5 Update `output_path` if Username Differs from `zbook`

`config/euroc_stereo_imu_config_mh01.yaml` sets `output_path: "/home/zbook/odometry_project/results/mh01_stereo_imu"`. On another account:

```bash
sed -i "s|/home/zbook|$HOME|g" ~/odometry_project/config/euroc_stereo_imu_config_mh01.yaml
```

### 8.6 Headless Runs (rates `1.0` and `0.5`)

```bash
~/odometry_project/scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu
~/odometry_project/scripts/run_mh01.sh 0.5 ~/odometry_project/results/mh01_stereo_imu_rate05
```

### 8.7 Evaluation with `evo`

```bash
~/odometry_project/scripts/eval_mh01.sh
```

(Runs `evo_traj euroc --save_as_tum`, `evo_traj tum` for `xy`/`xz`, `evo_ape tum -a -r trans_part`, `evo_rpe tum -a -r trans_part --delta 1 --delta_unit m --all_pairs`, and `evo_rpe tum -a -r angle_deg --delta 1 --delta_unit m --all_pairs` with `MPLBACKEND=Agg`, `--t_max_diff 0.01`, and a temporary `sitecustomize.py` shim.)

### 8.8 RViz2 Visualization Run (WSLg)

```bash
# Default rate 0.5 (~6 min 20 s bag playback)
~/odometry_project/scripts/run_mh01_rviz.sh

# Optional lower-CPU rate 0.3 (~10 min 30 s)
~/odometry_project/scripts/run_mh01_rviz.sh 0.3
```
