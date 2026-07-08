from enum import IntEnum


class Panasonic(IntEnum):
    """
    .RW2 tags that match between exiftool and tifffile.pages.first.tags[id]
    """

    PanasonicRawVersion = 1
    SensorWidth = 2
    SensorHeight = 3
    SensorTopBorder = 4
    SensorLeftBorder = 5
    SensorBottomBorder = 6
    SensorRightBorder = 7
    SamplesPerPixel = 8
    BitsPerSample = 10
    LinearityLimitRed = 14
    LinearityLimitGreen = 15
    LinearityLimitBlue = 16
    ISO = 23
    BlackLevelRed = 28
    BlackLevelGreen = 29
    BlackLevelBlue = 30
    WBRedLevel = 36
    WBGreenLevel = 37
    WBBlueLevel = 38
    RawFormat = 45
    CropTop = 47
    CropLeft = 48
    CropBottom = 49
    CropRight = 50
    Make = 271
    Model = 272
    RowsPerStrip = 278
    RawDataOffset = 280
