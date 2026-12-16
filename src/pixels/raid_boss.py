"""Vesper, the Hollow Sun. Run python -m pixels.raid_boss."""
import json
from math import cos, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

from . import Grid, pack, preview

SIZE = 208
CENTER = SIZE // 2
FLOOR = 196
PALETTE = dict(
    ink="#100e24", void="#201837", deep="#352454", violet="#65359a",
    iris="#a461dc", iron="#333355", steel="#545780", edge="#939bcc",
    rust="#693146", bronze="#b65b39", gold="#f5a842", sun="#ffe787",
    blue="#2155a6", aqua="#009fc9", ice="#43f6ed", white="#e4fffb",
)
TIMING = {
    "idle": [150] * 8,
    "eclipse": [130, 120, 120, 140, 280, 70, 90, 150],
    "slam": [120, 120, 160, 230, 65, 95, 140, 170],
    "defeat": [120, 120, 140, 100, 100, 140, 180, 300],
}


class Detail:
    """Place local pixel coordinates on either side of the centerline."""

    def __init__(self, grid, x, y, side=1):
        self.grid, self.x, self.y, self.side = grid, x, y, side

    def offset(self, x, y):
        return Detail(self.grid, self.x + x*self.side, self.y + y, self.side)

    def points(self, coords):
        return [(self.x + self.side*x, self.y + y) for x, y in coords]

    def fill(self, color, *coords):
        self.grid.polygon(self.points(coords), color)

    def line(self, color, *coords):
        self.grid.stroke(self.points(coords), color)

    def jewel(self, width, height, outer, inner):
        self.fill(outer, (0,-height), (width,0), (0,height), (-width,0))
        self.fill(inner, (0,2-height), (width-2,0), (0,height-2), (2-width,0))
        self.line("white", (0,2-height), (-1,0))


def mantle(d, wave):
    # Split hem with independently trailing strips.
    d.fill("ink", (0,14), (48,16), (42,69), (65+wave,116), (39,103),
           (45,123), (19,109), (12,130), (0,114))
    for x, length in [(32,111), (16,120), (0,125)]:
        fold = d.offset(x, 0)
        tip = x//2 + wave
        fold.fill("deep", (0,33), (12,30), (9,70), (tip+10,length),
                  (tip,length-13), (tip-4,length-2), (0,78))
        fold.fill("violet", (8,51), (9,72), (tip+10,length),
                  (tip,length-13), (tip+4,length-12))
        fold.line("iris", (tip+4,length-12), (tip+9,length-2))
    d.fill("void", (0,25), (31,35), (15,92), (0,119))
    d.line("bronze", (23,48), (12,88), (0,107))
    d.line("gold", (20,63), (13,89), (6,100))
    for y in (77, 90, 101):
        d.offset(0,y).jewel(3,5,"blue","ice")


def armor(d):
    for y, w in [(60,19), (50,25), (39,33)]:
        rib = d.offset(0,y)
        rib.fill("ink", (0,-4), (w,-11), (w-5,5), (0,16))
        rib.fill("iron", (0,-4), (w-2,-9), (w-6,2), (0,12))
        rib.fill("steel", (0,9), (w-6,0), (w-2,-9), (w-10,0))
        rib.line("bronze", (0,13), (w-5,3), (w-2,-5))
        rib.line("gold", (0,12), (w-6,2))
    # High collar, spiked pauldrons and layered gold rims.
    d.fill("ink", (0,21), (34,-18), (44,7), (74,-9), (64,19),
           (78,39), (42,48), (0,32))
    d.fill("violet", (4,21), (33,-14), (39,10), (24,27))
    d.line("iris", (12,12), (33,-15), (37,0))
    d.fill("bronze", (46,11), (72,-6), (62,18))
    d.fill("sun", (47,11), (72,-6), (59,8))
    for i in range(3):
        p = d.offset(4*i, -9*i)
        p.fill("ink", (21,29), (40,19), (59,25), (68,56), (40,46), (28,49))
        p.fill("iron", (23,29), (41,21), (57,26), (65,52), (40,43), (29,46))
        p.fill("steel", (23,29), (41,21), (57,26), (43,26), (33,38))
        p.fill("bronze", (23,29), (32,41), (40,38), (63,46), (65,53),
               (40,44), (29,47))
        p.fill("gold", (23,29), (32,41), (40,38), (63,46), (40,41), (30,44))
        p.line("sun", (24,30), (32,40), (40,38), (48,41))
    d.line("edge", (32,10), (48,3), (62,7))
    d.offset(49,15).jewel(6,9,"ink","aqua")
    d.offset(49,15).jewel(3,6,"ice","white")
    d.fill("bronze", (0,30), (39,16), (27,35), (0,49))
    d.fill("gold", (0,31), (39,16), (24,32), (0,42))
    d.line("sun", (8,28), (38,17))
    d.fill("rust", (6,35), (24,30), (33,22), (22,34))


def crown(d, wave):
    d.fill("ink", (0,-26), (20,-14), (21,12), (12,26), (0,32))
    # Swept horns.
    d.fill("ink", (12,0), (34,-9), (45,-23), (43,-43), (55,-27),
           (54,-12), (45,1), (18,13))
    d.fill("bronze", (15,1), (36,-9), (47,-23), (45,-39), (53,-26),
           (52,-13), (44,0), (18,11))
    d.fill("gold", (16,1), (36,-9), (47,-23), (45,-39), (51,-24),
           (47,-10), (36,0), (19,6))
    d.line("sun", (21,-2), (36,-9), (47,-23), (45,-39))
    for x,y in [(28,-4), (36,-8), (42,-15)]:
        d.line("rust", (x,y), (x+4,y+8))
        d.line("gold", (x+1,y), (x+5,y+7))
    d.fill("iron", (0,-25), (17,-15), (20,8), (14,22), (14,1), (0,-4))
    d.fill("steel", (2,-21), (17,-14), (19,-1), (12,-9))
    d.fill("gold", (0,-7), (13,-13), (22,-32), (21,-4), (15,1), (0,8))
    d.fill("bronze", (2,3), (17,-8), (21,-26), (20,-4), (0,8))
    d.line("sun", (0,-7), (13,-13), (22,-32))
    d.fill("ink", (0,7), (18,-1), (12,16), (0,27))
    d.fill("aqua", (2,7), (16,2), (23,2+wave), (31,-5+wave), (26,5),
           (14,7), (8,12), (3,11))
    d.fill("ice", (3,8), (17,3), (10,10), (5,10))
    d.line("white", (5,8), (13,6), (8,9))
    d.fill("gold", (18,6), (18,18), (8,28), (11,15))
    d.fill("rust", (17,11), (16,18), (9,26))
    for x in (2,6):
        d.line("steel", (x,16-x//2), (x,27-x))


def hand(d, curl):
    d.fill("ink", (-20,-19), (4,-32), (20,-22), (15,10), (-5,17), (-21,8))
    d.fill("violet", (-18,-18), (3,-29), (18,-21), (12,3), (-14,8))
    d.fill("iron", (-19,-17), (3,-24), (18,-17), (14,7), (-6,14), (-19,7))
    d.fill("steel", (-18,-16), (3,-23), (17,-16), (0,-17), (-14,-6))
    d.line("edge", (-18,-16), (3,-23), (16,-17))
    d.fill("gold", (-19,-10), (-5,-15), (16,-9), (0,-9), (-4,0))
    d.offset(-4,-6).jewel(6,9,"ink","aqua")
    d.offset(-4,-6).jewel(3,6,"ice","white")
    for j in reversed(range(4)):
        f = d.offset(-14+j*9, 5+abs(j-1)*2)
        length = 20-abs(j-1)*3-curl
        f.fill("ink", (-5,0), (0,-4), (6,-1), (6,11), (0,length+3), (-5,9))
        f.fill("steel", (-4,1), (0,-2), (4,0), (4,7), (-3,9))
        f.line("edge", (-4,3), (-4,1), (0,-2), (3,-1))
        f.fill("bronze", (-3,10), (4,8), (0,length))
        f.line("sun", (-3,10), (4,8))
        f.line("gold", (-3,11), (0,length))
    d.fill("ink", (-23,1), (-17,-7), (-9,-4), (-10,7), (-20,15))
    d.fill("steel", (-21,1), (-17,-5), (-11,-3), (-12,5), (-19,11))
    d.line("gold", (-21,2), (-13,6), (-19,11))


def frame(action, i):
    g = Grid(SIZE, SIZE, PALETTE)
    wave = (0,2,3,2,0,-2,-3,-2)[i]
    slam, cast, dead = action == "slam", action == "eclipse", action == "defeat"
    drop = (0,-3,-6,-7,11,10,6,2)[i] if slam else wave
    if dead:
        drop = (0,4,7,10,13,14,16,16)[i]
    y = 62 + drop
    center = Detail(g, CENTER, y)
    halo = ImageDraw.Draw(g.image)
    for radius, color in [(49,"bronze"), (48,"gold"), (44,"rust")]:
        halo.ellipse((CENTER-radius,y-radius,CENTER+radius,y+radius),
                     outline=g.colors[color])
    for j in range(12):
        a = tau*j/12
        center.offset(round(48*cos(a)),round(48*sin(a))).jewel(3,5,"gold","sun")

    for side in (-1, 1):
        d = Detail(g, CENTER, y, side)
        mantle(d.offset(0, min(0, 3-drop)), wave*side)
        armor(d)
        crown(d, wave*side)
    center.offset(0,-14).jewel(10,29,"bronze","gold")
    center.offset(0,-14).jewel(7,19,"ink","blue")
    center.offset(0,-14).jewel(4,13,"ice","white")
    core = center.offset(0,43)
    core.jewel(17,23,"ink","gold")
    core.jewel(14,19,"rust","void")
    core.jewel(11,11,"blue","aqua")
    core.jewel(6,10,"ice","white")

    for side in (-1, 1):
        x, h, curl = 71+side*wave, 121+wave*side, 0
        if slam:
            h = (121,102,76,67,175,175,154,132)[i]
            curl = (0,2,5,7,7,7,4,2)[i]
        if cast:
            x = (71,62,50,39,34,48,61,69)[i]
            h = (121,125,133,138,141,143,133,126)[i]
        if dead:
            h += min(46,i*10)
        hand(Detail(g, CENTER+side*x, h, side), curl)
        if slam and i in (4,5,6):
            impact = Detail(g, CENTER+side*x, FLOOR, side)
            for direction in (-1,1):
                for j in range(3):
                    u = direction*(9+4*j+3*(i-4))
                    v = (25,37,18)[i-4]-7*j
                    impact.fill("ice", (u,-1), (u+direction*4,-v), (u+direction*2,-1))
            impact.line("white", (-23,0), (24,0))
        for j in range(8):
            dy = (j*31-i*5)%85
            spark = Detail(g, CENTER+side*(23+(j*17)%44), 185-dy, side)
            spark.line("ice" if j%3 else "iris", (0,0), (1,-(j%3)))
    if cast:
        orb = Detail(g,CENTER,145)
        r = (0,4,9,15,21,30,43,0)[i]
        if r:
            for dr, color in [(0,"ice"),(-1,"aqua"),(-3,"blue")]:
                q = r+dr
                halo.ellipse((CENTER-q,145-q,CENTER+q,145+q),outline=g.colors[color],
                             fill=g.colors["void"] if i < 5 else None)
            orb.jewel(r//2, r, "ice","white")
            orb.jewel(r, r//2, "ice","white")
    if dead:
        # Break the shell into rising fragments, leaving the last cell empty.
        rng = Random(40)
        for x in range(0,SIZE,4):
            for row in range(0,SIZE,4):
                age = i*2 - (rng.randrange(8) + (SIZE-row)//32)
                if age >= 0:
                    box = (x,row,x+4,row+4)
                    if age == 0 and i < 7 and g.image.getpixel((x,row))[3]:
                        g.span(row,x,x+2,"ice")
                        g.image.paste((0,0,0,0),(x,row+1,x+4,row+4))
                    else:
                        g.image.paste((0,0,0,0),box)
    g.outline("ink")
    return g.image


def raid_scene(boss):
    from .knight import frame as knight

    scene = Image.new("RGBA", (512, 288))
    draw = ImageDraw.Draw(scene)
    rng = Random(40)
    for i, color in enumerate(("#171534", "#211d47", "#30265a", "#45316b",
                               "#62417e", "#905689", "#bf718c", "#ed9593")):
        draw.rectangle((0, 27*i, 511, 27*i+26), fill=color)
    for _ in range(190):
        x, y = rng.randrange(512), rng.randrange(166)
        draw.point((x,y), "#ceb8e1")
        if rng.randrange(12) == 0:
            draw.line((x,y-2,x,y+2), "#ceb8e1")
            draw.line((x-1,y,x+1,y), "#ceb8e1")
    for base, color in [(160, "#51356a"), (190, "#332652"), (210, "#211b40")]:
        for x in range(-24,540,22):
            top = base - rng.randrange(20,75)
            draw.polygon([(x-48,215),(x,top),(x+51,215)], fill=color)
            if rng.randrange(3) == 0:
                draw.rectangle((x-5,top-14,x+5,top+14), fill=color)
                draw.polygon([(x-6,top-14),(x,top-41),(x+6,top-14)], fill=color)
                draw.line((x,top-10,x,top-5), "#e99787")
    draw.rectangle((0,211,511,287), fill="#39335b")
    for y in (211,218,229,245,267):
        draw.line((0,y,511,y), "#17132e")
        draw.line((0,y+1,511,y+1), "#63517c")
    for x in range(-300,301,40):
        draw.line((256+x,211,256+2*x,287), "#211b40")
    for r in (79,83,99):
        draw.ellipse((256-r,232-r//5,256+r,232+r//5), outline="#a67b81")
    draw.ellipse((183,218,329,237), fill="#19132f")
    scene.alpha_composite(boss, (256-CENTER, 228-FLOOR))
    for row in range(4):
        for col in range(5):
            x, y = 19 + col*38 + row*12, 218 + row*21 - col*2
            unit = knight("guard" if col == 4 else "idle", rng.randrange(6))
            for mirror in (False, True):
                pos = 511-x if mirror else x
                draw.ellipse((pos-15,y-3,pos+15,y+2), fill="#16132d")
                if mirror:
                    unit = unit.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                scene.alpha_composite(unit, (pos-(26 if mirror else 21), y-41))
    return scene


def render():
    out = Path("out/raid_boss")
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for action, durations in TIMING.items():
        row = [frame(action,i) for i in range(8)]
        frames.extend(row)
        loop = [preview(f,3) for f in row]
        loop[0].save(out / f"{action}.png", save_all=True, append_images=loop[1:],
                     duration=durations, loop=1 if action == "defeat" else 0)
    preview(raid_scene(frames[0]), 3).save(out / "raid.png")
    sheet = pack(frames,8)
    sheet.save(out / "raid_boss.png")
    preview(sheet,2).save(out / "preview.png")
    data = {"name": "Vesper, the Hollow Sun", "raid_size": 40,
            "frame_size": [SIZE,SIZE], "origin": [CENTER,FLOOR], "columns": 8,
            "animations": {k: {"row": i, "duration_ms": v, "loop": k == "idle"}
                           for i,(k,v) in enumerate(TIMING.items())}}
    data["animations"]["slam"]["impact_frame"] = 4
    data["animations"]["eclipse"]["release_frame"] = 5
    (out / "raid_boss.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__ == "__main__":
    render()
