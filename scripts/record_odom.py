#!/usr/bin/env python3
"""Record nav_msgs/msg/Odometry from /odometry to a TUM trajectory file and CSV."""
import argparse
import os
import signal
import sys

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy


class OdomRecorder(Node):
    def __init__(self, topic, tum_path, csv_path):
        super().__init__("odom_recorder")
        os.makedirs(os.path.dirname(tum_path), exist_ok=True)
        self.tum_file = open(tum_path, "w", encoding="utf-8")
        self.tum_file.write("# timestamp tx ty tz qx qy qz qw\n")
        self.csv_file = open(csv_path, "w", encoding="utf-8")
        self.csv_file.write("timestamp_ns,tx,ty,tz,qw,qx,qy,qz,vx,vy,vz\n")
        self.count = 0
        self.first_t = None
        self.last_t = None
        self.prev_t = None
        self.dup_count = 0
        self.max_gap = 0.0

        qos = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=2000,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
        )
        self.sub = self.create_subscription(Odometry, topic, self.cb, qos)
        self.get_logger().info(f"Recording {topic} -> {tum_path} and {csv_path}")

    def cb(self, msg: Odometry):
        sec = msg.header.stamp.sec
        nsec = msg.header.stamp.nanosec
        t_ns = sec * 1_000_000_000 + nsec
        t_s = sec + nsec * 1e-9

        if self.prev_t is not None:
            dt = t_s - self.prev_t
            if dt <= 0.0:
                self.dup_count += 1
            elif dt > self.max_gap:
                self.max_gap = dt
        if self.first_t is None:
            self.first_t = t_s
        self.last_t = t_s
        self.prev_t = t_s

        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        v = msg.twist.twist.linear
        self.tum_file.write(
            f"{t_s:.9f} {p.x:.9f} {p.y:.9f} {p.z:.9f} {q.x:.9f} {q.y:.9f} {q.z:.9f} {q.w:.9f}\n"
        )
        self.tum_file.flush()
        self.csv_file.write(
            f"{t_ns},{p.x:.9f},{p.y:.9f},{p.z:.9f},{q.w:.9f},{q.x:.9f},{q.y:.9f},{q.z:.9f},{v.x:.9f},{v.y:.9f},{v.z:.9f}\n"
        )
        self.csv_file.flush()
        self.count += 1
        if self.count % 200 == 0:
            self.get_logger().info(f"Recorded {self.count} poses (last t={t_s:.3f}, max_gap={self.max_gap:.3f}s)")

    def close(self):
        self.tum_file.close()
        self.csv_file.close()
        span = (self.last_t - self.first_t) if (self.first_t is not None and self.last_t is not None) else 0.0
        print(
            f"RECORDER_SUMMARY count={self.count} first_t={self.first_t} last_t={self.last_t} "
            f"span_s={span:.6f} dup_or_nonmono={self.dup_count} max_gap_s={self.max_gap:.6f}",
            flush=True,
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="/odometry")
    ap.add_argument("--tum", required=True)
    ap.add_argument("--csv", required=True)
    args = ap.parse_args()

    rclpy.init()
    node = OdomRecorder(args.topic, args.tum, args.csv)
    stopping = {"flag": False}

    def handle_sig(signum, frame):
        stopping["flag"] = True

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    try:
        while rclpy.ok() and not stopping["flag"]:
            rclpy.spin_once(node, timeout_sec=0.2)
    finally:
        node.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
