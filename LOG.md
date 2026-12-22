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
