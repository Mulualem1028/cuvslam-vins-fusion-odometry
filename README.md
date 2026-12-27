# Odometry from Papers to Real Data: cuVSLAM and VINS-Fusion

Combination 17 covers two visual odometry papers:

| No. | Method | Paper | In this repository |
|-----|--------|-------|--------------------|
| 7 | cuVSLAM | Korovko et al., arXiv 2025 | Studied from the paper only: it needs an NVIDIA GPU, and this laptop has none |
| 9 | VINS-Fusion | Qin et al., arXiv 2019 | Replicated: stereo + IMU on EuRoC `MH_01_easy`, on a CPU |

The code run here is the ROS 2 port
[yangfuyuan/vins_fusion_ros2](https://github.com/yangfuyuan/vins_fusion_ros2), with no source changes.
Trajectories are evaluated with [evo](https://github.com/MichaelGrupp/evo).

## Results

| Playback rate | Poses recorded | ATE RMSE (m) | RPE translation RMSE (m) | RPE rotation RMSE (deg) |
|---------------|----------------|--------------|--------------------------|-------------------------|
| 0.5 (main run) | 3173 | 0.248 | 0.038 | 1.241 |
| 1.0 | 2095 | 0.228 | 0.037 | 0.817 |

ATE uses SE(3) Umeyama alignment without scale correction. RPE is measured over 1 m of travel.
The ground truth path is 80.6 m long.

At rate 1.0 the laptop skips frames and records fewer poses. Its errors were still slightly lower in
this test. Each rate was run once, so this does not show that the faster rate is more accurate.

![Estimated trajectory and ground truth](results/plots/traj_xy_mh01_rate05_trajectories.png)

*Estimated trajectory (blue) and ground truth (dashed), rate 0.5.*

## Requirements

| Item | Used here |
|------|-----------|
| CPU | Intel Core i5-8365U, 4 cores, 8 threads |
| Memory | 7.7 GB |
| GPU | No NVIDIA GPU |
| System | Ubuntu 22.04.5 in WSL2 on Windows |
| ROS 2 | Humble |
| Disk | About 5 GB free for the dataset and the ROS 2 bag |

Exact package versions are in [SETUP.md](SETUP.md).

## Installation

Set up the ROS 2 apt repository first, following the
[Humble installation guide](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html).

### 1. Install the packages

```bash
sudo apt update
sudo apt install -y ros-humble-desktop ros-dev-tools python3-pip libgoogle-glog-dev libceres-dev \
  ros-humble-cv-bridge ros-humble-image-transport ros-humble-message-filters
pip install evo==1.38.0
pip install "numpy>=1.23,<1.25"
```

The second `pip` line is needed: a newer NumPy does not work with the system SciPy.

### 2. Get the code

The scripts expect this repository at `~/odometry_project`.

```bash
git clone https://github.com/Mulualem1028/cuvslam-vins-fusion-odometry.git ~/odometry_project
mkdir -p ~/odometry_project/ws/src && cd ~/odometry_project/ws/src
git clone https://github.com/yangfuyuan/vins_fusion_ros2.git
cd vins_fusion_ros2
git checkout 0cdd0224b210ec40fdd951eca8a1973c18a7dc26
```

### 3. Build

```bash
source /opt/ros/humble/setup.bash
cd ~/odometry_project/ws
colcon build --symlink-install --parallel-workers 2 --cmake-args -DCMAKE_BUILD_TYPE=Release
```

Two parallel workers keep the build within memory. It takes about 8 minutes on this laptop.

### 4. Get the dataset

```bash
python3 ~/odometry_project/scripts/download_euroc_mh01.py
python3 ~/odometry_project/scripts/euroc_zip_to_ros2bag.py \
  --src ~/odometry_project/data/euroc_mh01/MH_01_easy.zip \
  --dst ~/odometry_project/data/euroc_mh01/MH_01_easy_ros2
```

The first script downloads only `MH_01_easy` from the ETH Zurich Research Collection
([DOI 10.3929/ethz-b-000690084](https://doi.org/10.3929/ethz-b-000690084)). The second converts it
to a ROS 2 bag.

### 5. Set your home folder in the config

```bash
sed -i "s|/home/zbook|$HOME|g" ~/odometry_project/config/euroc_stereo_imu_config_mh01.yaml
```

## Usage

| Task | Command | Output |
|------|---------|--------|
| Run at half speed | `scripts/run_mh01.sh 0.5 ~/odometry_project/results/mh01_stereo_imu_rate05` | Trajectory and logs |
| Run at full speed | `scripts/run_mh01.sh 1.0 ~/odometry_project/results/mh01_stereo_imu` | Trajectory and logs |
| Evaluate both runs | `scripts/eval_mh01.sh` | ATE, RPE and plots in `results/` |
| Make report Figures 3 and 4 | `python3 scripts/make_report_figures.py` | Trajectory/error and ATE-over-time plots in `results/plots/` |
| Show in RViz | `scripts/run_mh01_rviz.sh` | RViz with the path, point clouds and tracked features |

Run the commands from `~/odometry_project`. The run scripts source ROS 2 themselves and replace the
earlier files in the output folder.

## Parameters changed

| Setting | Default | Used here | Why |
|---------|---------|-----------|-----|
| `output_path` (config) | `~/output/` | `results/mh01_stereo_imu` | Keep output in the project |
| `use_sim_time` (node) | `false` | `true` | Use the time of the bag |
| Bag playback rate | `1.0` | `0.5` (main run) | The CPU cannot process every frame at full speed |
| Build workers | CPU count | `2` | Limited memory |

All other estimator parameters are the upstream EuRoC stereo + IMU values.

## Topics

| Topic | Type | Direction |
|-------|------|-----------|
| `/cam0/image_raw`, `/cam1/image_raw` | `sensor_msgs/msg/Image` | bag to the estimator |
| `/imu0` | `sensor_msgs/msg/Imu` | bag to the estimator |
| `/odometry` | `nav_msgs/msg/Odometry` | estimator to the recorder and RViz |
| `/path` | `nav_msgs/msg/Path` | estimator to RViz |
| `/image_track` | `sensor_msgs/msg/Image` | estimator to RViz: tracked features |

## Repository layout

| Path | Contents |
|------|----------|
| `config/` | Estimator, camera and RViz configuration files |
| `scripts/` | Download, conversion, run, recording and evaluation scripts |
| `results/` | Trajectories, logs, error values and plots |
| `docs/` | Notes for the report and for the handheld camera experiment |
| `SETUP.md` | Versions, sources and commands |
| `LOG.md` | Problems met, their causes and fixes |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `results/.../vio.csv` is empty | Expected: the port never writes it. Use `vio_tum.txt`, recorded from `/odometry`. |
| `ValueError: numpy.dtype size changed` from `evo` | `pip install "numpy>=1.23,<1.25"` |
| `ImportError: cannot import name 'docstring' from 'matplotlib'` | Evaluate with `scripts/eval_mh01.sh`, which works around the two Matplotlib versions. |
| Fewer poses and gaps at rate 1.0 | Play the bag at rate 0.5. |

More problems and their diagnoses are in [LOG.md](LOG.md).

## Handheld camera experiment

Scripts for a phone camera and IMU are included (see [docs/part5_howto.md](docs/part5_howto.md)).
They have been tried on synthetic data only, which produced no poses. No real recording has been
evaluated.

## References

1. A. Korovko et al., "cuVSLAM: CUDA accelerated visual odometry and mapping," arXiv:2506.04359, 2025.
2. T. Qin, J. Pan, S. Cao and S. Shen, "A general optimization-based framework for local odometry
   estimation with multiple sensors," arXiv:1901.03638, 2019.
3. M. Burri et al., "The EuRoC micro aerial vehicle datasets," *Int. J. Robotics Research*, 2016.
