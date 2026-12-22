#!/usr/bin/env python3
"""Download only MH_01_easy.zip from the official ETH Zurich Research Collection
machine_hall.zip archive (DOI: 10.3929/ethz-b-000690084) using HTTP Range requests,
inflate it, verify CRC32, and copy ground-truth CSV files to the output directory.
Supports resume via a raw compressed .deflate.part file.
"""
import io
import os
import struct
import sys
import time
import urllib.error
import urllib.request
import zipfile
import zlib

URL = "https://www.research-collection.ethz.ch/server/api/core/bitstreams/7b2419c1-62b5-4714-b7f8-485e5fe3e5fe/content"
ARCHIVE_SIZE = 12683729426
TARGET_MEMBER = "machine_hall/MH_01_easy/MH_01_easy.zip"
OUT_DIR = os.path.expanduser("~/odometry_project/data/euroc_mh01")
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB per HTTP range request


class HttpRangeFile(io.RawIOBase):
    def __init__(self, url, size):
        self.url = url
        self.size = size
        self.pos = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        return self.pos

    def read(self, n=-1):
        if n == 0 or self.pos >= self.size:
            return b""
        end = self.size - 1 if n < 0 else min(self.pos + n - 1, self.size - 1)
        req = urllib.request.Request(
            self.url,
            headers={"Range": f"bytes={self.pos}-{end}", "User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        self.pos += len(data)
        return data


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    out_zip = os.path.join(OUT_DIR, "MH_01_easy.zip")
    part_file = os.path.join(OUT_DIR, "MH_01_easy.zip.deflate.part")

    print(f"Reading central directory of official machine_hall.zip ({ARCHIVE_SIZE} bytes)...", flush=True)
    rf = HttpRangeFile(URL, ARCHIVE_SIZE)
    with zipfile.ZipFile(rf, "r") as zf:
        info = zf.getinfo(TARGET_MEMBER)
        data_offset_hdr = info.header_offset
        comp_size = info.compress_size
        uncomp_size = info.file_size
        expected_crc = info.CRC
        comp_type = info.compress_type

    print(f"Target: {TARGET_MEMBER}", flush=True)
    print(f"  compress_type={comp_type} compress_size={comp_size} file_size={uncomp_size} CRC={expected_crc:#010x}", flush=True)

    # Read local file header to find exact start of compressed payload
    rf.seek(data_offset_hdr)
    lfh = rf.read(30)
    sig, _, _, _, _, _, _, _, _, fname_len, extra_len = struct.unpack("<4sHHHHHIIIHH", lfh)
    if sig != b"PK\x03\x04":
        raise RuntimeError(f"Bad local file header signature: {sig!r}")
    data_start = data_offset_hdr + 30 + fname_len + extra_len
    data_end = data_start + comp_size - 1
    print(f"  payload byte range: {data_start}-{data_end}", flush=True)

    if os.path.exists(out_zip) and os.path.getsize(out_zip) == uncomp_size:
        print(f"{out_zip} already exists with expected size ({uncomp_size} bytes). Skipping download.", flush=True)
    else:
        have = os.path.getsize(part_file) if os.path.exists(part_file) else 0
        if have > comp_size:
            have = 0
            os.remove(part_file)
        print(f"Downloading compressed stream: starting at {have}/{comp_size} bytes ({100*have/comp_size:.1f}%)", flush=True)
        t0 = time.time()
        start_bytes = have
        retries = 0
        with open(part_file, "ab" if have > 0 else "wb") as out:
            while have < comp_size:
                req_start = data_start + have
                req_end = min(req_start + CHUNK_SIZE - 1, data_end)
                try:
                    req = urllib.request.Request(
                        URL,
                        headers={"Range": f"bytes={req_start}-{req_end}", "User-Agent": "Mozilla/5.0"},
                    )
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        if resp.status not in (200, 206):
                            raise RuntimeError(f"Unexpected HTTP status {resp.status}")
                        while True:
                            buf = resp.read(262144)
                            if not buf:
                                break
                            # Trim if server returned more than requested
                            rem = comp_size - have
                            if len(buf) > rem:
                                buf = buf[:rem]
                            out.write(buf)
                            have += len(buf)
                            if have >= comp_size:
                                break
                    out.flush()
                    retries = 0
                    elapsed = max(time.time() - t0, 1e-3)
                    rate = (have - start_bytes) / elapsed
                    eta = (comp_size - have) / max(rate, 1.0)
                    if (have // (16 * 1024 * 1024)) != ((have - CHUNK_SIZE) // (16 * 1024 * 1024)) or have >= comp_size:
                        print(
                            f"  {have / (1024**2):7.1f} / {comp_size / (1024**2):.1f} MiB "
                            f"({100*have/comp_size:5.1f}%) | {rate/(1024**2):.2f} MiB/s | ETA {eta/60:.1f} min",
                            flush=True,
                        )
                except Exception as e:
                    retries += 1
                    print(f"  WARN chunk {req_start}-{req_end} failed (retry {retries}/20): {e}", flush=True)
                    if retries >= 20:
                        raise
                    time.sleep(min(5 * retries, 30))

        print("Inflating compressed stream and verifying CRC32...", flush=True)
        crc = 0
        written = 0
        if comp_type == 0:
            with open(part_file, "rb") as src, open(out_zip, "wb") as dst:
                while True:
                    buf = src.read(1024 * 1024)
                    if not buf:
                        break
                    crc = zlib.crc32(buf, crc)
                    dst.write(buf)
                    written += len(buf)
        elif comp_type == 8:
            decomp = zlib.decompressobj(-zlib.MAX_WBITS)
            with open(part_file, "rb") as src, open(out_zip, "wb") as dst:
                while True:
                    buf = src.read(1024 * 1024)
                    if not buf:
                        break
                    chunk = decomp.decompress(buf)
                    crc = zlib.crc32(chunk, crc)
                    dst.write(chunk)
                    written += len(chunk)
                tail = decomp.flush()
                if tail:
                    crc = zlib.crc32(tail, crc)
                    dst.write(tail)
                    written += len(tail)
        else:
            raise RuntimeError(f"Unsupported compression type: {comp_type}")

        crc &= 0xFFFFFFFF
        if written != uncomp_size:
            raise RuntimeError(f"Size mismatch: got {written}, expected {uncomp_size}")
        if crc != expected_crc:
            raise RuntimeError(f"CRC mismatch: got {crc:#010x}, expected {expected_crc:#010x}")
        print(f"CRC32 OK ({crc:#010x}), size OK ({written} bytes). Removing temp part file.", flush=True)
        os.remove(part_file)

    # Extract ground-truth CSV files directly
    print("Extracting ground-truth CSV files from MH_01_easy.zip...", flush=True)
    with zipfile.ZipFile(out_zip, "r") as zf:
        for member in [
            "mav0/state_groundtruth_estimate0/data.csv",
            "mav0/state_groundtruth_estimate0/sensor.yaml",
            "mav0/leica0/data.csv",
            "mav0/leica0/sensor.yaml",
        ]:
            if member in zf.namelist():
                dest = os.path.join(OUT_DIR, member)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with zf.open(member) as s, open(dest, "wb") as d:
                    d.write(s.read())
                print(f"  Extracted {dest} ({os.path.getsize(dest)} bytes)", flush=True)
    print("DONE.", flush=True)


if __name__ == "__main__":
    main()
