"""Optional Linux FLIP 1.7 replay for machines without the original helper."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Run inside Linux with flip-evaluator 1.7")
    import flip_evaluator
    import numpy as np
    from PIL import Image

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames", type=Path)
    folder = p.parse_args().frames
    manifest = folder/"pairs.tsv"
    scores = folder/"flip.tsv"
    if version("flip-evaluator") != "1.7":
        raise ValueError("expected FLIP 1.7")
    lines = []
    for row in manifest.read_text().splitlines():
        key, ref, test = row.split("\t")
        a, b = (np.asarray(Image.open(name).convert("RGB"), dtype=float)/255 for name in (ref, test))
        _, value, _ = flip_evaluator.evaluate(a, b, "LDR", inputsRGB=True, applyMagma=False,
                                              parameters={"ppd": 67.})
        lines.append(f"{key}\t{value}")
    with scores.open("x") as out:
        out.write("\n".join(lines)+"\n")
    with (folder/"flip.python.json").open("x") as out:
        json.dump(dict(version="1.7", script=digest(Path(__file__)), scores=digest(scores),
                       manifest=digest(manifest)), out)


if __name__ == "__main__":
    main()
