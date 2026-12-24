#!/usr/bin/env python3
"""Convert a phone or webcam video file into a ROS 2 Humble sqlite3 bag with
/cam0/image_raw (sensor_msgs/msg/Image, encoding=mono8, timestamps from FPS).
Optionally accept an IMU CSV (timestamp, gx, gy, gz, ax, ay, az) and write /imu0.

Timestamp alignment (e.g., sharp tap on the phone at recording start):
  1. Find the tap time in the video (first blurred/bump frame): t_tap_video (s)
  2. Find the matching spike in the IMU gyro CSV:                 t_tap_imu   (s)
  3. Compute offset = t_tap_video - t_tap_imu and pass:
       --imu-offset <offset>
     which sets: t_imu_aligned = t_imu + imu_offset.
  Alternatively, pass --start-time <seconds> to shift video frame 0 instead.
  (VINS-Fusion also refines small residual offsets online when estimate_td: 1.)
"""
import argparse
import csv
import os
import shutil
import sys
import time

import cv2
import numpy as np
from rosbags.rosbag2 import StoragePlugin, Writer
from rosbags.typesys import Stores, get_typestore


def to_ns(value_str, unit):
    v = float(value_str)
    if unit == "ns":
        return int(round(v))
    if unit == "us":
        return int(round(v * 1e3))
    if unit == "ms":
        return int(round(v * 1e6))
    if unit == "s":
        return int(round(v * 1e9))
    # auto-detect by magnitude
    av = abs(v)
    if av >= 1e17:
        return int(round(v))
    if av >= 1e14:
        return int(round(v * 1e3))
    if av >= 1e11:
        return int(round(v * 1e6))
    return int(round(v * 1e9))


def load_imu_csv(csv_path, time_unit, imu_offset_ns=0):
    rows = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row:
                continue
            first = row[0].strip()
            if not first or first.startswith("#"):
                continue
            # Skip non-numeric header row if present
            try:
                t_ns = to_ns(first, time_unit) + imu_offset_ns
                vals = [float(x.strip()) for x in row[1:7]]
            except ValueError:
                continue
            if len(vals) != 6:
                raise ValueError(f"Expected 7 columns (timestamp, gx, gy, gz, ax, ay, az), got: {row}")
            rows.append((t_ns, tuple(vals)))
    rows.sort(key=lambda e: e[0])
    return rows


def main():
    ap = argparse.ArgumentParser(
        description="Convert a video file (and optional IMU CSV) to a ROS 2 Humble sqlite3 bag."
    )
    ap.add_argument("--video", required=True, help="Input video file (e.g. .mp4, .mov, .avi)")
    ap.add_argument("--dst", required=True, help="Output ROS 2 bag directory")
    ap.add_argument(
        "--imu-csv",
        default=None,
        help="Optional IMU CSV: timestamp,gx,gy,gz,ax,ay,az (rad/s, m/s^2)",
    )
    ap.add_argument(
        "--imu-time-unit",
        choices=("auto", "s", "ms", "us", "ns"),
        default="auto",
        help="Timestamp unit in IMU CSV (default: auto)",
    )
    ap.add_argument(
        "--imu-offset",
        type=float,
        default=0.0,
        help="Seconds added to every IMU timestamp for alignment: t_imu_aligned = t_imu + imu_offset (e.g. t_tap_video - t_tap_imu)",
    )
    ap.add_argument("--fps", type=float, default=None, help="Override video FPS metadata")
    ap.add_argument(
        "--start-time",
        type=float,
        default=0.0,
        help="Timestamp in seconds assigned to video frame 0 (default: 0.0)",
    )
    ap.add_argument("--frame-id", default="cam0", help="Header frame_id for /cam0/image_raw (default: cam0)")
    ap.add_argument("--imu-frame-id", default="imu0", help="Header frame_id for /imu0 (default: imu0)")
    ap.add_argument(
        "--max-width",
        type=int,
        default=None,
        help="Optional max image width (downscales preserving aspect ratio)",
    )
    ap.add_argument("--overwrite", action="store_true", help="Remove destination dir if it exists")
    args = ap.parse_args()

    if not os.path.isfile(args.video):
        raise FileNotFoundError(f"Video file not found: {args.video}")
    if args.imu_csv and not os.path.isfile(args.imu_csv):
        raise FileNotFoundError(f"IMU CSV file not found: {args.imu_csv}")
    if os.path.exists(args.dst):
        if args.overwrite:
            shutil.rmtree(args.dst)
        else:
            raise FileExistsError(f"Destination already exists: {args.dst} (use --overwrite)")

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {args.video}")

    fps = float(args.fps) if args.fps is not None else float(cap.get(cv2.CAP_PROP_FPS))
    if not np.isfinite(fps) or fps <= 0.0:
        cap.release()
        raise ValueError(f"Invalid video FPS ({fps}). Pass --fps explicitly.")

    start_ns = int(round(args.start_time * 1e9))
    imu_offset_ns = int(round(args.imu_offset * 1e9))
    imu_rows = []
    if args.imu_csv:
        imu_rows = load_imu_csv(args.imu_csv, args.imu_time_unit, imu_offset_ns=imu_offset_ns)
        if not imu_rows:
            print("WARNING: --imu-csv contained no valid IMU rows.", file=sys.stderr)
        else:
            if imu_rows[0][0] < 0:
                print(
                    f"WARNING: Negative aligned IMU timestamp ({imu_rows[0][0] / 1e9:.6f}s) detected; "
                    "ROS 2 builtin_interfaces/Time requires non-negative timestamps. Skipping negative rows "
                    "is not automatic — shift --start-time or --imu-offset so both streams are >= 0.",
                    file=sys.stderr,
                )
            elif abs(imu_rows[0][0] - start_ns) > 10_000_000_000:
                print(
                    f"WARNING: Aligned IMU starts at t={imu_rows[0][0] / 1e9:.6f}s while video starts at "
                    f"--start-time={args.start_time:.6f}s (>10s apart). Adjust --imu-offset or --start-time.",
                    file=sys.stderr,
                )

    ts = get_typestore(Stores.ROS2_HUMBLE)
    Time = ts.types["builtin_interfaces/msg/Time"]
    Header = ts.types["std_msgs/msg/Header"]
    ImageMsg = ts.types["sensor_msgs/msg/Image"]
    ImuMsg = ts.types["sensor_msgs/msg/Imu"]
    Vector3 = ts.types["geometry_msgs/msg/Vector3"]
    Quaternion = ts.types["geometry_msgs/msg/Quaternion"]

    zero_cov = np.zeros(9, dtype=np.float64)
    neg_cov = np.array([-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
    id_quat = Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)

    def make_header(t_ns, frame_id):
        sec, nsec = divmod(t_ns, 1_000_000_000)
        return Header(stamp=Time(sec=sec, nanosec=nsec), frame_id=frame_id)

    t0 = time.time()
    cam_count = 0
    imu_count = 0
    imu_idx = 0
    out_size = None
    last_cam_ns = start_ns

    with Writer(args.dst, version=8, storage_plugin=StoragePlugin.SQLITE3) as writer:
        cam_conn = writer.add_connection("/cam0/image_raw", "sensor_msgs/msg/Image", typestore=ts)
        imu_conn = None
        if imu_rows:
            imu_conn = writer.add_connection("/imu0", "sensor_msgs/msg/Imu", typestore=ts)

        def flush_imu_up_to(limit_ns):
            nonlocal imu_idx, imu_count
            while imu_idx < len(imu_rows) and (limit_ns is None or imu_rows[imu_idx][0] <= limit_ns):
                t_imu, (gx, gy, gz, ax, ay, az) = imu_rows[imu_idx]
                msg = ImuMsg(
                    header=make_header(t_imu, args.imu_frame_id),
                    orientation=id_quat,
                    orientation_covariance=neg_cov,
                    angular_velocity=Vector3(x=gx, y=gy, z=gz),
                    angular_velocity_covariance=zero_cov,
                    linear_acceleration=Vector3(x=ax, y=ay, z=az),
                    linear_acceleration_covariance=zero_cov,
                )
                writer.write(imu_conn, t_imu, ts.serialize_cdr(msg, "sensor_msgs/msg/Imu"))
                imu_idx += 1
                imu_count += 1

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t_ns = start_ns + int(round(cam_count * 1_000_000_000.0 / fps))
            last_cam_ns = t_ns
            if imu_conn is not None:
                flush_imu_up_to(t_ns)

            if frame.ndim == 3:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            else:
                gray = frame
            if args.max_width is not None and gray.shape[1] > args.max_width:
                scale = args.max_width / float(gray.shape[1])
                new_h = max(1, int(round(gray.shape[0] * scale)))
                gray = cv2.resize(gray, (args.max_width, new_h), interpolation=cv2.INTER_AREA)

            gray = np.ascontiguousarray(gray, dtype=np.uint8)
            h, w = gray.shape
            out_size = (w, h)
            msg = ImageMsg(
                header=make_header(t_ns, args.frame_id),
                height=h,
                width=w,
                encoding="mono8",
                is_bigendian=0,
                step=w,
                data=gray.reshape(-1),
            )
            writer.write(cam_conn, t_ns, ts.serialize_cdr(msg, "sensor_msgs/msg/Image"))
            cam_count += 1

        if imu_conn is not None:
            flush_imu_up_to(None)

    cap.release()
    if cam_count == 0:
        raise RuntimeError(f"No frames read from video: {args.video}")

    dur_s = (cam_count - 1) / fps if cam_count > 1 else 0.0
    print(f"Done in {time.time() - t0:.2f}s. Output: {args.dst}")
    print(
        f"Video FPS: {fps:.6f}, frames (/cam0/image_raw): {cam_count}, size: {out_size[0]}x{out_size[1]}, "
        f"t=[{start_ns / 1e9:.3f}, {last_cam_ns / 1e9:.3f}]s (span {dur_s:.3f}s)"
    )
    if imu_rows:
        t_i0, t_i1 = imu_rows[0][0] / 1e9, imu_rows[-1][0] / 1e9
        ov0 = max(start_ns / 1e9, t_i0)
        ov1 = min(last_cam_ns / 1e9, t_i1)
        overlap = max(0.0, ov1 - ov0)
        print(
            f"IMU messages (/imu0): {imu_count}, offset={args.imu_offset:+.6f}s, "
            f"t=[{t_i0:.3f}, {t_i1:.3f}]s, video-IMU overlap={overlap:.3f}s"
        )
        if overlap <= 0.0:
            print("WARNING: Video and IMU timestamps do NOT overlap!", file=sys.stderr)


if __name__ == "__main__":
    main()
