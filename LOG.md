# Engineering Error & Attempt Log

Append-only log. Never delete entries. Every failure records the exact command, symptom, diagnosis, and fix/workaround (or all attempts if unsolved).

---

## 2026-12-22 — Default WSL distro is Ubuntu 26.04, not Ubuntu 22.04

- **Command:** `wsl -e bash -lc "lsb_release -a; ..."`
- **Symptom:** Output reported `Description: Ubuntu 26.04.1 LTS` (`resolute`), no `/opt/ros`, no `colcon`.
- **Diagnosis:** `wsl -l -v` showed the default distro (`*`) is `Ubuntu` (26.04), whereas `Ubuntu-22.04` is a separate running distro.
- **Fix:** Explicitly pass `-d Ubuntu-22.04` to every `wsl` invocation.

## 2026-12-22 — `sudo` requires a password for installing `ros-dev-tools` and `python3-pip`

- **Command:** `sudo -n true` (checking non-interactive sudo availability before running `sudo apt install -y ros-dev-tools python3-pip`)
- **Symptom:** `sudo: a password is required`
- **Diagnosis:** `ros-dev-tools` (candidate `1.0.3`) and `python3-pip` (candidate `22.0.2+dfsg-1ubuntu0.7`) are not installed yet, and `ensurepip` / `python3-venv` are also absent. Non-interactive automation cannot enter the user's `sudo` password, and we must not bypass sudo authentication.
- **Status / Attempts:**
  1. Checked `dpkg -l ros-dev-tools python3-pip python3-venv python3-wheel python3-rosdep python3-rosdep2 python3-vcstool` — confirmed all missing.
  2. Checked `python3 -c "import ensurepip"` — failed with `ModuleNotFoundError: No module named 'ensurepip'`.
  3. Asked the user to run `sudo apt update && sudo apt install -y ros-dev-tools python3-pip` directly in their `Ubuntu-22.04` terminal (and optionally `ros-humble-desktop` if they want the newer patch release), after which `pip install evo` can be executed.

## 2026-12-22 — `ros2 --version` is not supported in ROS 2 Humble

- **Command:** `source /opt/ros/humble/setup.bash && ros2 --version`
- **Symptom:**
  ```text
  usage: ros2 [-h] [--use-python-default-buffering]
              Call `ros2 <command> -h` for more detailed usage. ...
  ros2: error: unrecognized arguments: --version
  ```
  (exit code 2)
- **Diagnosis:** `ros-humble-ros2cli` (`0.18.20-1jammy.20260907.215122`) does not implement a top-level `--version` flag.
- **Fix / Workaround:** Verify the installed ROS 2 distro and CLI package version using `echo $ROS_DISTRO` (`humble`) and `dpkg -l ros-humble-desktop ros-humble-ros2cli`.

## 2026-12-22 — `colcon version-check` hung (> 60 s)

- **Command:** `source /opt/ros/humble/setup.bash && colcon version-check`
- **Symptom:** Command produced no output and remained running for over 1 minute; task was cancelled.
- **Diagnosis:** `colcon version-check` queries remote package index (PyPI) for latest versions of every colcon plugin and stalled/timed out in this session.
- **Fix / Workaround:** Read the local installed version offline via `dpkg -l python3-colcon-common-extensions python3-colcon-core` (`0.3.0-100`, `0.21.3+upstream-1`) and `python3 -c "import colcon_core; print('colcon_core:', colcon_core.__version__)"` (`0.21.3`).

## 2026-12-22 — PowerShell quoting/BOM when passing bash scripts to `wsl`

- **Command:** `wsl -d Ubuntu-22.04 -e bash -c "source /opt/ros/humble/setup.bash && echo ROS_DISTRO=\$ROS_DISTRO ..."` and piped `@' ... '@ | wsl -d Ubuntu-22.04 -e bash -s`
- **Symptom:** In the first form, PowerShell expanded `$ROS_DISTRO` before passing it to bash (`ROS_DISTRO=`). In the second form, PowerShell prepended a UTF-8 BOM: `bash: line 1: \ufeffset: command not found`.
- **Diagnosis:** PowerShell double-quoted string expansion and default UTF-8 BOM on piped strings.
- **Fix:** Normalize line endings to LF and base64-encode multi-line bash scripts (`echo $b64 | base64 -d | bash`).

## 2026-12-22 — Resolution of `sudo` blocked install (`ros-dev-tools`, `python3-pip`)

- **Update:** User ran `sudo apt update && sudo apt install -y ros-dev-tools python3-pip` in `Ubuntu-22.04`. Verified installed: `ros-dev-tools 1.0.3`, `python3-rosdep 0.27.0-1` (`rosdep 0.27.0`), `python3-vcstool 0.3.0-1`, `python3-pip 22.0.2+dfsg-1ubuntu0.7` (`pip 22.0.2`).

## 2026-12-22 — `evo_ape` / `evo_traj` crashed with `ValueError: numpy.dtype size changed` after `pip install evo`

- **Command:** `pip install evo` followed by `evo_ape --version` and `evo_traj --version`
- **Symptom:**
  ```text
  /usr/lib/python3/dist-packages/scipy/__init__.py:146: UserWarning: A NumPy version >=1.17.3 and <1.25.0 is required for this version of SciPy (detected version 2.2.6
  ...
  ValueError: numpy.dtype size changed, may indicate binary incompatibility. Expected 96 from C header, got 88 from PyObject
  ```
- **Diagnosis:** `pip install evo` upgraded `numpy` in user site-packages to `2.2.6`, which shadowed system `numpy 1.21.5` and is binary-incompatible with Ubuntu 22.04's system `scipy 1.8.0` (`requires >=1.17.3,<1.25.0`). Inspecting `importlib.metadata` showed every user-installed dependency (`evo 1.38.0`, `matplotlib 3.10.9`, `contourpy 1.3.2`, `pandas 2.3.3`, `numexpr 2.14.1`, `seaborn 0.13.2`, `rosbags 0.11.11`) accepts `numpy>=1.23,<1.25` (with `seaborn` excluding `1.24.0`).
- **Fix:** Ran `pip install "numpy>=1.23,<1.25"` (installed `numpy==1.24.4`). Re-verified `evo_ape`, `evo_rpe`, `evo_traj`, `evo_res`, `evo_ape tum --help`, and `import rclpy, cv_bridge` all run without crash.

## 2026-12-22 — `evo_ape --version` / `evo_rpe --version` / `evo_traj --version` do not accept `--version`

- **Command:** `evo_ape --version` (and `evo_rpe`, `evo_traj`, `evo_res`)
- **Symptom:** `evo_ape: error: the following arguments are required: subcommand` (argparse rejects bare `--version`).
- **Diagnosis:** In `evo 1.38.0`, the CLI entry points require a subcommand (or files for `evo_res`) and do not provide a top-level `--version` flag.
- **Fix / Workaround:** Check version via `python3 -c "import evo; print(evo.__version__)"` (`v1.38.0`) and `python3 -m pip show evo` (`Version: 1.38.0`).

## 2026-12-22 — Matplotlib `Axes3D` warning when importing `matplotlib` with `evo`

- **Command:** `python3 -c "import numpy, scipy, matplotlib, pandas, seaborn, rosbags, evo; ..."`
- **Symptom:**
  ```text
  /home/zbook/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
  ```
- **Diagnosis:** User-installed `matplotlib 3.10.9` in `~/.local/lib/python3.10/site-packages` coexists with system `python3-matplotlib 3.5.1-2build1` in `/usr/lib/python3/dist-packages`.
- **Status:** Recorded only; not modified during Step 1 since 2D/3D plotting has not been tested yet. Will address if it affects `evo_traj`/`evo_ape` plotting in Part 3 (e.g., pinning matplotlib or using a dedicated venv for `evo`).

## 2026-12-22 — Legacy ETH Zurich EuRoC URL (`robotics.ethz.ch`) timed out

- **Command:** `curl -vIL --max-time 15 "http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset/machine_hall/MH_01_easy/MH_01_easy.bag"`
- **Symptom:** `Trying 129.132.38.186:80... Connection timed out after 15000 milliseconds` / `curl: (28) Connection timed out` (both `.bag` and `.zip` URLs returned empty response / timeout).
- **Diagnosis:** ETH Zurich retired the legacy `robotics.ethz.ch/~asl-datasets/` host and migrated the EuRoC MAV dataset to the ETH Zurich Research Collection (`https://projects.asl.ethz.ch/datasets/euroc-mav/` links to DOI `10.3929/ethz-b-000690084`, `https://www.research-collection.ethz.ch/handle/20.500.11850/690084`), where sequences are bundled in `machine_hall.zip` (11.81 GiB).
- **Fix / Workaround:** Queried the official ETH Research Collection DSpace API (`bcaf173e-5dac-484b-bc37-faf97a594f1f`), confirmed HTTP Range (`206 Partial Content`) support, and wrote `scripts/download_euroc_mh01.py` to fetch only `machine_hall/MH_01_easy/MH_01_easy.zip` (1.50 GiB compressed; includes images, IMU, Leica CSV, and full 6-DoF `state_groundtruth_estimate0/data.csv`). Verified CRC32 (`0xa1c54dd7`) and size (`1,571,292,346` bytes). Converted directly to ROS 2 Humble `.db3` bag via `scripts/euroc_zip_to_ros2bag.py` (`rosbags 0.11.11`, `Writer(version=8)`), avoiding an extra 1.94 GiB download of `MH_01_easy.bag`.

## 2026-12-22 — Missing apt dependencies for `vins_fusion_ros2` build (noted for Step 3)

- **Command:** `dpkg -l libgoogle-glog-dev libeigen3-dev libceres-dev libopencv-dev`
- **Symptom:** `libgoogle-glog-dev` and `libceres-dev` are not installed (candidates: `0.5.0+really0.4.0-2` and `2.0.0+dfsg1-5`). Also note README mentions `Ceres Solver-2.1.0`, whereas Ubuntu 22.04 apt provides `2.0.0+dfsg1-5` — will verify compatibility during Step 3 build.
- **Status:** Did not run `sudo` per instructions. Recorded command for user to run before Step 3: `sudo apt-get install -y libgoogle-glog-dev libceres-dev`.

## 2026-12-22 — Resolution: `libgoogle-glog-dev` and `libceres-dev` installed; `vins_fusion_ros2` built cleanly

- **Update:** User ran `sudo apt-get install -y libgoogle-glog-dev libceres-dev`. Verified installed: `libceres-dev 2.0.0+dfsg1-5` and `libgoogle-glog-dev 0.5.0+really0.4.0-2`.
- **Build result:** `colcon build --symlink-install --parallel-workers 2 --cmake-args -DCMAKE_BUILD_TYPE=Release` succeeded on the first attempt (`exit 0`, `7min 45s`, no OOM kill, no source edits, no patches needed). Ubuntu 22.04's `libceres-dev 2.0.0+dfsg1-5` is compatible with commit `0cdd0224` despite the README mentioning Ceres `2.1.0`.
- **Warnings observed (non-fatal):** 42 compiler warnings in `stderr.log` due to `-Wextra -Wpedantic` (`28 [-Wdeprecated-copy]`, `7 [-Wvla]`, `6 [-Wuninitialized]`, `1 [-Wsign-compare]`). No action taken; source left untouched.

## 2026-12-22 — `vins_fusion_ros2` does not write poses to `vio.csv`

- **Command / Inspection:** `grep -rnE 'VINS_RESULT_PATH|vio\.csv|foutC|fout\s*<<' ws/src/vins_fusion_ros2/` and headless run `results/mh01_stereo_imu/vio.csv`
- **Symptom:** `vio.csv` is created empty (`0` bytes).
- **Diagnosis:** In `vins/include/vins/estimator/parameters.h:117-121`, `readParameters()` opens `OUTPUT_FOLDER + "/vio.csv"` and immediately calls `fout.close()`. Nowhere in the repository are poses written to that file.
- **Fix / Workaround:** Added `scripts/record_odom.py` to subscribe to `/odometry` (`nav_msgs/msg/Odometry`) and write every received pose directly to `vio_tum.txt` (TUM format) and `odom_recorded.csv` with per-line flushing.

## 2026-12-22 — `run_mh01.sh` failed under `set -u` when sourcing ROS 2 setup

- **Command:** `~/odometry_project/scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu`
- **Symptom:** `/opt/ros/humble/setup.bash: line 8: AMENT_TRACE_SETUP_FILES: unbound variable` (exit code 1)
- **Diagnosis:** ROS 2 Humble's `setup.bash` references unset environment variables, which aborts under `set -euo pipefail`.
- **Fix:** Wrapped `source /opt/ros/humble/setup.bash` and `source "$HOME/odometry_project/ws/install/setup.bash"` with `set +u` / `set -u`.

## 2026-12-22 — CPU-bound frame skipping at bag playback rate `1.0`

- **Command:** `~/odometry_project/scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu`
- **Symptom:** Estimator did not crash, but only `2,095` poses were recorded over `183.400 s` (`~11.4 Hz` vs `20 Hz` input), with `137` gaps `> 0.15 s`, `28` gaps `> 0.25 s`, and `max_gap = 0.500 s`. Node CPU averaged `359.2%` (max `392.0%`).
- **Diagnosis:** CPU-only stereo+IMU estimation on this 4-core i5-8365U cannot sustain full `20 Hz` real-time playback without skipping frames (`vins_fusion_ros2` also polls/publishes `/odometry` with queue depth `1` every `20 ms`).
- **Fix / Workaround:** Re-ran at playback rate `0.5` (`results/mh01_stereo_imu_rate05/`): poses increased to `3,173` (`+51.5%`, `2,750` consecutive `0.05 s` steps = `86.7%`), `max_gap` halved to `0.250 s`, gaps `> 0.25 s` dropped to `0`, and average CPU dropped to `291.6%` (max `329.0%`). Rate `0.5` is recommended for subsequent evaluation/runs; rate `0.3` can be tested later if needed.

## 2026-12-23 — `evo_traj` / `evo` plotting crashed with `ImportError: cannot import name 'docstring' from 'matplotlib'`

- **Command:** `evo_traj tum results/mh01_stereo_imu_rate05/vio_tum.txt --ref results/gt_mh01_tum.txt -a --t_max_diff 0.01 --plot_mode xy --save_plot results/plots/traj_xy_mh01_rate05.png --no_warnings`
- **Symptom:**
  ```text
  UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed...
  File "/usr/lib/python3/dist-packages/mpl_toolkits/mplot3d/axes3d.py", line 23, in <module>
    from matplotlib import _api, cbook, docstring, _preprocess_data
  ImportError: cannot import name 'docstring' from 'matplotlib' (/home/zbook/.local/lib/python3.10/site-packages/matplotlib/__init__.py)
  ```
- **Diagnosis:** Ubuntu 22.04's system `python3-matplotlib 3.5.1` ships `/usr/lib/python3/dist-packages/matplotlib-3.5.1-nspkg.pth`, which runs at Python startup during `site.main()` and pre-registers `sys.modules['mpl_toolkits'].__path__ = ['/usr/lib/python3/dist-packages/mpl_toolkits']`. User pip `matplotlib 3.10.9` (required because `evo 1.38.0` requires `matplotlib>=3.6.0`) uses a PEP 420 namespace package without an `nspkg.pth`, so `mpl_toolkits.mplot3d` always loaded from system `3.5.1` while `matplotlib` loaded from user `3.10.9` (where `matplotlib.docstring` was removed).
- **Fix / Workaround:** Added a non-destructive temporary `sitecustomize.py` shim in `scripts/eval_mh01.sh` (created in `mktemp -d` and exported via `PYTHONPATH`) that sets `sys.modules["mpl_toolkits"].__path__` to `[os.path.join(site.getusersitepackages(), "mpl_toolkits")]` when present. Neither system nor user packages were modified, and no `sudo` was required.

## 2026-12-23 — `gt_mh01_tum.txt` failed strict unit-quaternion check in `evo_traj --full_check`

- **Command:** `evo_traj tum results/gt_mh01_tum.txt --full_check --no_warnings`
- **Symptom:** `quaternions: invalid (must be unit quaternions)` (all other checks `SE(3) conform`, `array shapes`, `nr. of stamps`, `timestamps` passed).
- **Diagnosis:** Measuring all `36,382` poses in `results/gt_mh01_tum.txt` (converted from `data/euroc_mh01/mav0/state_groundtruth_estimate0/data.csv`) gave quaternion norm range `[0.999999222, 1.000067541]`, `max_abs_err = 6.754e-05` (worst at row `2849`, `t=1403636595.083556`, `norm=1.000067541`).
- **Fix / Verification:** Verified that normalizing GT quaternions into a temporary file produces identical results to all 6 printed decimals on `rate05` (`ATE rmse 0.248062`, `mean 0.236381`, `max 0.383460`; `RPE angle_deg rmse 1.241007`, `mean 0.656403`, `max 7.520685`). Kept the unmodified `evo_traj euroc --save_as_tum` output in `results/gt_mh01_tum.txt`.

## 2026-12-24 — `run_mh01_rviz.sh` left orphan `vins_fusion_ros2_node` on shutdown

- **Command:** Initial live smoke test of `scripts/run_mh01_rviz.sh 0.5 /tmp/mh01_rviz_test`
- **Symptom:** After `cleanup()` terminated `rviz2` and `ros2 bag play`, `vins_fusion_ros2_node` (PID `17585`, `293%` CPU) remained running.
- **Diagnosis:** Launching via `ros2 run vins_fusion_ros2 vins_fusion_ros2_node` spawns the C++ binary as a child process of the Python `ros2 run` wrapper; signaling `$VINS_PID` killed only the wrapper, leaving the child running.
- **Fix:** Updated `scripts/run_mh01_rviz.sh` to invoke the installed binary directly (`$HOME/odometry_project/ws/install/vins_fusion_ros2/lib/vins_fusion_ros2/vins_fusion_ros2_node --ros-args ...`) and added a `STOPPING` flag in `cleanup()`. Verified with `SIGTERM` on live runs at both `0.5` and `0.3`: `vins_fusion_ros2_node`, `rviz2`, and `ros2 bag play` all exited cleanly with `NONE` left over.

## 2026-12-24 — Upstream `vins_rviz_config.rviz` references unpublished `/camera_pose_visual`

- **Command / Check:** `ros2 topic list -t` while `vins_fusion_ros2_node` and `ros2 bag play` were running.
- **Symptom:** Upstream `ws/src/vins_fusion_ros2/config/vins_rviz_config.rviz` enables a `MarkerArray` display on `/camera_pose_visual`, which is not published by `vins_fusion_ros2_node`, and omits an `Odometry` display for `/odometry`.
- **Diagnosis:** Confirmed in both `src/vins_estimator.cpp` and live `ros2 topic list -t` output that the node publishes `/odometry`, `/path`, `/imu_propagate`, `/keyframe_pose`, `/image_track`, `/point_cloud`, `/margin_cloud`, `/keyframe_point`, and `/tf` (`world -> body -> camera`), not `/camera_pose_visual`.
- **Fix:** Built `config/mh01.rviz` starting from the upstream config: removed `/camera_pose_visual`, added `TF` (`world`, `body`, `camera`), `Odometry` (`/odometry`, arrow, `Keep: 1`), and `PointCloud` (`/point_cloud`), kept `Path` (`/path`), `Image` (`/image_track`), `PointCloud` (`/margin_cloud`, `/keyframe_point`), and disabled `Image` (`/cam0/image_raw`) by default. Lowered RViz `Frame Rate` from `30` to `15` and sized window to `1600x900` (fits `1920x1080` WSLg display).

## 2026-12-24 — Harmless RViz startup warnings & CPU/rate check with RViz2 under WSLg

- **Observation 1 (logs):** `rviz2.log` reported standard `Stereo is NOT SUPPORTED`, `OpenGl version: 4.1 (GLSL 4.1)`, and one startup warning when the bag's first `/clock` arrived: `Detected jump back in time. Resetting RViz.` / `Clearing TF buffer.`. No crash, no black window, no Qt/WSLg errors; `xwininfo` confirmed window `1600x900` opened cleanly.
- **Observation 2 (rate `0.5` vs `0.3` with RViz2):**
  - At `rate=0.5` (`~6m 16s` bag playback): `vins_fusion_ros2_node` `283%–292%` CPU (`167–192 MiB` RSS), `rviz2` `46.8%–48.7%` CPU (`230–234 MiB` RSS), RAM used `657–744 MiB` (`~6.9 GiB` available); `/path` effective sim rate `13.96 Hz` (early steady) and `12.87 Hz` (active flight ~2 min in) vs `20.0 Hz` max (`~6.4–7.0` updates/s wall-clock).
  - At `rate=0.3` (`~10m 26s` bag playback): `vins_fusion_ros2_node` `156%–195%` CPU (`137–156 MiB` RSS), `rviz2` `40.7%–42.1%` CPU (`223 MiB` RSS), RAM used `667–688 MiB` (`~7.0 GiB` available); `/path` effective sim rate `18.80 Hz` (nearly full `20.0 Hz`).
  - Kept default rate `0.5` in `scripts/run_mh01_rviz.sh` (matches Step 4's main run) and documented `0.3` as an optional lower-CPU command argument when also running screen recording software on Windows.

## 2026-12-24 — `vins_fusion_ros2` has no initialization branch for monocular without IMU (`imu: 0, num_of_cam: 1`)

- **Command / Inspection:** Inspected `ws/src/vins_fusion_ros2/vins/src/estimator/estimator.cpp:426-441` and `vins/include/vins/estimator/parameters.h:150-198` while preparing `config/own_mono_config.yaml`.
- **Symptom / Finding:** Although `parameters.h:194` defines `bool isMonoWithoutImu() const`, `Estimator::processInitialization()` handles only `isMonoWithImu()` (`imu: 1, num_of_cam: 1`), `isStereoWithImu()` (`imu: 1, num_of_cam: 2`), and `isStereoWithoutImu()` (`imu: 0, num_of_cam: 2`). There is no branch for `isMonoWithoutImu()` (matching the upstream config comment `#support: 1 imu 1 cam; 1 imu 2 cam; 2 cam`). Additionally, `parameters.h:150-154` resolves `cam0_calib` relative to the directory containing `config_file`, and `parameters.h:174-177` forces `estimate_extrinsic = FIXED` and `estimate_td = 0` when `imu == 0`.
- **Status / Mitigation:** Kept `config/own_mono_config.yaml` with `imu: 0, num_of_cam: 1` as requested for the template, and documented the limitation prominently in `config/own_mono_config.yaml`, `SETUP.md`, and `README.md`. To run on real handheld footage with unmodified `vins_fusion_ros2`, switch `imu: 1` with a synchronized `/imu0` CSV passed to `scripts/video_to_ros2bag.py` and supply a calibrated `body_T_cam0` (or use stereo).

## 2026-12-24 — Synthetic end-to-end test of `run_own.sh` produced `0` poses (expected on synthetic data)

- **Command:** `~/odometry_project/scripts/run_own.sh "$TDIR/vid.avi" "$TDIR/imu_good.csv" "$TDIR/cam_test.yaml" --rate 0.5 --imu-offset 0.25 --out "$TDIR/own_out"` (synthetic `640x480` `20 FPS` 2D-shifted video + constant-gravity `200 Hz` IMU CSV).
- **Symptom:** Pipeline completed with exit code `0` and `vins_fusion_ros2_node` ran cleanly (`USE_IMU: 1`, `STEREO: 0`, `Average acceleration: 0 0 9.81`, `init R0: Identity`), but recorded `0` poses (`NOTE: Fewer than 2 poses recorded`).
- **Diagnosis:** Expected — the synthetic video only applies 2D image shifts with no real 3D camera motion/parallax synchronized with the synthetic IMU stream, so monocular-IMU initialization cannot succeed. No crash, no YAML parse error, and zero orphan processes remained.
- **Note on `check_imu_csv.py` gap threshold:** In the synthetic `imu_bad.csv` test, removing a single `200 Hz` sample produced `dt_max = 10.0 ms` (`2.0x` median `dt = 5.0 ms`), which is below the `> 2.5x median dt` gap threshold (`0` gaps reported). Missing 2+ consecutive samples (`>= 15 ms`) triggers the gap warning.
