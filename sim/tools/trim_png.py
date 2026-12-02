"""Trim the white margin LTspice's EMF export leaves around the drawing."""
import sys
from PIL import Image, ImageChops
for path in sys.argv[1:]:
    im = Image.open(path).convert("RGB")
    diff = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255)))
    box = diff.point(lambda v: 255 if v > 24 else 0).getbbox()
    if box:
        m = 40
        box = (max(box[0] - m, 0), max(box[1] - m, 0), min(box[2] + m, im.width), min(box[3] + m, im.height))
        im.crop(box).save(path)
    print(path.split("\\")[-1].split("/")[-1], im.size, "->", Image.open(path).size)
