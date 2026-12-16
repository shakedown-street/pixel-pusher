"""Run with python -m pixels.knight to export the right-facing knight."""
import json
from math import radians, cos, sin
from pathlib import Path

from PIL import Image

from . import Grid, pack, preview, snap

COLORS = dict(zip("#dsmlwbrRPGAYB", (
    "#151329", "#303051", "#50577a", "#8497b6", "#bfd9e4", "#fffbe9",
    "#662442", "#ac2446", "#ed4044", "#ff8861", "#a35635", "#f49f39",
    "#ffdf70", "#285190",
), strict=True))
COLORS.update(azure="#2986f5", sky="#83deff")

HELM = """
     #######
   ##mlllllw##
  #smllwwwwllm#
 #dsmlwwllllmlm#
 #dsmmllllmmmlm#
 #dssmmmmsssmlm#
##mmmmllllllwwww#
#ssm#############
#sYs##dd#######d#
#dssmmllllllwwll#
 #dssmmml#l#llm#
 #ddssmml#l#llm#
  ##dssmmlmmlm#
    ###smmmmm#
       ######
"""
SHIELD = """
     ###
  ###YYY###
 #YAAABBAAY#
 #ABBBBBBBA#
 #ABBBwBBBA#
 #GBBlwlBBG#
 #GBllwllBG#
 #GBBlwlBBG#
 #GBBBlBBBG#
  #ABBlBBA#
  #GABBBAG#
   #GABAG#
    #GYG#
     ###
"""
CHEST = """
  ##bbbbbbbb##
 #rRRRRRRRRRrr#
 #brrrRRRrrrb#
  #dsmllllwm#
  #dssmmllms#
  #dssmmllms#
  #ddssmmmm#
  #bbGGYYGG#
  #dsmmAAms#
 #dssmmlmlmm#
 #dssms#ssmm#
  ##### ####
"""
GLOVE = """
 ###
#mlm#
#sms#
#dsd#
 ###
"""
BOOT = """
 ###
#mlm#
#sms#
#dsmm##
#smmlll#
########
"""
PAULDRON = """
  ####
 #mllw#
#smlllm#
#dssmmm#
 #ddss#
  ####
"""
# Per-frame durations in milliseconds.
TIMING = {
    "idle": [180, 160, 180, 180, 160, 180],
    "run": [90, 80, 80, 90, 80, 80],
    "slash": [100, 130, 65, 80, 110, 150],
    "guard": [90, 90, 240, 180, 110, 100],
}


def stamp(g, art, x, y, dark=False):
    for j, row in enumerate(art.strip("\n").splitlines()):
        for i, c in enumerate(row):
            if c != " ":
                g.pixel((x + i, y + j), {"l": "m", "m": "s", "s": "d"}.get(c, c)
                        if dark else c)


def sword(g, x, y, angle):
    a = radians(angle)
    def point(t, side=0):
        return snap(x + t*cos(a) - side*sin(a), y + t*sin(a) + side*cos(a))

    g.stroke([point(-4), point(4)], "G")
    g.pixel(point(-4), "Y")
    g.polygon([point(3, -1), point(12, -1), point(15),
               point(12, 1), point(3, 1)], "m")
    g.stroke([point(4, -1), point(12, -1), point(15)], "w", clean=True)
    g.stroke([point(4), point(13)], "l")
    for t, c in [(3, "G"), (4, "Y")]:
        g.stroke([point(t, -3), point(t, 3)], c)
    stamp(g, GLOVE, x - 2, y - 2)


def frame(action: str, i: int) -> Image.Image:
    g = Grid(48, 48, COLORS)
    run = action == "run"
    slash = action == "slash"
    guard = action == "guard"
    bob = {"idle": (0, 0, -1, -1, 0, 0), "run": (-1, 1, 0, -1, 1, 0),
           "slash": (0, 1, -1, 1, 2, 1), "guard": (0, 1, 2, 2, 1, 0)}
    x = 21 + ((0, -2, 1, 3, 2, 1)[i] if slash else 0)
    y = 24 + bob[action][i]
    wave = (0, -1, -1, 0, 1, 1)[i]

    # Cape folds pull out behind the shoulders during the stride.
    u, v = (3, 29 + wave) if run else (6 + wave, 36 + wave)
    g.polygon([(x-4,y), (u+5,v-4), (u,v), (u+6,v-1),
               (u+4,v+1), (x,v), (x,y)], "b")
    g.polygon([(x-5,y), (u+4,v-5), (u,v), (u+6,v-2), (x-2,y+3)], "r")
    g.stroke([(x-5,y), (u+4,v-5), (u+1,v-1)], "R", clean=True)

    for far in (True, False):
        if run:
            dx, lift = [(8,1), (3,0), (-3,0), (-11,3), (-7,5), (3,4)][(i+3*far)%6]
        else:
            dx, lift = (5 if far else -4), 0
            if slash and far:
                dx += (0, 0, 2, 3, 3, 1)[i]
        foot = 21 + dx
        g.polygon([(x-2,y+7), (x+3,y+7), (foot+2,39-lift), (foot-2,39-lift)], "d")
        stamp(g, BOOT, foot-2, 36-lift, far)

    stamp(g, CHEST, x-7, y-2)
    if slash:
        hx, hy, angle = [(30,27,-65), (28,20,-105), (31,20,-48),
                         (30,28,0), (31,32,31), (30,31,-22)][i]
        if i == 3:
            g.stroke([(33,7),(39,11),(43,17),(45,23),(45,26)], "w", clean=True)
            g.stroke([(37,12),(41,17),(43,22)], "Y", clean=True)
    else:
        hx, hy = x+10, y+5 + int(action == "idle" and i == 4)
        angle = (-54,-51,-48,-54,-57,-58)[i] if run else -64 + 3*wave
        if guard:
            angle -= (0, 8, 18, 18, 8, 0)[i]
    g.polygon([(x+2,y), (x+6,y), (hx+1,hy), (hx-1,hy+1), (x+3,y+4)], "s")
    sword(g, hx, hy, angle)

    # Helmet and trailing horsehair crest.
    h = x + (2 if run else 0)
    t = y-14
    end = h-15-wave
    tip = t + (0 if run else 4) + wave
    g.polygon([(h+1,t), (h-3,t-5), (h-9,t-5), (end,tip-2),
               (end-1,tip+2), (end+4,tip), (end+3,tip+2),
               (h-7,t-1), (h-4,t-1), (h-2,t+2)], "B")
    g.polygon([(h,t), (h-3,t-5), (h-9,t-5), (end,tip-2),
               (end,tip), (h-8,t-3), (h-4,t-3)], "azure")
    g.span(t-5, h-8, h-5, "sky")
    g.span(t-1, h-3, h, "A")
    stamp(g, HELM, h-8, t)
    stamp(g, PAULDRON, x-9, y)
    shift = (0, 5, 11, 10, 5, 0)[i] if guard else 0
    if run:
        shift = (-2, -1, 1, 2, 1, -1)[i]
    stamp(g, SHIELD, x-11+shift, y+2-(shift//2 if guard else 0))
    g.outline("#")
    return g.image


def render():
    out = Path("out/knight")
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for name, durations in TIMING.items():
        row = [frame(name, i) for i in range(6)]
        frames.extend(row)
        loop = [preview(f, 6) for f in row]
        loop[0].save(out / f"{name}.png", save_all=True, append_images=loop[1:],
                     duration=durations, loop=0)
    sheet = pack(frames, 6)
    sheet.save(out / "knight.png")
    preview(sheet, 4).save(out / "preview.png")
    data = {"frame_size": [48, 48], "origin": [21, 41], "columns": 6,
            "animations": {k: {"row": i, "duration_ms": v}
                           for i, (k, v) in enumerate(TIMING.items())}}
    (out / "knight.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    render()
