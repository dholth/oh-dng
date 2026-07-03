"""
Open a raw (assumed 2x2 Bayer) image, write to 4-up tiled output image.
"""

import io
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import rawpy
import tifffile
from PIL import Image

from .write_dng import write_dng


@contextmanager
def timeit(message: str):
    begin = time.perf_counter_ns()
    yield
    end = time.perf_counter_ns()
    print(f"{message}took {(end - begin) / 1e9:.03f}s")


def repair_bad_pixels(image, coords, window_size=1):
    h, w = image.shape
    interp = {}  # store replacements, then apply after scanning
    for y, x in coords:
        y_min = max(0, y - window_size)
        y_max = min(h, y + window_size + 1)
        x_min = max(0, x - window_size)
        x_max = min(w, x + window_size + 1)

        neighborhood = image[y_min:y_max, x_min:x_max]
        valid = neighborhood[neighborhood != 0]
        if valid.size:
            interp[(y, x)] = np.median(valid)

    for (y, x), median in interp.items():
        image[y, x] = median


def cleanup(rw2):
    """
    Interpolate Panasonic bad pixels marked as zero values in image.
    """
    for block in [rw2.raw_image_visible[y::2, x::2] for x in [0, 1] for y in [0, 1]]:
        badpix = np.argwhere(block == 0)
        repair_bad_pixels(block, badpix)


def toblock(path: Path, output: Path):
    with tifffile.TiffFile(path) as t:
        tifftags = t.pages.first.tags
    with rawpy.imread(str(path)) as rw2:
        with timeit("cleanup "):
            cleanup(rw2)
        with timeit("tiling "):
            tiled_img = np.block(
                [[rw2.raw_image[y::2, x::2] for x in [0, 1]] for y in [0, 1]]
            )

        # Get preview/thumbnail from rawpy
        preview_img = None
        try:
            thumb_obj = rw2.extract_thumb()
            if thumb_obj.format == "JPEG":
                img = Image.open(io.BytesIO(thumb_obj.data))
                preview_img = np.array(img)
            else:
                print("Warning: unrecognized thumb format.")
        except Exception as e:
            print(f"Warning: Could not extract thumb: {e}")
            preview_img = None

        # Get sensor levels for write_dng
        black_level = (
            int(rw2.black_level_per_channel[0])
            if hasattr(rw2, "black_level_per_channel")
            else 0
        )
        white_level = (
            int(rw2.camera_white_level_per_channel[0])
            if hasattr(rw2, "camera_white_level_per_channel")
            and rw2.camera_white_level_per_channel[0] is not None
            else 65535
        )

        with timeit("encode "):
            write_dng(
                output,
                tiled_img,
                preview=preview_img,
                black_level=black_level,
                white_level=white_level,
                row_interleave_factor=2,
                column_interleave_factor=2,
                unique_camera_model=" ".join(
                    (tifftags["Make"].value, tifftags["Model"].value)
                ),
            )

    # Copy metadata from original using exiftool
    print(f"Copying metadata from {path} to {output} using exiftool...")
    subprocess.run(
        ["exiftool", "-tagsfromfile", str(path), str(output), "-overwrite_original"],
        check=True,
    )

    # Set specific tags
    print("Setting Software and UniqueCameraModel tags...")
    subprocess.run(
        [
            "exiftool",
            "-Software=rw2dng.py",
            "-overwrite_original",
            str(output),
        ],
        check=True,
    )


def main(args: list[str]):
    if len(args) < 1:
        print("Usage: rw2dng <input_file> [output_file]")
        sys.exit(1)

    input_file = Path(args[0])
    output_file = Path(args[1]) if len(args) > 1 else input_file.with_suffix(".dng")
    toblock(input_file, output_file)

    dng_validate_path = shutil.which("dng_validate")
    if dng_validate_path:
        print(f"Running dng_validate on {output_file}...")
        result = subprocess.run(
            [dng_validate_path, "-v", str(output_file)], capture_output=True, text=True
        )
        print(result.stdout)
        print(result.stderr)
        if result.returncode == 0:
            print("dng_validate: OK")
        else:
            print("dng_validate failed")
            sys.exit(result.returncode)
    else:
        print("dng_validate not found.")


if __name__ == "__main__":
    main(sys.argv[1:])
