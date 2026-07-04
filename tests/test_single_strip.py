from pathlib import Path

import tifffile

import oh_dng


def test_rw2_conversion_writes_main_image_as_single_strip(tmp_path):
    for raw_path in Path("tests", "samples").glob("*.RW2"):
        output_path = tmp_path / raw_path.with_suffix(".dng").name

        oh_dng.main([str(raw_path), str(output_path)])

        with tifffile.TiffFile(output_path) as tif:
            page = tif.pages.first
            assert page.imagelength == page.rowsperstrip
            assert len(page.dataoffsets) == 1
            assert len(page.databytecounts) == 1
