"""Render the Meridian Vault at the knight and raid boss's native scale."""
import json
from math import cos, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

from . import knight, preview, raid_boss

SIZE = (768, 432)
CX = SIZE[0] // 2
BOSS = (CX, 292)
ARENA = [(134, 255), (634, 255), (731, 312), (731, 376),
         (640, 416), (128, 416), (37, 376), (37, 312)]
INK, DARK, STONE, LIGHT = "#100f24", "#211d39", "#383252", "#66577a"
BRASS, GOLD, SUN = "#854348", "#e58c46", "#ffdf85"
BLUE, ICE, WHITE = "#12679b", "#42ede6", "#e3fffa"


def diamond(d, x, y, w, h, color):
    d.polygon([(x-w,y), (x,y-h), (x+w,y), (x,y+h)], color)


def sky(d):
    rng = Random(9)
    colors = ["#201943", "#35215d", "#492570", "#662f7a", "#863978",
              "#ac4977", "#da6073", "#f5816c", "#ffac71", "#ffdc89"]
    for i, color in enumerate(colors):
        y = i*19
        d.rectangle((0,y,767,240), color)
        for _ in range(50):
            x = rng.randrange(768)
            v = y-rng.randrange(6)
            d.line((x,v,x+rng.randrange(32),v), color)
    for _ in range(250):
        x, y = rng.randrange(768), rng.randrange(124)
        d.point((x,y), "#ffc6aa")
        if rng.randrange(14) == 0:
            diamond(d,x,y,1,3,SUN)
    for _ in range(60):
        x, y = rng.randrange(768), rng.randrange(98,184)
        w = rng.randrange(10,75)
        d.polygon([(x-w,y),(x-6,y-3),(x+7,y-3),(x+12,y-1),(x+w,y)], "#fd9975")

    # The corona sits above Vesper's crown.
    for i in range(96):
        a = tau*i/96
        r = (92,64,74,62)[i%4]
        d.polygon([(CX+round(u*cos(t)), 61+round(u*sin(t)))
                   for u,t in ((50,a-.04),(r,a),(50,a+.04))], "#ffab58")
    for r, color in [(60,GOLD),(57,SUN),(54,"#fff6ba"),(51,"#ffcb62"),
                     (50,"#451e48"),(48,"#1d1537")]:
        d.ellipse((CX-r,61-r,CX+r,61+r),color)
    for r in (71,74,97):
        d.ellipse((CX-r,61-r,CX+r,61+r),outline=SUN if r == 74 else GOLD)
    for i in range(12):
        a = i*tau/12
        x, y = CX+round(74*cos(a)), 61+round(74*sin(a))
        diamond(d,x,y,5,8,BRASS)
        diamond(d,x,y,3,6,SUN)

    for base, color in [(184,"#a64a69"), (201,"#71355e"), (221,"#412652")]:
        for x in range(0,790,13):
            y = base-rng.randrange(12,43)
            w = rng.randrange(3,10)
            d.rectangle((x-w,y,x+w,230),color)
            d.polygon([(x-w-2,y),(x,y-rng.randrange(8,39)),(x+w+2,y)],color)
            for j in range(3):
                d.line((x-2,y+j*6+2,x-2,y+j*6+4), "#ef9866")


def pillar(d, x, bottom, w):
    for half, color in [(w,INK),(w-3,STONE),(w-6,DARK),(w-10,STONE)]:
        d.rectangle((x-half,0,x+half,bottom),color)
    for a in range(x-w+5,x+w-3,7):
        d.line((a,0,a,bottom), INK)
        d.line((a+1,0,a+1,bottom), LIGHT)
    for y in (bottom-4,bottom-15,bottom-40,54,44):
        d.rectangle((x-w-5,y-5,x+w+5,y+3),INK)
        d.rectangle((x-w-4,y-4,x+w+4,y),STONE)
        d.line((x-w-4,y-4,x+w+4,y-4), GOLD if y == bottom-40 else LIGHT)
        d.line((x+w-4,y-3,x+w+3,y-3),SUN)
    d.line((x+w-1,0,x+w-1,bottom-45),BRASS)


def architecture():
    half = Image.new("RGBA", (CX, SIZE[1]))
    d = ImageDraw.Draw(half)
    # Lancet windows and their nested stone ribs.
    d.rectangle((0,0,222,223), DARK)
    for x in (42,136):
        for w, color in [(46,INK),(43,LIGHT),(41,STONE),(37,INK),
                         (34,GOLD),(33,BRASS),(31,(0,0,0,0))]:
            top = 94-2*w
            d.polygon([(x-w,204),(x-w,top+66),(x-w+5,top+39),
                       (x-w//2,top+15),(x,top),(x+w//2,top+15),
                       (x+w-5,top+39),(x+w,top+66),(x+w,204)],color)
        for sign in (-1,1):
            u = x+sign*12
            d.line([(u,203),(u,99),(x+sign*20,81),(x+sign*31,72)],DARK,4)
            d.line([(u,99),(x,83),(x-sign*12,99)],DARK,3)
        diamond(d,x,66,15,23,DARK)
        diamond(d,x,66,11,18,GOLD)
        diamond(d,x,66,10,16,(0,0,0,0))
    for dx,color,width in [(0,INK,34),(2,LIGHT,23),(3,STONE,20),(8,INK,9),(10,GOLD,2)]:
        d.line([(210+dx,197),(210+dx,122),(218+dx,84),(236+dx,48),
                (265+dx,16),(296+dx,-4)],color,width)
    # Balustrade behind the steps.
    for x in range(0,CX,15):
        d.rectangle((x,196,x+5,224),DARK)
        diamond(d,x+2,204,5,8,STONE)
    for y in (192,212):
        d.rectangle((0,y,CX,y+8),INK)
        d.rectangle((0,y,CX,y+3),STONE)
        d.line((0,y,CX,y),GOLD)
    pillar(d,89,225,13)
    pillar(d,204,227,23)
    pillar(d,20,252,26)
    for x, y, w in [(204,163,23),(20,191,17)]:
        for offset,color in [(0,INK),(2,BRASS),(4,GOLD),(5,"#482263"),(9,"#602b83")]:
            a = w-offset
            d.polygon([(x-a,0),(x+a,0),(x+a,y-offset-21),(x,y-offset),
                       (x-a,y-offset-21)],color)
        for h in (30,56,82,108):
            diamond(d,x,h,4,9,GOLD)
            diamond(d,x,h,2,6,DARK)
        diamond(d,x,78,16,33,GOLD)
        diamond(d,x,78,13,28,DARK)
        diamond(d,x,78,8,20,BLUE)
        diamond(d,x,78,5,14,ICE)
        diamond(d,x,78,2,9,WHITE)
    for x,y in [(260,85),(284,42),(89,117)]:
        for v in range(0,y,6):
            d.ellipse((x-2,v-2,x+2,v+5),outline=INK)
            d.line((x+1,v,x+1,v+2),GOLD)
        diamond(d,x,y,9,19,INK)
        diamond(d,x,y,6,14,GOLD)
        diamond(d,x,y,4,11,BLUE)
        diamond(d,x,y,2,8,ICE)
    return half


def brazier(d, x, y, phase):
    d.polygon([(x-16,y),(x-6,y-12),(x-6,y-35),(x+6,y-35),
               (x+6,y-12),(x+16,y)],INK)
    d.rectangle((x-4,y-32,x+4,y-9),STONE)
    for v,w in [(0,17),(-7,12),(-31,11),(-38,20)]:
        d.rectangle((x-w,y+v-4,x+w,y+v+1),INK)
        d.line((x-w,y+v-4,x+w,y+v-4),GOLD)
        d.line((x-w+2,y+v-3,x+w-2,y+v-3),BRASS)
    diamond(d,x,y-21,3,8,ICE)
    for j in range(7):
        u = x+(j-3)*4
        h = 11+(3-abs(j-3))*7+(j*7+phase)%9
        sway = (j*5+phase)%8-4
        for k,color in enumerate((BLUE,ICE,WHITE)):
            v = y-43
            t = v-h+k*6
            d.polygon([(u-5+k,v),(u-4+k,v-7),(u+sway,t+6),
                       (u+sway-3,t),(u+4-k,v-9),(u+5-k,v)],color)
        d.point((u+sway*2,y-51-h),ICE)


def paving():
    floor = Image.new("RGBA", SIZE, DARK)
    d = ImageDraw.Draw(floor)
    rng = Random(23)
    for i, y in enumerate((250,264,280,299,321,347,378,415)):
        width = 48+i*6
        for x in range(-width//2*(i%2),768,width):
            u = round((x-CX)*.08)
            right = x+width + round((x+width-CX)*.08)
            shade = rng.choice(("#3c365c","#443c63","#413961","#40385e"))
            d.polygon([(x,y),(x+width,y),(right,y+42),(x+u,y+42)],
                      shade,outline="#292643")
            d.line((x+2,y+1,x+width-2,y+1),"#554c73")
            for _ in range(5):
                a, b = x+rng.randrange(width), y+rng.randrange(2,16)
                d.line((a,b,a+rng.randrange(2,7),b),"#4c436a")
    # Elliptical inlays on the receding plane.
    def polar(a, r):
        return CX+round(r*cos(a)), 332+round(.302*r*sin(a))

    for r, color in [(259,DARK),(253,BRASS),(249,"#bc805e"),(216,DARK),
                     (213,"#c68762"),(204,DARK),(153,LIGHT),(94,DARK),(87,BRASS)]:
        h = round(.302*r)
        d.ellipse((CX-r,332-h,CX+r,332+h),outline=color,width=2)
    for i in range(96):
        a = tau*i/96
        d.line([polar(a,220),polar(a,239 if i%2 else 245)],LIGHT,2)
        if i%6 == 0:
            x, y = polar(a,232)
            diamond(d,x,y,16,6,DARK)
            diamond(d,x,y,12,4,GOLD)
            diamond(d,x,y,8,3,BLUE)
            diamond(d,x,y,5,1,ICE)
        if i%3 == 0:
            d.polygon([polar(a-.084,93),polar(a,193 if i%6 == 0 else 141),
                       polar(a+.084,93)],"#554769",outline="#8e6474")
    for w,h,color in [(79,23,DARK),(67,19,"#b27b68"),(60,17,STONE),
                      (38,13,BLUE),(23,9,ICE)]:
        diamond(d,CX,332,w,h,color)
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).polygon(ARENA,255)
    floor.putalpha(mask)
    return floor


def room(phase=0):
    scene = Image.new("RGBA", SIZE, INK)
    d = ImageDraw.Draw(scene)
    sky(d)
    wall = architecture()
    scene.alpha_composite(wall)
    scene.alpha_composite(wall.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(CX,0))
    d.rectangle((0,221,767,431),DARK)
    for i in range(6):
        y, x = 219+i*6, 146-i*9
        d.rectangle((x,y,768-x,y+5),INK)
        d.rectangle((x,y,768-x,y+2),STONE)
        d.line((x,y,768-x,y),LIGHT)
        for u in range(x+20,768-x,52):
            d.line((u,y,u,y+2),INK)
        for u in (x,768-x-25):
            d.rectangle((u,y,u+25,y+5),BRASS)
            d.line((u,y,u+25,y),GOLD)
    for offset,color,width in [(12,INK,34),(5,STONE,26),(2,GOLD,17),
                               (2,BRASS,14),(0,INK,8)]:
        edge = [(x,y+offset) for x,y in ARENA]
        d.line(edge+[edge[0]],color,width,joint="curve")
    scene.alpha_composite(paving())
    for x,y in [(88,257),(272,228),(34,402)]:
        for u in (x,768-x):
            brazier(d,u,y,u%9+phase)
    return scene


def formation():
    for row in range(4):
        for col in range(5):
            x, y = 134+col*46+row*6, 293+row*37+col*2
            yield x,y
            yield 768-x,y


def encounter(scene, phase=0):
    result = scene.copy()
    d = ImageDraw.Draw(result)
    x,y = BOSS
    d.ellipse((x-74,y-8,x+74,y+8),DARK)
    result.alpha_composite(raid_boss.frame("idle",phase),
                           (x-raid_boss.CENTER,y-raid_boss.FLOOR))
    rng = Random(40)
    for x,y in formation():
        unit = knight.frame("guard" if abs(x-CX)<80 else "idle",(rng.randrange(6)+phase*6//8)%6)
        d.ellipse((x-15,y-3,x+15,y+2),DARK)
        if x > CX:
            unit = unit.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        result.alpha_composite(unit,(x-(26 if x>CX else 21),y-41))
    return result


def render():
    out = Path("out/raid_room")
    out.mkdir(parents=True,exist_ok=True)
    scene = room()
    scene.save(out / "room.png")
    preview(scene,2).save(out / "preview.png")
    loop = [preview(encounter(room(i) if i else scene, i),2) for i in range(8)]
    loop[0].save(out / "encounter.png")
    loop[0].save(out / "idle.png", save_all=True, append_images=loop[1:],
                 duration=raid_boss.TIMING["idle"], loop=0)
    layout = dict(name="Meridian Vault", size=SIZE, floor=ARENA,
                  boss_origin=BOSS, knight_origins=list(formation()))
    (out / "room.json").write_text(json.dumps(layout,indent=2)+"\n")


if __name__ == "__main__":
    render()
