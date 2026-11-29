#!/usr/bin/env python3
"""Inspect CPU EASU and RCAS stage values for a single frozen view."""

from pathlib import Path

import numpy as np
from PIL import Image
import torch

from fsr1_mobile_torch import _easu_mobile, _rcas

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "out/fsr1-mobile-forward-preflight-20261128"
INPUT = BASE / "crystalline_iceplant/distance_3.3r/native_input_retry1/frame_v00.png"
TARGET = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/manymesh_fsr1/frame_v00.png"
OUT = BASE / "diagnostics"


def read(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0


def stats(name, data):
    print(name, "mean", data.mean(axis=(0, 1)), "std", data.std(axis=(0, 1)),
          "max", data.max(), "nonzero", np.mean(data.max(axis=2) > 0),
          "over_1pct", np.mean(data.max(axis=2) > 1 / 255))


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    inp = torch.from_numpy(read(INPUT).copy()).flip(0)
    with torch.no_grad():
        easu = _easu_mobile(inp).flip(0).numpy().clip(0, 1)
        final = _rcas(torch.from_numpy(easu.copy()), 0.9).numpy().clip(0, 1)
    target = read(TARGET)
    source = read(INPUT)
    for name, data in (("input", source), ("easu", easu), ("rcas", final),
                       ("filament", target)):
        stats(name, data)
        Image.fromarray(np.rint(data * 255).astype(np.uint8), mode="RGB").save(
            OUT / f"{name}.png")


if __name__ == "__main__":
    main()
