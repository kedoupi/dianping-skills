"""Assemble a locally retouched rectangular patch at the original resolution."""
import argparse
from io import BytesIO
from pathlib import Path
from PIL import Image

def save_new(image, output):
    """Never overwrite: an existing path may be the patch or a hard link to the source."""
    data = BytesIO()
    image.save(data, format="PNG")
    with open(output, "xb") as target:
        target.write(data.getvalue())

def repair(source, patch, box, output):
    if Path(source).resolve() == Path(output).resolve():
        raise ValueError("Use a new output file")
    with Image.open(source) as original, Image.open(patch) as edit:
        x, y, right, bottom = box
        if not (0 <= x < right <= original.width and 0 <= y < bottom <= original.height):
            raise ValueError("Invalid repair bounds")
        if original.mode not in ("RGB", "RGBA", "L"):
            raise ValueError("Convert unsupported color mode before editing")
        result = original.copy()
        region = edit.convert(original.mode).resize((right-x,bottom-y), Image.Resampling.LANCZOS)
        if original.mode == "RGBA":
            region.putalpha(original.crop(box).getchannel("A"))
        result.paste(region, (x,y))
        save_new(result, output)

def remove_light_overlay(source, box, output):
    """Inpaint bright neutral strokes inside a visually selected region."""
    import numpy as np
    from scipy.ndimage import binary_dilation, median_filter, distance_transform_edt, convolve
    if Path(source).resolve() == Path(output).resolve():
        raise ValueError("Use a new output file")
    with Image.open(source) as im:
        x, y, right, bottom = box
        if im.mode != "RGB" or not (0 <= x < right <= im.width and 0 <= y < bottom <= im.height):
            raise ValueError("Expected RGB photo and valid region")
        data = np.asarray(im.crop(box)).astype(float)
        level = data.min(axis=2)
        mask = binary_dilation((level > 150) & ((level - median_filter(level, size=17) > 12) | (level > 185)),iterations=2)
        if mask.all() or not mask.any():
            raise ValueError("No usable light overlay mask; use a local image patch")
        iy, ix = distance_transform_edt(mask, return_distances=False, return_indices=True)
        fixed = data[iy, ix].copy()
        kernel = np.array([[0,1,0],[1,0,1],[0,1,0]],dtype=float)[:,:,None]/4
        for _ in range(90):
            fixed[mask] = convolve(fixed, kernel, mode="nearest")[mask]
        result = im.copy()
        result.paste(Image.fromarray(np.uint8(np.clip(fixed,0,255))), (x,y))
        save_new(result, output)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source","output"):
        p.add_argument(name)
    p.add_argument("--patch", help="Edited region; omit for automatic bright-text inpainting")
    p.add_argument("--box", type=int, nargs=4, required=True)
    args = p.parse_args()
    if args.patch:
        repair(args.source,args.patch,args.box,args.output)
    else:
        remove_light_overlay(args.source,args.box,args.output)
