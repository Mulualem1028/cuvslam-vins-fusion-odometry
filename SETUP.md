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
