# Setup Log

Exact environment, versions, and commands recorded during setup.

## Host / OS / Hardware (measured 2026-12-22)

- WSL2 distro used: `Ubuntu-22.04` (note: default WSL distro `* Ubuntu` is Ubuntu 26.04.1 LTS `resolute`; always invoke `Ubuntu-22.04`)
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

| Component | Version / Status |
|---|---|
| `ros-humble-desktop` | `0.10.0-1jammy.20260916.003705` (pre-installed; apt candidate `0.10.0-1jammy.20261123.221435`) |
| `ros-humble-ros2cli` | `0.18.20-1jammy.20260907.215122` |
| `ros-humble-demo-nodes-cpp` | `0.20.10-1jammy.20260907.223640` |
| `ros-humble-rviz2` | `11.2.29-1jammy.20260916.003100` |
| `python3-colcon-common-extensions` | `0.3.0-100` |
| `python3-colcon-core` | `0.21.3+upstream-1` (`colcon_core.__version__ == 0.21.3`) |
| `build-essential` | `12.9ubuntu3` |
| `g++` | `11.4.0` (`g++ (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0`) |
| `cmake` | `3.22.1` |
| `git` | `2.34.1` |
| `python3` | `3.10.12` |
| `python3-argcomplete` | `1.8.1-1.5` |
| `ros-dev-tools` | **NOT INSTALLED** (apt candidate `1.0.3` from `packages.ros.org`; blocked on `sudo` password) |
| `python3-pip` | **NOT INSTALLED** (apt candidate `22.0.2+dfsg-1ubuntu0.7` from `archive.ubuntu.com`; blocked on `sudo` password) |
| `evo` | **NOT INSTALLED** (blocked on `python3-pip`) |

## Shell Configuration Changes

- Appended to `~/.bashrc`:
  ```bash
  # ROS 2 Humble setup
  source /opt/ros/humble/setup.bash
  ```
- Verified in interactive shell (`bash -ic 'echo "ROS_DISTRO=$ROS_DISTRO"'`): `ROS_DISTRO=humble`

## Verification Results (Step 1)

- `echo $ROS_DISTRO`: **PASS** (`humble`; `ROS_VERSION=2`, `ROS_PYTHON_VERSION=3`)
- `ros2 --version`: **FAIL (expected CLI limitation in Humble)** — `ros2: error: unrecognized arguments: --version` (exit code 2); version verified via `dpkg -l ros-humble-ros2cli` (`0.18.20-1jammy.20260907.215122`)
- Demo `talker` and `listener`: **PASS** (`Hello World: 1` through `Hello World: 5` published and received)
- `rviz2` under WSLg: **PARTIAL (headless check PASS; visual window check pending user)** — launched cleanly with `OpenGl version: 4.1 (GLSL 4.1)`, stayed alive until `timeout 8` sent SIGTERM (exit code 124), handled signal cleanly
- `colcon` version: **PASS** (`colcon_core: 0.21.3`)
- `evo` installation & version: **PENDING** (requires `python3-pip`)
- `~/odometry_project` layout & initial git commit: **PASS**

## Git Repositories Used

- None cloned yet (Step 1 only).

## Datasets & Parameter Changes

- None yet (Step 1 only).
