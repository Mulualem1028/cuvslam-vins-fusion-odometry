#!/usr/bin/env python3
"""Calibrate a pinhole camera from checkerboard images using OpenCV and write
a camera YAML file in the format expected by vins_fusion_ros2 (PINHOLE model).

Matches ws/src/vins_fusion_ros2/config/euroc/cam0_pinhole.yaml and
vins/src/camera_models/PinholeCamera.cc (reads k1, k2, p1, p2, fx, fy, cx, cy).
"""
import argparse
import os
import sys

import cv2
import numpy as np

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")


def list_images(folder):
    paths = []
    for name in sorted(os.listdir(folder)):
        if name.lower().endswith(IMAGE_EXTS):
            paths.append(os.path.join(folder, name))
    return paths


def write_vins_pinhole_yaml(out_path, camera_name, width, height, K, dist):
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    k1, k2, p1, p2 = (float(dist[0]), float(dist[1]), float(dist[2]), float(dist[3]))
    fx, fy = float(K[0, 0]), float(K[1, 1])
    cx, cy = float(K[0, 2]), float(K[1, 2])
    content = (
        "%YAML:1.0\n"
        "---\n"
        "model_type: PINHOLE\n"
        f"camera_name: {camera_name}\n"
        f"image_width: {int(width)}\n"
        f"image_height: {int(height)}\n"
        "distortion_parameters:\n"
        f"   k1: {k1:.16e}\n"
        f"   k2: {k2:.16e}\n"
        f"   p1: {p1:.16e}\n"
        f"   p2: {p2:.16e}\n"
        "projection_parameters:\n"
        f"   fx: {fx:.16e}\n"
        f"   fy: {fy:.16e}\n"
        f"   cx: {cx:.16e}\n"
        f"   cy: {cy:.16e}\n"
    )
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main():
    ap = argparse.ArgumentParser(
        description="Calibrate a pinhole camera from checkerboard images for vins_fusion_ros2."
    )
    ap.add_argument("--images", required=True, help="Folder containing checkerboard images")
    ap.add_argument("--cols", type=int, required=True, help="Inner corners per checkerboard row")
    ap.add_argument("--rows", type=int, required=True, help="Inner corners per checkerboard column")
    ap.add_argument("--square-size", type=float, required=True, help="Checkerboard square side length (meters)")
    ap.add_argument("--out", required=True, help="Output camera YAML path (e.g. config/own_cam0_pinhole.yaml)")
    ap.add_argument("--camera-name", default="camera", help="camera_name field in output YAML (default: camera)")
    ap.add_argument(
        "--allow-k3",
        action="store_true",
        help="Estimate k3 instead of fixing k3=0 (note: vins_fusion_ros2 PINHOLE reads only k1, k2, p1, p2)",
    )
    ap.add_argument("--max-images", type=int, default=None, help="Optional limit on number of images to inspect")
    args = ap.parse_args()

    if args.cols < 2 or args.rows < 2:
        raise ValueError("--cols and --rows must both be >= 2")
    if args.square_size <= 0.0:
        raise ValueError("--square-size must be > 0")
    if not os.path.isdir(args.images):
        raise FileNotFoundError(f"Image folder not found: {args.images}")

    paths = list_images(args.images)
    if args.max_images is not None:
        paths = paths[: args.max_images]
    if not paths:
        raise FileNotFoundError(f"No images ({', '.join(IMAGE_EXTS)}) found in: {args.images}")

    pattern_size = (args.cols, args.rows)
    objp = np.zeros((args.rows * args.cols, 3), dtype=np.float32)
    objp[:, :2] = np.mgrid[0 : args.cols, 0 : args.rows].T.reshape(-1, 2)
    objp *= float(args.square_size)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    cb_flags = (
        cv2.CALIB_CB_ADAPTIVE_THRESH
        + cv2.CALIB_CB_NORMALIZE_IMAGE
        + cv2.CALIB_CB_FAST_CHECK
    )

    objpoints = []
    imgpoints = []
    img_size = None
    used_files = []

    print(f"Scanning {len(paths)} image(s) for {args.cols}x{args.rows} inner corners...")
    for path in paths:
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            print(f"  [SKIP] unreadable: {os.path.basename(path)}")
            continue
        h, w = img.shape[:2]
        if img_size is None:
            img_size = (w, h)
        elif (w, h) != img_size:
            print(f"  [SKIP] size mismatch ({w}x{h} != {img_size[0]}x{img_size[1]}): {os.path.basename(path)}")
            continue

        found, corners = cv2.findChessboardCorners(img, pattern_size, cb_flags)
        if not found:
            print(f"  [SKIP] corners not found: {os.path.basename(path)}")
            continue

        refined = cv2.cornerSubPix(img, corners, (11, 11), (-1, -1), criteria)
        objpoints.append(objp)
        imgpoints.append(refined)
        used_files.append(path)
        print(f"  [OK]   {os.path.basename(path)}")

    if len(objpoints) < 3:
        raise RuntimeError(
            f"Need at least 3 valid checkerboard images for calibration, found {len(objpoints)}."
        )

    calib_flags = 0 if args.allow_k3 else cv2.CALIB_FIX_K3
    rms, K, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
        objpoints, imgpoints, img_size, None, None, flags=calib_flags
    )

    # Mean L2 reprojection error across all detected corners (pixels)
    dist_flat = dist_coeffs.reshape(-1)
    total_err = 0.0
    total_pts = 0
    for objp_i, imgp_i, rvec, tvec in zip(objpoints, imgpoints, rvecs, tvecs):
        proj, _ = cv2.projectPoints(objp_i, rvec, tvec, K, dist_coeffs)
        err = cv2.norm(imgp_i, proj, cv2.NORM_L2)
        total_err += err * err
        total_pts += len(objp_i)
    rms_check = float(np.sqrt(total_err / total_pts))

    mean_l2 = 0.0
    for objp_i, imgp_i, rvec, tvec in zip(objpoints, imgpoints, rvecs, tvecs):
        proj, _ = cv2.projectPoints(objp_i, rvec, tvec, K, dist_coeffs)
        diffs = imgp_i.reshape(-1, 2) - proj.reshape(-1, 2)
        mean_l2 += float(np.sum(np.linalg.norm(diffs, axis=1)))
    mean_l2 /= total_pts

    write_vins_pinhole_yaml(args.out, args.camera_name, img_size[0], img_size[1], K, dist_flat)

    # Sanity check: verify OpenCV FileStorage reads back the written YAML
    fs = cv2.FileStorage(args.out, cv2.FILE_STORAGE_READ)
    if not fs.isOpened():
        raise RuntimeError(f"Failed to re-open written YAML with cv2.FileStorage: {args.out}")
    fs.release()

    print("\n=== Calibration Results ===")
    print(f"Images used:        {len(used_files)} / {len(paths)}")
    print(f"Image size (WxH):   {img_size[0]} x {img_size[1]}")
    print(f"Pattern (colsxrows): {args.cols} x {args.rows}, square_size={args.square_size} m")
    print(f"CALIB_FIX_K3:       {not args.allow_k3}")
    print("Intrinsic matrix K:")
    print(np.array2string(K, precision=6, suppress_small=False))
    print(f"Distortion coeffs (k1, k2, p1, p2, k3): {np.array2string(dist_flat, precision=8)}")
    if args.allow_k3 and len(dist_flat) >= 5 and abs(dist_flat[4]) > 1e-6:
        print(
            "WARNING: vins_fusion_ros2 PINHOLE model reads only (k1, k2, p1, p2); k3 is omitted from YAML.",
            file=sys.stderr,
        )
    print(f"Reprojection error (RMS, calibrateCamera): {rms:.6f} px")
    print(f"Reprojection error (RMS, check):           {rms_check:.6f} px")
    print(f"Reprojection error (mean L2):              {mean_l2:.6f} px")
    print(f"Saved YAML: {args.out}")


if __name__ == "__main__":
    main()
