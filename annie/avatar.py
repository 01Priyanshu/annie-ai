"""Build Annie's female VRM character, or open her native avatar window.

Builds from public VRoid sample models; no privately selected character files are
required. The model keeps its rig, expressions and speech blend shapes. See
CREDITS.md for original code and model credits and their usage terms.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import requests
from PIL import Image

from annie_core.config import ROOT
from annie_core.avatar import lookalike, outfit
from annie_core.avatar.edition import read_glb, write_glb

OUT = ROOT / "dashboard" / "public" / "avatar" / "annie.vrm"
PALETTE = {
    "HAIR_DARK": (42, 21, 14), "HAIR_LIGHT": (154, 94, 55),
    "SWEATER_DARK": (49, 83, 130), "SWEATER_LIGHT": (185, 215, 249),
    "JACKET_DARK": (61, 112, 175), "JACKET_LIGHT": (237, 245, 255),
    "COLLAR_DARK": (46, 67, 117), "COLLAR_LIGHT": (131, 172, 229),
    "HP_SHELL": (0.93, 0.96, 1.0), "HP_CUSHION": (0.22, 0.30, 0.43),
    "HP_ACCENT": (0.40, 0.68, 1.0), "HP_EAR": (0.65, 0.81, 1.0),
}


def jacket(image: Image.Image) -> Image.Image:
    # A clean blue-and-cream jacket, with no borrowed lettering.
    return lookalike.recolor_ramp(image, PALETTE["JACKET_DARK"], PALETTE["JACKET_LIGHT"], 0.06, 0.92)


def skirt(image: Image.Image) -> Image.Image:
    return lookalike.recolor_ramp(image, (55, 83, 143), (175, 205, 246), 0.04, 0.92)


def brows(image: Image.Image) -> Image.Image:
    result = Image.new("RGBA", image.size, (75, 41, 25, 255))
    result.putalpha(image.convert("RGBA").getchannel("A"))
    return result


def ensure_sample(path: Path, url: str) -> None:
    if path.exists():
        return
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    if not response.content.startswith(b"glTF"):
        raise ValueError("The avatar download was not a VRM model; retry the build.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".download")
    temp.write_bytes(response.content)
    temp.replace(path)


def personalize_metadata(gltf: dict) -> None:
    # Keep licensing fields and model credit; only personalize character identity.
    meta = gltf["extensions"]["VRM"]["meta"]
    meta["title"] = "Annie"
    meta["version"] = "annie-1"
    gltf.setdefault("asset", {}).setdefault("extras", {})["annie_design"] = {
        "version": 1, "hair": "chestnut", "outfit": "soft blue and cream",
        "headphones": "ice blue", "credits": "CREDITS.md",
    }


def build(out: Path = OUT) -> Path:
    ensure_sample(lookalike.BASE, lookalike.BASE_URL)
    ensure_sample(outfit.DONOR, outfit.DONOR_URL)
    source, _ = read_glb(lookalike.BASE.read_bytes())
    source_author = source["extensions"]["VRM"]["meta"].get("author", "VRoid sample model creators")
    out.parent.mkdir(parents=True, exist_ok=True)
    # Write atomically, so a failed rebuild never replaces a working character.
    with tempfile.TemporaryDirectory(prefix="annie-avatar-", dir=out.parent) as folder:
        working = Path(folder) / "character.vrm"
        replacements = {**PALETTE, "jacket": jacket, "skirt": skirt, "brows": brows}
        with patch.multiple(lookalike, **replacements):
            lookalike.build(out=working)
        gltf, blob = read_glb(working.read_bytes())
        gltf["extensions"]["VRM"]["meta"]["author"] = source_author
        personalize_metadata(gltf)
        views = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
                 for v in gltf["bufferViews"]]
        working.write_bytes(write_glb(gltf, views))
        working.replace(out)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(prog="annie.avatar", description="Annie's desktop character")
    parser.add_argument("--build", action="store_true", help="Build Annie's female VRM model")
    parser.add_argument("--output", type=Path, default=OUT, help="Where to save the built model")
    args, remaining = parser.parse_known_args()
    if args.build:
        if remaining:
            parser.error("Unknown build arguments: " + " ".join(remaining))
        print("Building Annie's chestnut-haired, blue-and-cream character...")
        print(f"Annie avatar ready: {build(args.output)}")
    else:
        from annie_core.avatar import main as open_avatar

        open_avatar(remaining)


if __name__ == "__main__":
    main()
