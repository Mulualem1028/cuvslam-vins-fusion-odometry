# Odometry from Papers to Real Data: cuVSLAM and VINS-Fusion

**Course:** Introduction to Robotics and Intelligent Systems  
**Institution:** Addis Ababa University, BSc in Software Engineering  
**Academic Year:** 2026  
**Lecturer:** Mohammed Sraj (MSc AI)  
**Combination:** 17 — cuVSLAM (Korovko et al., 2025) and VINS-Fusion (Qin et al., 2019)  
**Student Name:** ________________________  
**Student ID:** ________________________  

---

## Abstract

This report studies two visual-inertial odometry and SLAM frameworks from Combination 17: cuVSLAM (Korovko et al., 2025) and VINS-Fusion (Qin et al., 2019). First, it reviews the core principles of visual and LiDAR odometry, including pipelines, drift sources, IMU integration, and characteristic failure modes. Second, it summarizes and compares both papers across sensor suites, datasets, accuracy metrics, runtime, hardware requirements, and failure cases, highlighting differences in their evaluation protocols. Third, because cuVSLAM requires an NVIDIA GPU and the test laptop is CPU-only, only VINS-Fusion was replicated using the ROS 2 Humble port `vins_fusion_ros2` on EuRoC `MH_01_easy` in stereo+IMU mode. At half-speed playback (rate 0.5), the run achieved an absolute pose error RMSE of 0.248 m (3,173 poses), closely matching the 0.24 m reported by Qin et al., while rate 1.0 skipped frames and yielded 0.228 m (2,095 poses).

---

## 1. Introduction

Estimating a robot's 6-DoF position and orientation in real time is a foundational task in autonomous navigation, aerial flight, augmented reality, and mobile robotics. Because each sensor has distinct strengths and weaknesses—cameras are inexpensive and information-rich but scale-ambiguous in monocular mode and sensitive to lighting, whereas inertial measurement units (IMUs) track fast motion at high frequency but drift quickly when integrated alone—modern state estimators rely on multi-sensor fusion.

This report covers Parts 1–4 of the assignment for Combination 17: **cuVSLAM** by Korovko et al. [1], a CUDA-accelerated visual SLAM library supporting single, stereo, RGB-D, visual-inertial, and multi-stereo rigs, and **VINS-Fusion** by Qin et al. [2], a general optimization-based sliding-window framework supporting stereo, monocular+IMU, and stereo+IMU configurations. On the available hardware (Intel Core i5-8365U CPU, 7.7 GiB RAM, no NVIDIA GPU, running Ubuntu 22.04.5 LTS inside WSL2), **cuVSLAM was not run** because it requires CUDA on an NVIDIA GPU. VINS-Fusion was replicated on the EuRoC MAV `MH_01_easy` sequence [3] using the ROS 2 Humble port `yangfuyuan/vins_fusion_ros2` [4], and evaluated with `evo` [5]. Handheld camera experiments (Part 5) are deferred to Appendix A.

---

## 2. Background

### 2.1 Visual Odometry

Visual odometry (VO) estimates incremental camera motion from consecutive image frames. A typical sparse, feature-based VO pipeline follows five stages: (1) **image acquisition and preprocessing** (undistortion and optional pyramid construction); (2) **feature detection and tracking or matching**, using corner detectors such as Shi–Tomasi and pyramidal Lucas–Kanade (KLT) optical flow or descriptor matching; (3) **pose estimation**, solving epipolar geometry (e.g., fundamental/essential matrix) for initialization or Perspective-n-Point (PnP) / bundle adjustment to minimize reprojection error; (4) **triangulation and local mapping** of 3D landmarks over keyframes; and (5) **pose chaining** to accumulate the trajectory. Direct or dense variants skip explicit keypoints and instead minimize photometric intensity (and depth) residuals directly over pixels.

Because VO composes relative frame-to-frame motions without global references, small errors accumulate as **drift**. Key drift sources include feature-tracking noise and outliers, imperfect intrinsic/extrinsic camera calibration, scale drift (most severe in monocular VO, where absolute metric scale is unobservable), rolling-shutter distortion, and linearization errors accumulated in local windows. An **IMU** complements cameras by measuring linear acceleration and angular velocity at high rate (typically 100–200 Hz). Between camera frames, IMU preintegration predicts relative motion, bridges short visual dropouts, resolves metric scale for monocular cameras, and observes gravity to constrain roll and pitch drift. A classic **failure case** of VO is **aggressive motion blur or low-texture scenes** (such as turning rapidly toward a blank white wall): the tracker loses feature correspondences across frames, causing pose estimation to jump, lose scale, or diverge entirely because geometric constraints vanish.

### 2.2 LiDAR Odometry

LiDAR odometry estimates 3D robot motion by aligning sequential range scans (point clouds) produced by spinning or solid-state laser scanners. A standard pipeline—exemplified by LOAM [6]—consists of: (1) **point cloud acquisition and deskewing** (compensating for sensor motion during a sweep); (2) **downsampling and feature extraction**, commonly selecting sharp edge points and smooth planar surface points via local curvature (or using all points in dense ICP variants); (3) **scan-to-scan or scan-to-map registration**, using Iterative Closest Point (ICP) or point-to-edge/point-to-plane least-squares minimization; (4) **local map update** inside a sliding window or voxel grid; and (5) **pose integration**. Because LiDAR directly measures metric 3D geometry with its own illumination, it operates reliably in darkness and requires no scale recovery.

Like VO, LiDAR odometry accumulates **drift** over distance. Primary drift sources include sparse vertical resolution causing weak constraints along certain axes (e.g., pitch/z), motion distortion within each scan when moving rapidly, dynamic objects (cars, pedestrians) violating static-world assumptions, imperfect point-to-plane associations, and sensor range noise or calibration offsets between multiple sensors. Fusing an **IMU** mitigates motion distortion via continuous scan deskewing, provides accurate initial pose guesses to prevent ICP from converging to wrong local minima, constrains roll and pitch via gravity, and preserves pose estimates during brief geometric dropouts or fast rotations. A classic **failure case** of LiDAR odometry is **geometric degeneracy in long, featureless corridors or tunnels**: planar walls remain identical along the travel axis, leaving forward translation unobservable so the estimator "slips" and severely underestimates traveled distance.

---

## 3. The Two Papers

### 3.1 Paper Form — cuVSLAM (Korovko et al., 2025)

| Field | Summary |
|---|---|
| **Citation** | A. Korovko et al., "cuVSLAM: CUDA accelerated visual odometry and mapping," *arXiv:2506.04359v3*, Jul. 2025 (header date 2025-8-23; 23 pp.) [1]. |
| **Problem** | Traditional VSLAM systems struggle to run in real time on resource-constrained edge platforms, are often tied to a fixed sensor layout, and underuse GPU acceleration. The authors aim to build a modular, CUDA-accelerated visual SLAM library supporting 1 to 32 cameras plus optional IMU and depth sensors (p. 1). |
| **Method (5 steps)** | 1. **Startup & 2D feature selection:** Build a Frustum Intersection Graph (FIG) for multi-camera rigs (p. 4) and extract Shi–Tomasi keypoints uniformly across an $N \times M$ image grid (pp. 2–3).<br>2. **2D tracking & keyframing:** Track features using coarse-to-fine pyramidal Lucas–Kanade with NCC filtering; on keyframes, run cross-camera tracking and triangulate 3D landmarks (pp. 3–5).<br>3. **Frontend pose estimation:** Solve per-frame 6-DoF pose via PnP (mono/stereo/multi-stereo), a 15-DoF visual-inertial factor graph with gravity initialization and IMU preintegration (stereo-inertial), or dense intensity + depth + point-to-point GPU Levenberg–Marquardt (mono-depth) (pp. 4–7).<br>4. **Local map refinement:** Refine the local sliding-window map asynchronously using CUDA-accelerated sparse bundle adjustment (SBA) with the Schur complement (pp. 3, 6).<br>5. **Global loop closure & PGO:** Maintain a global map with $9 \times 9$ pyramid patches, query nearby poses with a kd-tree, verify tracks, solve relative pose, and run pose graph optimization (pp. 7–8). |
| **Sensors & datasets** | **Modes:** Mono, Mono-Depth (RGB-D), Stereo, Stereo-Inertial, Multi-Stereo (4 stereo pairs tested). **Datasets:** AR-table, ICL-NUIM, TUM RGB-D (Mono-Depth); EuRoC (excl. `V203` for Stereo*), KITTI seq. 0–10 (Stereo); EuRoC (all seqs), TUM-VI Room (Stereo-Inertial); TartanAir V2 Hard (539 seqs odometry / 506 SLAM), TartanGround (216 odometry / 32 SLAM), proprietary R2B wheeled-robot dataset with 4 Hawk stereo cameras (pp. 9–11, 15–19). |
| **Metrics** | `avgRTE` (%), `avgRE` (deg), and `RMSE APE` (m) computed via `evo` with trajectory alignment **and scale correction** (p. 9). Appendix A.1 also reports KITTI 100–800 m segment metrics (p. 16), TUM-VI 1 s RPE (p. 16), and AR-table ATE in cm/deg (p. 17). |
| **Main results (table & page)** | **Table 2 (p. 9):** EuRoC Stereo\* — cuVSLAM Odom `0.29% / 1.96° / 0.13 m`, SLAM `0.17% / 1.12° / 0.054 m`. EuRoC Stereo-Inertial — Odom `0.39% / 2.69° / 0.19 m`, SLAM `0.29% / 2.27° / 0.13 m`. KITTI Stereo — Odom `0.33% / 1.14° / 3.00 m`, SLAM `0.27% / 0.93° / 1.98 m`. **Table 3 (p. 11):** R2B Multi-Stereo — Odom `0.18% / 1.15° / 0.28 m`, SLAM `0.11% / 0.70° / 0.18 m`. **Table 1 (p. 8):** Track call time (RTX 4090 / Jetson AGX Orin 64 GB, 768×480): Stereo `0.4 / 1.8 ms`, Stereo-Inertial `1.3 / 3.8 ms`, 3-stereo `1.4 / 2.3 ms`, Mono-Depth `5.9 / 15.1 ms` (640×480). |
| **One stated limitation** | Multi-camera mode requires **hardware-synchronized images** across cameras (p. 5). The authors also note that Mono-Depth at 720p averages `37.7 ms` per callback (> `33.3 ms` budget at 30 FPS), causing Jetson Orin AGX to skip roughly half the frames (p. 20). |

### 3.2 Paper Form — VINS-Fusion (Qin et al., 2019)

| Field | Summary |
|---|---|
| **Citation** | T. Qin, J. Pan, S. Cao, and S. Shen, "A general optimization-based framework for local odometry estimation with multiple sensors," *arXiv:1901.03638v1*, Jan. 2019 (7 pp.) [2]. |
| **Problem** | Most odometry algorithms target a single sensor or fixed sensor suite, making them hard to port across platforms or keep operating when a sensor fails. The authors propose a general optimization-based factor-graph framework that freely combines multiple sensors (p. 1). |
| **Method (5 steps)** | 1. **Factor-graph state formulation:** Define states over body poses $(p, R)$, landmark inverse depths $\lambda$, and optional IMU states $(v, b_a, b_g)$, casting estimation as MLE / nonlinear least squares (p. 3).<br>2. **Camera factors:** Detect corner features [7], track across frames via KLT optical flow [8] (and left-to-right for stereo), and form temporal/spatial reprojection residuals (p. 3).<br>3. **IMU factors:** Preintegrate high-rate IMU measurements on the manifold between consecutive frames to obtain relative $(\alpha, \beta, \gamma)$, bias random-walk terms, and covariances (p. 4).<br>4. **Sliding-window optimization:** Sum active sensor factors (stereo, mono+IMU, or stereo+IMU) and solve nonlinear least squares using Gauss–Newton / Levenberg–Marquardt in Ceres Solver (p. 4).<br>5. **Marginalization:** Keep 10 spatial camera frames in the sliding window; when a new keyframe arrives, marginalize out the oldest frame's states and factors via the Schur complement into a prior $(H_p, b_p)$ (p. 4). |
| **Sensors & datasets** | **Modes:** Stereo only, Mono+IMU, Stereo+IMU. **Datasets:** EuRoC MAV (all 11 sequences: 752×480 monochrome 20 FPS stereo, 200 Hz IMU, VICON / Leica MS50 GT, p. 5) and a self-developed outdoor handheld dataset (3 loops, 223.70–232.13 m: 20 Hz stereo, 200 Hz DJI A3 IMU, GPS GT, p. 6). |
| **Metrics** | RMSE of ATE (m) after alignment with Horn's method [9] (Table I p. 5, Table II p. 6), and RPE plots over 2–40 m segments using Geiger et al. [10] (Figs. 4–5 p. 5, Fig. 8 p. 6). |
| **Main results (table & page)** | **Table I (p. 5), EuRoC RMSE ATE (m):** `MH_01` (79.84 m): stereo `0.54`, mono+IMU `0.18`, stereo+IMU `0.24`, OKVIS `0.16`. Across all 11 sequences: stereo fails (`x`) on `V1_03` and `V2_03`; mono+IMU ranges `0.06–0.26 m`; stereo+IMU ranges `0.10–0.39 m`. **Table II (p. 6), outdoor RMSE (m):** `outdoor1` (223.70 m): stereo `1.85`, mono+IMU `0.71`, stereo+IMU `0.52`; `outdoor2` (229.91 m): `2.35 / 0.56 / 0.43`; `outdoor3` (232.13 m): `2.59 / 0.65 / 0.75`. |
| **One stated limitation** | The paper formulates **local odometry without global sensor fusion**, noting that extending the framework with global sensors (e.g., GPS) is future work (p. 6). The authors also note that stereo+IMU does not always outperform mono+IMU because it requires more accurate intrinsic and extrinsic calibration (p. 5). |

### 3.3 Comparison Table and Protocol Differences

| Criterion | cuVSLAM (Korovko et al., 2025) [1] | VINS-Fusion (Qin et al., 2019) [2] |
|---|---|---|
| **Sensors supported** | 1–32 RGB cameras (mono, stereo, multi-stereo), optional depth (RGB-D) & IMU | Stereo, mono+IMU, stereo+IMU (general factor formulation allows others) |
| **Datasets evaluated** | EuRoC, KITTI, TUM-VI Room, AR-table, ICL-NUIM, TUM RGB-D, TartanGround, TartanAir V2, R2B | EuRoC (11 seqs), custom outdoor handheld (3 loops, 223.70–232.13 m) |
| **Reported error (EuRoC)** | Table 2 (p. 9), avg across seqs: Stereo-Inertial Odom `0.19 m` APE RMSE (`0.39%` avgRTE, `2.69°` avgRE); SLAM `0.13 m` (`0.29%`, `2.27°`). Stereo\* SLAM `0.054 m` (excl. `V203`). Per-sequence `MH_01`: not reported. | Table I (p. 5), per-seq ATE RMSE: `MH_01` mono+IMU `0.18 m`, stereo+IMU `0.24 m`, stereo `0.54 m`. Range across 11 seqs: mono+IMU `0.06–0.26 m`, stereo+IMU `0.10–0.39 m`. |
| **Runtime (per frame)** | Table 1 (p. 8): Stereo-Inertial `1.3 ms` (RTX 4090), `3.8 ms` (Jetson AGX Orin); Stereo `0.4 / 1.8 ms`; Mono-Depth `5.9 / 15.1 ms` | Not reported in paper `[CHECK]` |
| **Hardware used** | Table 1 (p. 8): Intel i7-14700 + RTX 4090; Jetson AGX Orin 64 GB (MAXN); Jetson Orin Nano Super 25W (App. A.2). Accuracy runs' exact host: not specified `[CHECK]` | Not reported in paper `[CHECK]` |
| **Failure cases** | Mono-Depth drops ~50% of frames at 720p/30 FPS on Orin AGX (p. 20) and ~30% at 424×240 on Orin Nano (p. 21); hard 6-DoF TartanAir V2 Hard avg APE `5.24 m` Odom / `4.99 m` SLAM (Table 3, p. 11); requires HW sync in multi-camera mode (p. 5) | Stereo-only fails (`x`) on `V1_03` and `V2_03` due to aggressive motion (Table I, p. 5); stereo+IMU degrades if intrinsic/extrinsic calibration is inaccurate (p. 5); local odometry accumulates drift without global sensors (p. 6) |

**Why one method performs better:** On accuracy and scalability, cuVSLAM generally achieves lower reported error on EuRoC and handles far larger camera arrays and harder environments in real time because it pairs GPU-parallelized tracking, asynchronous CUDA sparse bundle adjustment, and full backend loop closure with pose graph optimization (reducing Stereo-Inertial EuRoC avg APE RMSE from `0.19 m` in Odom mode to `0.13 m` in SLAM mode, Table 2 p. 9). It can also fuse multiple stereo pairs to widen the field of view and survive partial camera occlusions (Section 4.1–4.2, pp. 11–12). By contrast, VINS-Fusion's local odometry paper prioritizes lightweight CPU flexibility across sensor suites without GPU acceleration or loop closure, making it far easier to deploy on commodity CPUs (like the laptop in this project) at the cost of higher drift over long trajectories and no multi-stereo occlusion resilience.

**Differences in evaluation protocols:** The two papers cannot be compared number-for-number without caution. First, cuVSLAM reports **dataset-averaged** metrics on EuRoC (with Stereo\* excluding `V203`), whereas VINS-Fusion reports **per-sequence** ATE RMSE for all 11 sequences. Second, cuVSLAM explicitly applies `evo` trajectory alignment **with scale correction** (p. 9), whereas VINS-Fusion aligns using Horn's method [9] without stating scale correction. Third, cuVSLAM separates **odometry-only** from **SLAM (with loop closure)** modes, while the VINS-Fusion paper evaluates **local odometry only** (no loop closure). Fourth, cuVSLAM's Table 1 reports timing on dedicated RTX 4090 / Jetson GPUs (768×480), whereas Qin et al. omit runtime and hardware specifications.

---

## 4. Experimental Setup and Problems

### 4.1 Hardware, Software, and Versions

Because **cuVSLAM requires CUDA on an NVIDIA GPU** and this laptop has none, **cuVSLAM was not run**. Only VINS-Fusion was built and executed, CPU-only, using the ROS 2 Humble port `yangfuyuan/vins_fusion_ros2` [4] with no source modifications.

| Component | Value (from `SETUP.md` and `docs/report_facts.md`) |
|---|---|
| Host / WSL | Windows 10.0.26300 / WSL2 `3.0.5.0` (distro `Ubuntu-22.04`; default distro is Ubuntu 26.04) |
| OS / Kernel | Ubuntu `22.04.5 LTS` (`jammy`), Linux `6.18.58.1-microsoft-standard-WSL2` |
| CPU / RAM / GPU | Intel Core i5-8365U @ 1.60 GHz (4 cores / 8 threads), `7.7 GiB` RAM (+`2.0 GiB` swap), **no NVIDIA GPU** (WSLg OpenGL 4.1 via Intel UHD 620) |
| ROS 2 | Humble (`ros-humble-desktop 0.10.0`, `ros-humble-rviz2 11.2.29`, `ros-humble-ros2cli 0.18.20`) |
| Build toolchain / libs | `g++ 11.4.0`, CMake `3.22.1`, OpenCV `4.5.4`, Eigen `3.4.0`, Ceres `2.0.0`, glog `0.5.0` |
| Evaluation tools | `evo 1.38.0`, `numpy 1.24.4` (pinned `<1.25`), `scipy 1.8.0`, `matplotlib 3.10.9` (user pip; system `3.5.1`), `rosbags 0.11.11` |
| Repository & commit | `yangfuyuan/vins_fusion_ros2`, branch `main`, commit `0cdd0224b210ec40fdd951eca8a1973c18a7dc26` (`2026-03-27`) |
| Dataset & sequence | EuRoC MAV `MH_01_easy` (ETH Research Collection, DOI `10.3929/ethz-b-000690084`), converted to ROS 2 `.db3` bag (`2.5 GiB`, `187.756 s`, `47,283` msgs: 3,682 `/cam0`, 3,682 `/cam1`, 36,820 `/imu0`, 3,099 `/leica/position`) |

### 4.2 Changed Parameters and Build/Run Settings

Only `output_path` was changed in `config/euroc_stereo_imu_config_mh01.yaml` (all estimator parameters remain upstream defaults, including `use_gpu: 0`, `max_cnt: 150`, `freq: 10`, `max_solver_time: 0.04`, `max_num_iterations: 8`, `acc_n: 0.1`, `gyr_n: 0.01`, `load_previous_pose_graph: 0`):

| Area | Default / Old | Used Here | Reason |
|---|---|---|---|
| `output_path` | `"~/output/"` | `"/home/zbook/odometry_project/results/mh01_stereo_imu"` | Store node output inside project |
| `use_sim_time` | `false` | `true` | Synchronize node & RViz to bag `/clock` |
| `colcon` `--parallel-workers` | CPU count | `2` | Avoid exhausting 7.7 GiB RAM (`7m 45s` build, 0 errors, 42 warnings) |
| Bag playback `--rate` | `1.0` | `0.5` (main), `1.0` (comparison) | CPU-only i5-8365U skips frames at 1.0 |
| `numpy` (user pip) | `2.2.6` | `1.24.4` (`>=1.23,<1.25`) | ABI compatibility with system `scipy 1.8.0` and ROS 2 Humble |
| `eval_mh01.sh` `evo` flags | defaults | `-a` (SE(3), scale `1.0`), `--t_max_diff 0.01`, RPE `--delta 1 --delta_unit m --all_pairs` | Standard metric comparison |
| `config/mh01.rviz` | upstream config | Removed `/camera_pose_visual`; added `TF`, `/odometry`, `/point_cloud`; `Frame Rate: 15`; `1600×900` | Matches topics actually published by `vins_fusion_ros2_node` |

### 4.3 Problems Encountered

Table summarizes the main technical problems logged in `LOG.md`:

| Symptom | Diagnosis | Fix / Workaround |
|---|---|---|
| `Ubuntu 26.04.1 LTS` opened by default, no `/opt/ros` | Default WSL distro is `Ubuntu`, not `Ubuntu-22.04` | Always pass `-d Ubuntu-22.04` |
| `robotics.ethz.ch` URL timed out (HTTP 28) | Legacy ETH host retired; migrated to Research Collection | Fetched only `MH_01_easy.zip` via HTTP Range requests (`download_euroc_mh01.py`), CRC32 verified |
| `ValueError: numpy.dtype size changed` in `evo` | `pip install evo` upgraded NumPy to `2.2.6`, breaking system `scipy 1.8.0` | Pinned `numpy>=1.23,<1.25` (`1.24.4`) |
| `ImportError: cannot import name 'docstring' from 'matplotlib'` | System `matplotlib-3.5.1-nspkg.pth` shadowed pip `matplotlib 3.10.9`'s `mpl_toolkits` | Added temporary `sitecustomize.py` shim in `eval_mh01.sh` |
| `vio.csv` remained `0` bytes | Upstream `parameters.h:117-121` opens and immediately closes `vio.csv` without writing | Added `scripts/record_odom.py` recording `/odometry` to `vio_tum.txt` |
| `AMENT_TRACE_SETUP_FILES: unbound variable` | ROS 2 `setup.bash` fails under `set -u` | Wrapped `source` lines with `set +u` / `set -u` |
| CPU frame skipping at playback rate `1.0` | 4-core CPU averaged `359.2%`, dropping poses (`2,095` poses, max gap `0.50 s`) | Re-ran at rate `0.5` (`3,173` poses, max gap `0.25 s`, avg CPU `291.6%`) |
| Orphan `vins_fusion_ros2_node` after `run_mh01_rviz.sh` exit | `ros2 run` wrapper left its C++ child running on shutdown | Launched installed binary directly (applied to both `run_mh01_rviz.sh` and `run_mh01.sh`) |
| `gt_mh01_tum.txt` flagged non-unit quaternions | Source GT norm error up to `6.754e-05` | Verified normalizing GT gives identical results to 6 decimals; kept unmodified file |

---

## 5. Results

### 5.1 Quantitative Evaluation on EuRoC `MH_01_easy`

Both runs used stereo+IMU mode, initialized cleanly (`Initialization complete. Switching to NON_LINEAR mode.`), and were evaluated against `results/gt_mh01_tum.txt` (`36,382` poses, `181.905 s`, full path length `80.626 m`) using SE(3) Umeyama alignment without scale correction (`scale = 1.0`, `t_max_diff = 0.01 s`, `max_match_diff = 0.000 ms`) and 1 m `--all_pairs` RPE.

| Metric | Rate `0.5` (main run) | Rate `1.0` (comparison) | VINS-Fusion Paper Table I (p. 5) |
|---|---:|---:|---:|
| Recorded / matched poses | `3,173` / `3,153` | `2,095` / `2,077` | Not reported |
| Est. path length, full (m) | `78.129` | `77.902` | GT listed as `79.84` |
| Max time gap `dt_max` (s) | `0.250` (`0` gaps > 0.25 s) | `0.500` (`28` gaps > 0.25 s) | — |
| Avg / max node CPU (%) | `291.6` / `329.0` | `359.2` / `392.0` | — |
| Peak node RSS (MiB) | `181.1` | `183.8` | — |
| **ATE trans RMSE (m)** | **`0.248`** (`0.248062`) | **`0.228`** (`0.227985`) | **`0.24`** (stereo+IMU) |
| ATE trans mean / median (m) | `0.236` / `0.244` | `0.218` / `0.239` | — |
| ATE trans min / max / std (m) | `0.081` / `0.383` / `0.075` | `0.069` / `0.400` / `0.068` | — |
| **RPE trans RMSE, 1 m (m)** | **`0.038`** (`0.037515`, 3,079 pairs) | **`0.037`** (`0.036517`, 2,024 pairs) | — |
| RPE trans mean / max (m) | `0.033` / `0.082` | `0.032` / `0.090` | — |
| **RPE rot RMSE, 1 m (deg)** | **`1.241`** (`1.241007`, 3,079 pairs) | **`0.817`** (`0.817100`, 2,024 pairs) | — |
| RPE rot mean / max (deg) | `0.656` / `7.521` | `0.483` / `7.040` | — |

### 5.2 Trajectory and RViz Visualization

![SE(3)-aligned estimated trajectory vs ground truth on EuRoC MH_01_easy at rate 0.5](../results/plots/traj_xy_mh01_rate05_trajectories.png)  
*Figure 1. Top-down (`xy`) SE(3)-aligned VINS-Fusion stereo+IMU trajectory vs ground truth on EuRoC `MH_01_easy` at playback rate 0.5 (`results/plots/traj_xy_mh01_rate05_trajectories.png`).*

![RViz2 visualization of VINS-Fusion on EuRoC MH_01_easy](../results/mh01_rviz.png)  
*Figure 2. RViz2 visualization showing `/path`, `/odometry`, `TF`, point clouds, and `/image_track` (`results/mh01_rviz.png`). `[CHECK: file results/mh01_rviz.png does not exist yet on disk; save final Phase 2 screenshot there before PDF export — an earlier capture exists at C:/Users/zbook/Pictures/Screenshots/Screenshot (1198).png]`.*

### 5.3 Comparison with VINS-Fusion Paper (`MH_01_easy`)

Our main stereo+IMU run (rate `0.5`) achieved an ATE RMSE of **`0.248 m`**, compared with **`0.24 m`** reported by Qin et al. in Table I (p. 5) [2] — a difference of **`+0.008 m`** (very close replication). At rate `1.0`, our single run yielded **`0.228 m`** (`-0.012 m` vs the paper). Several factors explain the small differences:

1. **Software stack & port:** This project ran the community ROS 2 Humble port `yangfuyuan/vins_fusion_ros2` (`0cdd0224`) rather than HKUST's original ROS 1 code, with newer dependencies (Ceres `2.0.0`, OpenCV `4.5.4`, Eigen `3.4.0`).
2. **CPU-bound playback and pose sampling:** Even at rate `0.5`, 13 gaps exceeded `0.15 s` (`dt_max = 0.25 s`, `86.7%` of intervals at `0.05 s`). At rate `1.0`, 137 gaps exceeded `0.15 s` (`dt_max = 0.50 s`), leaving `2,095` poses instead of `3,173`.
3. **Evaluation details:** Qin et al. report Horn's alignment [9] and a `MH_01` length of `79.84 m`, without specifying `t_max_diff` or pose count. Our `evo` evaluation used Umeyama SE(3) (`t_max_diff = 0.01 s`, `gt_mh01_tum.txt` full length `80.626 m`, matched `3,153` poses at rate `0.5`).
4. **Non-determinism / single runs:** Multi-threaded feature tracking and optimization produce slight run-to-run variance; each rate was executed once, so the slightly lower error at rate `1.0` does not demonstrate that full-speed frame skipping is more accurate.

---

## 6. Discussion

Replicating VINS-Fusion on a CPU-only laptop confirmed that classical sliding-window optimization remains practical without a GPU when bag playback is throttled to half speed (`rate 0.5` consumed ~`292%` CPU and `< 190 MiB` RSS). Two notable engineering lessons emerged: first, upstream ROS 2 ports can carry silent quirks (here, `vio.csv` is opened and closed empty, and the default RViz config references unpublished `/camera_pose_visual`), so inspecting source code and live ROS topics is essential. Second, system-vs-pip dependency conflicts (`numpy 2.2.6` vs `scipy 1.8.0` and dual `matplotlib` installs) required careful pinning and isolation rather than blind upgrades.

The main limitation of this study is the **absence of an experimental cuVSLAM run**, due solely to the lack of an NVIDIA GPU. Consequently, cuVSLAM comparisons rely entirely on published results from Korovko et al. [1], whose evaluation protocol differs from Qin et al. [2] (dataset averages and scale-corrected APE vs per-sequence rigid SE(3) alignment). Within our own runs, **repeatability was not tested** (one run per playback rate), and only one EuRoC sequence (`MH_01_easy`, the easiest Machine Hall trajectory) was evaluated — harder sequences with rapid motion or dark lighting were not tested `[CHECK]`.

---

## 7. Conclusion

This report examined visual and LiDAR odometry fundamentals, analyzed cuVSLAM [1] and VINS-Fusion [2] side by side, and replicated VINS-Fusion stereo+IMU on EuRoC `MH_01_easy` in ROS 2 Humble on a CPU-only WSL2 laptop. At half-speed playback (`rate 0.5`), VINS-Fusion closely reproduced the published benchmark accuracy (**`0.248 m` ATE RMSE** vs **`0.24 m`** in Qin et al., Table I p. 5), with **`0.038 m`** 1 m translation RPE and **`1.241°`** 1 m rotation RPE over 3,153 matched poses. Full-speed playback (`rate 1.0`) skipped frames (`2,095` poses) under heavy CPU load (`359.2%` avg). cuVSLAM was studied purely from its paper due to GPU hardware constraints. Remaining work consists of saving the final RViz screenshot (`results/mh01_rviz.png`), recording demo videos, and completing the handheld phone experiment (Part 5, Appendix A).

---

## References

[1] A. Korovko, D. Slepichev, A. Efitorov, A. Dzhumamuratova, V. Kuznetsov, J. Biswas, H. Rabeti, and S. Pouya, "cuVSLAM: CUDA accelerated visual odometry and mapping," *arXiv preprint arXiv:2506.04359v3*, Jul. 2025.

[2] T. Qin, J. Pan, S. Cao, and S. Shen, "A general optimization-based framework for local odometry estimation with multiple sensors," *arXiv preprint arXiv:1901.03638v1*, Jan. 2019.

[3] M. Burri, J. Nikolic, P. Gohl, T. Schneider, J. Rehder, S. Omari, M. W. Achtelik, and R. Siegwart, "The EuRoC micro aerial vehicle datasets," *Int. J. Robotics Research*, vol. 35, no. 10, pp. 1157–1163, 2016, doi: 10.1177/0278364915620033.

[4] F. Yang, "vins_fusion_ros2," GitHub repository, commit `0cdd0224b210ec40fdd951eca8a1973c18a7dc26`, Mar. 2026. [Online]. Available: https://github.com/yangfuyuan/vins_fusion_ros2

[5] M. Grupp, "evo: Python package for the evaluation of odometry and SLAM," GitHub repository, version `1.38.0`. [Online]. Available: https://github.com/MichaelGrupp/evo

[6] J. Zhang and S. Singh, "LOAM: Lidar odometry and mapping in real-time," in *Proc. Robotics: Science and Systems (RSS)*, 2014.

[7] J. Shi and C. Tomasi, "Good features to track," in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 1994, pp. 593–600.

[8] B. D. Lucas and T. Kanade, "An iterative image registration technique with an application to stereo vision," in *Proc. Int. Joint Conf. Artificial Intelligence (IJCAI)*, 1981, pp. 674–679. `[CHECK: pages 674-679 cited from standard venue metadata; Qin et al. [23] list pp. 24-28]`

[9] B. K. Horn, "Closed-form solution of absolute orientation using unit quaternions," *J. Opt. Soc. Amer. A*, vol. 4, no. 4, pp. 629–642, 1987.

[10] A. Geiger, P. Lenz, and R. Urtasun, "Are we ready for autonomous driving? The KITTI vision benchmark suite," in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 2012, pp. 3354–3361.

---

## Appendix A: Handheld Camera Experiment (Part 5)

*Placeholder — Part 5 has not been completed yet. Preparation checklists and scripts (`calibrate_camera.py`, `check_imu_csv.py`, `video_to_ros2bag.py`, `run_own.sh`, `end_point_error.py`, `docs/part5_howto.md`) exist in the repository and have been tested on synthetic data only; no real phone recording, calibration YAML, or closed-loop trajectory exists yet.*
