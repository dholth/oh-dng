"""
Open a raw (assumed 2x2 Bayer) image, write to 4-layered jxl
"""

import sys
import time
from contextlib import contextmanager
from pathlib import Path

import imagecodecs
import numpy as np
import rawpy
from imagecodecs import JPEGXL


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


def fourstack(path: Path, output: Path):
    with rawpy.imread(str(path)) as r:
        with timeit("cleanup "):
            cleanup(r)

        with timeit("stacking "):
            stacked_img = np.stack(
                [r.raw_image_visible[y::2, x::2] for x in [0, 1] for y in [0, 1]]
            )

        print("Shape", stacked_img.shape)

        imagecodecs.imwrite(
            output,
            stacked_img,
            bitspersample=12,
            numthreads=12,
            photometric=JPEGXL.COLOR_SPACE.RGB,
            planar=True,
            transfer=JPEGXL.TRANSFER_FUNCTION.LINEAR,
            effort=9,
        )


def main(args: list[str]):
    if len(args) < 1:
        print("Usage: rw2dng <input_file> [output_file]")
        sys.exit(1)

    input_file = Path(args[0])
    output_file = Path(args[1]) if len(args) > 1 else input_file.with_suffix(".jxl")
    fourstack(input_file, output_file)


if __name__ == "__main__":
    main(sys.argv[1:])
