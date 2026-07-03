# oh-dng

This is a simple dng converter tailored for the Panasonic DMC-GX85 (the camera
the author owns) aimed towards efficiently re-compressing `.RW2` files with
JPEG-XL. It uses libraw, tifffile, and exiftool to create DNG 1.7.1.0 output
preserving the Bayer data from a [B G G R] camera. Lossless JPEG-XL compression
is used, with a path towards enabling lossy compression.
