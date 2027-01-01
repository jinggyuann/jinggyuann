"""Rebuilds every image in assets/. Run from the repo root: python3 tools/build.py

Edit DOORS to add, rename or restyle a project door, then add its link in README.md.
Colours: teal, leaf, ember, gold, violet, sky, rose, stone.
Emblems: case, isle, mail, star, gear, chart, code, bolt.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# (file slug, sign label, colour, emblem, seconds of offset so doors don't open together)
DOORS = [
    ("jobxy",           "JOBXY",           "teal",   "case",  0.0),
    ("icon-camp",       "ICON CAMP",       "gold",   "chart", 2.5),
    ("icon-ims",        "ICON IMS",        "violet", "gear",  5.0),
    ("icon-ems",        "ICON EMS",        "sky",    "bolt",  7.5),
    ("mail",            "DOMAIN MAIL",     "stone",  "mail",  1.2),
    ("ubin-kakis",      "UBIN KAKIS",      "leaf",   "isle",  3.7),
    ("sumber-holistik", "SUMBER HOLISTIK", "rose",   "star",  6.2),
    ("website",         "JINGYUAN.ME",     "ember",  "code",  8.7),
]

# One weight for every sign, so they all match. "SUMBER HOLISTIK" is too wide for bold.
SIGN_WEIGHT = "regular"

if __name__ == "__main__":
    files = {f"banner-{phase}.svg": G.banner(phase) for phase in G.PHASES}
    for slug, label, colour, emblem, delay in DOORS:
        files[f"door-{slug}.svg"] = G.door(label, colour, emblem, delay, weight=SIGN_WEIGHT)
    files["inventory.svg"] = G.inventory()
    os.makedirs(OUT, exist_ok=True)
    for name, svg in files.items():
        with open(os.path.join(OUT, name), "w") as fh:
            fh.write(svg)
        print(f"{name:28s} {len(svg) / 1024:6.1f} KB")
