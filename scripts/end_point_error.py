#!/usr/bin/env python3
"""Compute closed-loop end-point error and total path length from a TUM trajectory.

TUM format: timestamp tx ty tz qx qy qz qw (lines starting with '#' and blanks ignored).
"""
import argparse
import json
import sys

import numpy as np


def load_tum_positions(path):
    stamps = []
    positions = []
    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split()
            if len(parts) < 4:
                raise ValueError(f"{path}:{lineno}: expected at least 4 columns (t x y z), got {len(parts)}")
            stamps.append(float(parts[0]))
            positions.append([float(parts[1]), float(parts[2]), float(parts[3])])
    if len(positions) < 2:
        raise ValueError(f"{path}: need at least 2 poses, found {len(positions)}")
    return np.asarray(stamps, dtype=np.float64), np.asarray(positions, dtype=np.float64)


def main():
    ap = argparse.ArgumentParser(
        description="Compute closed-loop end-point error, total path length, and percent drift from a TUM trajectory."
    )
    ap.add_argument("trajectory", help="Path to TUM format trajectory file")
    ap.add_argument("--json", action="store_true", help="Print results as JSON")
    args = ap.parse_args()

    stamps, pos = load_tum_positions(args.trajectory)
    p_start = pos[0]
    p_end = pos[-1]
    delta = p_end - p_start
    end_point_error = float(np.linalg.norm(delta))
    path_length = float(np.sum(np.linalg.norm(np.diff(pos, axis=0), axis=1)))
    duration = float(stamps[-1] - stamps[0])
    pct = (100.0 * end_point_error / path_length) if path_length > 0.0 else None

    if args.json:
        print(
            json.dumps(
                {
                    "trajectory": args.trajectory,
                    "poses": int(len(pos)),
                    "duration_s": duration,
                    "p_start": p_start.tolist(),
                    "p_end": p_end.tolist(),
                    "delta_xyz_m": delta.tolist(),
                    "end_point_error_m": end_point_error,
                    "path_length_m": path_length,
                    "error_pct_of_path": pct,
                },
                indent=2,
            )
        )
        return

    print(f"Trajectory:          {args.trajectory}")
    print(f"Poses:               {len(pos)}")
    print(f"Duration:            {duration:.6f} s")
    print(f"Start position (m):  [{p_start[0]:.6f}, {p_start[1]:.6f}, {p_start[2]:.6f}]")
    print(f"End position (m):    [{p_end[0]:.6f}, {p_end[1]:.6f}, {p_end[2]:.6f}]")
    print(f"Delta xyz (m):       [{delta[0]:.6f}, {delta[1]:.6f}, {delta[2]:.6f}]")
    print(f"End-point error (m): {end_point_error:.6f}")
    print(f"Path length (m):     {path_length:.6f}")
    if pct is not None:
        print(f"Error (% of path):   {pct:.4f}%")
    else:
        print("Error (% of path):   N/A (zero path length)")


if __name__ == "__main__":
    main()
