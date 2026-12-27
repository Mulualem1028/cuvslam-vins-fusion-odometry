#!/usr/bin/env python3
"""Export /cam0/image_raw from a ROS 2 bag to an MP4 video with OpenCV."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BAG = REPO_ROOT / "data" / "euroc_mh01" / "MH_01_easy_ros2"
DEFAULT_TOPIC = "/cam0/image_raw"
DEFAULT_OUTPUT = REPO_ROOT / "results" / "mh01_cam0.mp4"
DEFAULT_FPS = 20.0


def decode_image(msg) -> np.ndarray:
    """Convert a sensor_msgs/msg/Image message to a 3-channel BGR uint8 array."""
    height = int(msg.height)
    width = int(msg.width)
    step = int(msg.step)
    enc = msg.encoding.lower()

    raw = np.frombuffer(msg.data, dtype=np.uint8)
    if enc in ("mono8", "8uc1"):
        img = raw.reshape((height, step))[:, :width]
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if enc == "bgr8":
        return raw.reshape((height, step))[:, : width * 3].reshape((height, width, 3)).copy()
    if enc == "rgb8":
        rgb = raw.reshape((height, step))[:, : width * 3].reshape((height, width, 3))
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if enc == "bgra8":
        bgra = raw.reshape((height, step))[:, : width * 4].reshape((height, width, 4))
        return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
    if enc == "rgba8":
        rgba = raw.reshape((height, step))[:, : width * 4].reshape((height, width, 4))
        return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)
    raise ValueError(f"Unsupported image encoding: {msg.encoding}")


def open_writer(output_path: Path, fps: float, size: tuple[int, int]):
    """Open an OpenCV VideoWriter, trying MP4 codecs first and falling back to AVI."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() == ".mp4":
        candidates = [
            (output_path, "avc1"),
            (output_path, "mp4v"),
        ]
    else:
        candidates = [
            (output_path, "MJPG"),
            (output_path, "XVID"),
        ]

    for path, fourcc_str in candidates:
        writer = cv2.VideoWriter(
            str(path), cv2.VideoWriter_fourcc(*fourcc_str), fps, size
        )
        if writer.isOpened():
            return writer, path, fourcc_str
        writer.release()

    # MP4 failed; fall back to AVI
    if output_path.suffix.lower() == ".mp4":
        avi_path = output_path.with_suffix(".avi")
        for fourcc_str in ("MJPG", "XVID"):
            writer = cv2.VideoWriter(
                str(avi_path), cv2.VideoWriter_fourcc(*fourcc_str), fps, size
            )
            if writer.isOpened():
                print(
                    f"WARNING: MP4 encoding failed with OpenCV; falling back to {avi_path} ({fourcc_str}).",
                    file=sys.stderr,
                )
                return writer, avi_path, fourcc_str
            writer.release()

    raise RuntimeError(f"Failed to open OpenCV VideoWriter for {output_path}")


def draw_overlay(frame: np.ndarray, frame_idx: int, elapsed_s: float) -> None:
    """Draw frame index and elapsed time (seconds) in the top-left corner."""
    label = f"Frame {frame_idx:04d} | {elapsed_s:6.2f} s"
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.65
    thickness = 2
    org = (12, 30)

    (tw, th), baseline = cv2.getTextSize(label, font, scale, thickness)
    cv2.rectangle(
        frame,
        (org[0] - 6, org[1] - th - 6),
        (org[0] + tw + 6, org[1] + baseline + 6),
        (0, 0, 0),
        cv2.FILLED,
    )
    cv2.putText(
        frame,
        label,
        org,
        font,
        scale,
        (255, 255, 255),
        thickness,
        cv2.LINE_AA,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a video from an image topic in a ROS 2 bag using OpenCV."
    )
    parser.add_argument("--bag", type=Path, default=DEFAULT_BAG, help="Path to ROS 2 bag directory")
    parser.add_argument("--topic", default=DEFAULT_TOPIC, help="Image topic name")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output video path")
    parser.add_argument("--fps", type=float, default=DEFAULT_FPS, help="Output frame rate")
    args = parser.parse_args()

    if not args.bag.exists():
        print(f"ERROR: Bag directory not found: {args.bag}", file=sys.stderr)
        return 1

    storage_id = "mcap" if any(args.bag.glob("*.mcap")) else "sqlite3"
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=str(args.bag), storage_id=storage_id),
        rosbag2_py.ConverterOptions(
            input_serialization_format="cdr",
            output_serialization_format="cdr",
        ),
    )

    topic_types = {t.name: t.type for t in reader.get_all_topics_and_types()}
    if args.topic not in topic_types:
        print(
            f"ERROR: Topic {args.topic} not found in bag. Available: {sorted(topic_types)}",
            file=sys.stderr,
        )
        return 1

    msg_type = get_message(topic_types[args.topic])
    reader.set_filter(rosbag2_py.StorageFilter(topics=[args.topic]))

    writer = None
    actual_path = args.output
    used_codec = None
    first_stamp_ns = None
    last_stamp_ns = None
    frame_idx = 0

    try:
        while reader.has_next():
            _topic, data, bag_t_ns = reader.read_next()
            msg = deserialize_message(data, msg_type)

            stamp_ns = int(msg.header.stamp.sec) * 1_000_000_000 + int(msg.header.stamp.nanosec)
            if stamp_ns == 0:
                stamp_ns = int(bag_t_ns)

            if first_stamp_ns is None:
                first_stamp_ns = stamp_ns
            last_stamp_ns = stamp_ns

            elapsed_s = (stamp_ns - first_stamp_ns) * 1e-9
            frame = decode_image(msg)

            if writer is None:
                h, w = frame.shape[:2]
                writer, actual_path, used_codec = open_writer(args.output, args.fps, (w, h))
                print(f"Writing {actual_path} ({w}x{h} @ {args.fps:.2f} FPS, codec={used_codec})")

            draw_overlay(frame, frame_idx, elapsed_s)
            writer.write(frame)
            frame_idx += 1

            if frame_idx % 500 == 0:
                print(f"  processed {frame_idx} frames ({elapsed_s:.2f} s)...")
    finally:
        if writer is not None:
            writer.release()

    if frame_idx == 0:
        print(f"ERROR: No messages read from topic {args.topic}", file=sys.stderr)
        return 1

    size_bytes = os.path.getsize(actual_path)
    video_duration_s = frame_idx / args.fps
    data_span_s = (last_stamp_ns - first_stamp_ns) * 1e-9 if first_stamp_ns is not None and last_stamp_ns is not None else 0.0

    print(f"Done: {actual_path}")
    print(f"  Codec:          {used_codec}")
    print(f"  Frames:         {frame_idx}")
    print(f"  Video duration: {video_duration_s:.2f} s ({args.fps:.2f} FPS)")
    print(f"  Stamp span:     {data_span_s:.2f} s")
    print(f"  File size:      {size_bytes} bytes ({size_bytes / (1024 * 1024):.2f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
