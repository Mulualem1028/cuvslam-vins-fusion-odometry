#!/usr/bin/env python3
"""Convert an official EuRoC MAV ASL-format ZIP (e.g. MH_01_easy.zip) directly
into a ROS 2 Humble sqlite3 rosbag2 directory using rosbags.

Topics written (matching the official EuRoC ROS 1 bag & VINS-Fusion configs):
  /cam0/image_raw  (sensor_msgs/msg/Image, encoding=mono8, frame_id=cam0)
  /cam1/image_raw  (sensor_msgs/msg/Image, encoding=mono8, frame_id=cam1)
  /imu0            (sensor_msgs/msg/Imu, frame_id=imu4)
  /leica/position  (geometry_msgs/msg/PointStamped, frame_id=leica)  [if present]
"""
import argparse
import csv
import io
import os
import shutil
import time
import zipfile

import numpy as np
from PIL import Image as PILImage
from rosbags.rosbag2 import StoragePlugin, Writer
from rosbags.typesys import Stores, get_typestore


def read_csv_rows(zf, member):
    with zf.open(member) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8")
        reader = csv.reader(text)
        rows = []
        for row in reader:
            if not row or row[0].strip().startswith("#"):
                continue
            rows.append([c.strip() for c in row])
        return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="Path to EuRoC ASL zip (e.g. MH_01_easy.zip)")
    ap.add_argument("--dst", required=True, help="Output ROS 2 bag directory")
    ap.add_argument("--overwrite", action="store_true", help="Remove destination dir if it exists")
    args = ap.parse_args()

    if os.path.exists(args.dst):
        if args.overwrite:
            shutil.rmtree(args.dst)
        else:
            raise FileExistsError(f"Destination already exists: {args.dst} (use --overwrite)")

    ts = get_typestore(Stores.ROS2_HUMBLE)
    Time = ts.types["builtin_interfaces/msg/Time"]
    Header = ts.types["std_msgs/msg/Header"]
    ImageMsg = ts.types["sensor_msgs/msg/Image"]
    ImuMsg = ts.types["sensor_msgs/msg/Imu"]
    Vector3 = ts.types["geometry_msgs/msg/Vector3"]
    Quaternion = ts.types["geometry_msgs/msg/Quaternion"]
    Point = ts.types["geometry_msgs/msg/Point"]
    PointStamped = ts.types["geometry_msgs/msg/PointStamped"]

    def make_header(t_ns, frame_id):
        sec, nsec = divmod(t_ns, 1_000_000_000)
        return Header(stamp=Time(sec=sec, nanosec=nsec), frame_id=frame_id)

    zero_cov = np.zeros(9, dtype=np.float64)
    neg_cov = np.array([-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
    id_quat = Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)

    t0 = time.time()
    print(f"Reading index from {args.src}...", flush=True)
    events = []  # (timestamp_ns, kind, payload)

    with zipfile.ZipFile(args.src, "r") as zf:
        names = set(zf.namelist())
        for cam in ("cam0", "cam1"):
            csv_path = f"mav0/{cam}/data.csv"
            if csv_path in names:
                for row in read_csv_rows(zf, csv_path):
                    t_ns = int(row[0])
                    fname = f"mav0/{cam}/data/{row[1]}"
                    events.append((t_ns, cam, fname))

        imu_csv = "mav0/imu0/data.csv"
        if imu_csv in names:
            for row in read_csv_rows(zf, imu_csv):
                t_ns = int(row[0])
                wx, wy, wz, ax, ay, az = (float(x) for x in row[1:7])
                events.append((t_ns, "imu0", (wx, wy, wz, ax, ay, az)))

        leica_csv = "mav0/leica0/data.csv"
        if leica_csv in names:
            for row in read_csv_rows(zf, leica_csv):
                t_ns = int(row[0])
                px, py, pz = (float(x) for x in row[1:4])
                events.append((t_ns, "leica", (px, py, pz)))

        events.sort(key=lambda e: e[0])
        print(f"Total messages to write: {len(events)}", flush=True)

        counts = {"cam0": 0, "cam1": 0, "imu0": 0, "leica": 0}
        with Writer(args.dst, version=8, storage_plugin=StoragePlugin.SQLITE3) as writer:
            conns = {
                "cam0": writer.add_connection("/cam0/image_raw", "sensor_msgs/msg/Image", typestore=ts),
                "cam1": writer.add_connection("/cam1/image_raw", "sensor_msgs/msg/Image", typestore=ts),
                "imu0": writer.add_connection("/imu0", "sensor_msgs/msg/Imu", typestore=ts),
            }
            if leica_csv in names:
                conns["leica"] = writer.add_connection(
                    "/leica/position", "geometry_msgs/msg/PointStamped", typestore=ts
                )

            for i, (t_ns, kind, payload) in enumerate(events, 1):
                if kind in ("cam0", "cam1"):
                    with zf.open(payload) as imgf:
                        arr = np.asarray(PILImage.open(imgf), dtype=np.uint8)
                    if arr.ndim != 2:
                        arr = arr[:, :, 0]
                    h, w = arr.shape
                    msg = ImageMsg(
                        header=make_header(t_ns, kind),
                        height=h,
                        width=w,
                        encoding="mono8",
                        is_bigendian=0,
                        step=w,
                        data=arr.reshape(-1),
                    )
                    raw = ts.serialize_cdr(msg, "sensor_msgs/msg/Image")
                    writer.write(conns[kind], t_ns, raw)
                elif kind == "imu0":
                    wx, wy, wz, ax, ay, az = payload
                    msg = ImuMsg(
                        header=make_header(t_ns, "imu4"),
                        orientation=id_quat,
                        orientation_covariance=neg_cov,
                        angular_velocity=Vector3(x=wx, y=wy, z=wz),
                        angular_velocity_covariance=zero_cov,
                        linear_acceleration=Vector3(x=ax, y=ay, z=az),
                        linear_acceleration_covariance=zero_cov,
                    )
                    raw = ts.serialize_cdr(msg, "sensor_msgs/msg/Imu")
                    writer.write(conns[kind], t_ns, raw)
                elif kind == "leica":
                    px, py, pz = payload
                    msg = PointStamped(
                        header=make_header(t_ns, "leica"),
                        point=Point(x=px, y=py, z=pz),
                    )
                    raw = ts.serialize_cdr(msg, "geometry_msgs/msg/PointStamped")
                    writer.write(conns[kind], t_ns, raw)
                counts[kind] += 1
                if i % 10000 == 0 or i == len(events):
                    print(f"  wrote {i}/{len(events)} messages ({time.time() - t0:.1f}s) {counts}", flush=True)

    print(f"Done in {time.time() - t0:.1f}s. Output: {args.dst}", flush=True)
    print(f"Counts: {counts}", flush=True)


if __name__ == "__main__":
    main()
