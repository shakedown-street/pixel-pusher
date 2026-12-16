"""Play the Meridian Vault duel with 'uv run duel'."""
from array import array
from math import ceil, sin, tau

import pygame as pg

from . import knight, raid_boss, raid_room
from .duel import DASH_CD, HEALTH, REACH, SWING, Duel
from .raid_room import ARENA, BOSS, CX, SIZE

GOLD, WHITE, CYAN = "#ffcf6a", "#fff7df", "#61ffed"
RED, INK, DIM = "#ff5269", "#100e24", "#bcb7d5"
LABELS = {"slam": "SUNDER   /   Leave the red circle",
          "shelter": "ECLIPSE   /   Enter the blue ward",
          "rifts": "RIFTS   /   Escape the red ground"}


def surface(image):
    return pg.image.frombytes(image.tobytes(), image.size, "RGBA").convert_alpha()


def oval(zone):
    x, y, w, h = zone
    return pg.Rect(x-w, y-h, w*2+1, h*2+1)


def sounds():
    if not pg.mixer.get_init():
        return {}
    rate, _, channels = pg.mixer.get_init()
    effects = {}
    for name, start, end, duration in [
        ("hit", 680, 180, .12), ("miss", 205, 90, .08),
        ("dash", 220, 720, .13), ("heal", 490, 980, .35),
        ("warn", 155, 330, .42), ("blast", 115, 29, .48),
        ("won", 330, 990, 1), ("lost", 190, 40, 1)
    ]:
        samples = array("h")
        for i in range(int(rate*duration)):
            t = i/rate
            wave = tau*t*(start+(end-start)*t/(2*duration))
            sample = int(4800*(1-t/duration)**2*(sin(wave)+.32*sin(2*wave)))
            samples.extend([sample]*channels)
        effects[name] = pg.mixer.Sound(buffer=samples)
    return effects


class View:
    def __init__(self):
        self.canvas = pg.Surface(SIZE)
        self.rooms = [surface(raid_room.room(i)).convert() for i in range(8)]
        self.boss = {name: [surface(raid_boss.frame(name,i)) for i in range(8)]
                     for name in raid_boss.TIMING}
        self.knight = {}
        for name in knight.TIMING:
            frames = [surface(knight.frame(name,i)) for i in range(6)]
            self.knight[name,1] = frames
            self.knight[name,-1] = [pg.transform.flip(f,True,False) for f in frames]
        self.fonts = {size: pg.font.Font(None,size) for size in (15,17,20,26,36)}
        self.mask = pg.Surface(SIZE, pg.SRCALPHA)
        pg.draw.polygon(self.mask, "white", ARENA)
        self.fx = pg.Surface(SIZE, pg.SRCALPHA)

    def text(self, text, x, y, size=17, color=WHITE):
        label = self.fonts[size].render(text, False, color)
        self.canvas.blit(label, label.get_rect(center=(x,y)))

    def panel(self, rect, border="#91604e"):
        pg.draw.rect(self.canvas, INK, rect, border_radius=4)
        pg.draw.rect(self.canvas, border, rect, 1, border_radius=4)

    def meter(self, x, y, w, percent, color):
        pg.draw.rect(self.canvas, "#392b49", (x,y,w,6))
        pg.draw.rect(self.canvas, color, (x,y,round(w*percent),6))

    def ground(self, game):
        c = game.cast
        color = GOLD if game.in_range else "#e69b50"
        pg.draw.ellipse(self.canvas,color,oval(REACH),2)
        if not c:
            return
        layer = self.fx
        layer.fill((0,0,0,0))
        safe = c.kind == "shelter"
        progress = min(1, c.age/c.duration)
        alpha = int(72+progress*52) if progress < 1 else max(0, int(215-550*(c.age-c.duration)))
        danger = (255, 32, 66, alpha)
        if safe:
            layer.fill(danger)
        for zone in c.zones:
            rect = oval(zone)
            pg.draw.ellipse(layer, (0,190,255,105) if safe else danger, rect)
            pg.draw.ellipse(layer, CYAN if safe else RED, rect, 3)
            inner = rect.scale_by(max(.01,progress))
            pg.draw.ellipse(layer, WHITE, inner, 1)
        layer.blit(self.mask,(0,0),special_flags=pg.BLEND_RGBA_MULT)
        self.canvas.blit(layer,(0,0))
        if safe:
            x,y,_,_ = c.zones[0]
            self.panel((x-24,y-10,48,19), CYAN)
            self.text("SAFE",x,y,15,CYAN)

    def vesper(self, game):
        c = game.cast
        name, i = "idle", int(game.time/.15)%8
        if game.state == "won":
            name, i = "defeat", min(7,int(game.end_time/.14))
        elif c:
            name = "eclipse" if c.kind == "shelter" else "slam"
            impact = 5 if name == "eclipse" else 4
            if c.age < c.duration:
                i = int(impact*c.age/c.duration)
            else:
                i = min(7, impact+int((8-impact)*(c.age-c.duration)/.45))
        frame = self.boss[name][i]
        if game.hit > .06:
            frame = frame.copy()
            frame.fill((90,70,50),special_flags=pg.BLEND_RGB_ADD)
        self.canvas.blit(frame, (BOSS[0]-raid_boss.CENTER, BOSS[1]-raid_boss.FLOOR))

    def player(self, g):
        x, y = round(g.x), round(g.y)
        if g.dash:
            action, i = "guard", 2
        elif g.swing:
            action, i = "slash", int(6*(1-g.swing/SWING))
        elif g.moving:
            action, i = "run", int(g.time*12)%6
        else:
            action, i = "idle", int(g.time*6)%6
        sprite = self.knight[action,g.facing][i]
        origin = 21 if g.facing == 1 else 26
        if g.dash:
            ghost = sprite.copy()
            ghost.set_alpha(94)
            for j in (30,18,8):
                self.canvas.blit(ghost,(x-origin-g.velocity[0]*j,y-41-g.velocity[1]*j))
        if g.hurt or g.heal or g.dash:
            sprite = sprite.copy()
            tint = (165,0,0) if g.hurt else (0,120,110)
            sprite.fill(tint,special_flags=pg.BLEND_RGB_ADD)
        pg.draw.ellipse(self.canvas, INK, (x-15,y-3,30,6))
        pg.draw.ellipse(self.canvas, CYAN if g.dash else GOLD, (x-15,y-3,30,6),1)
        self.canvas.blit(sprite,(x-origin,y-41))
        pg.draw.polygon(self.canvas,GOLD,[(x-4,y-46),(x+4,y-46),(x,y-42)])
        if g.hit:
            a = (x+12*g.facing, y-16)
            b = (CX, BOSS[1]-33)
            pg.draw.line(self.canvas,GOLD,a,b,3)
            pg.draw.line(self.canvas,WHITE,a,b)
            for w,h in [(2,12),(10,2)]:
                pg.draw.ellipse(self.canvas,WHITE,(b[0]-w,b[1]-h,2*w,2*h))

    def hud(self, g):
        self.panel((10,9,169,41))
        self.text(f"KNIGHT     {g.hp} / 100",94,23,17,GOLD)
        self.meter(22,34,145,g.hp/100,CYAN)
        self.panel((226,9,316,41))
        phase = "II" if g.phase_two else "I"
        self.text(f"VESPER   /   THE HOLLOW SUN     {phase}     {ceil(100*g.boss/HEALTH)}%",
                  CX,23,17,WHITE)
        self.meter(238,34,292,g.boss/HEALTH,RED)
        self.panel((589,9,169,41))
        self.text(f"SHIFT   Dash      E   Flask x{g.flasks}",673,23,15,GOLD)
        self.meter(601,34,145,1-g.cooldown/DASH_CD,CYAN)
        c = g.cast
        if c:
            self.panel((247,58,274,34),RED)
            self.text(LABELS[c.kind],CX,71,17)
            self.meter(258,81,252,min(1,c.age/c.duration),GOLD)
        hint = "SPACE   Strike" if g.in_range else "Move inside the gold ring to strike"
        self.panel((CX-118,408,236,21))
        self.text(hint,CX,419,15,GOLD)

    def draw(self, g):
        self.canvas.blit(self.rooms[int(g.time/.15)%8],(0,0))
        self.ground(g)
        self.vesper(g)
        self.player(g)
        if g.state == "fight":
            self.hud(g)
            if g.hurt:
                pg.draw.rect(self.canvas,RED,(0,0,*SIZE),4)
        elif g.state == "ready":
            self.panel((160,289,448,127),GOLD)
            self.text("THE MERIDIAN VAULT",CX,310,36,GOLD)
            self.text("Defeat Vesper, the Hollow Sun",CX,334,20)
            self.text("WASD   Move      SPACE   Strike      SHIFT   Dash      E   Heal",CX,357)
            self.text("Fight inside the gold ring. Dash through attacks to evade.",CX,375,15,DIM)
            self.text("ENTER   /   Begin duel",CX,399,20,CYAN)
        elif g.state == "paused" or g.end_time >= (1.1 if g.state == "won" else .35):
            title = {"paused":"PAUSED", "won":"VESPER FALLS", "lost":"YOU FELL"}[g.state]
            self.panel((212,293,344,105),GOLD)
            self.text(title,CX,317,36,GOLD)
            self.text(f"{g.time:.1f}s     /     {g.hp} HP     /     {g.flasks} flasks left",CX,345)
            hint = "ESC   Resume     R   Restart     Q   Quit" if g.state == "paused" else "R   Retry      Q   Quit"
            self.text(hint,CX,376,17,CYAN)
        return self.canvas


def command(g, key):
    if key == pg.K_r and g.state in ("lost","won","paused"):
        g = Duel()
        g.state = "fight"
    elif key == pg.K_RETURN and g.state == "ready":
        g.state = "fight"
    elif key in (pg.K_ESCAPE,pg.K_p) and g.state in ("fight","paused"):
        g.state = "paused" if g.state == "fight" else "fight"
    return g


def main():
    pg.mixer.pre_init(44100,-16,1,512)
    pg.init()
    try:
        pg.display.set_caption("Meridian Vault  /  Vesper, the Hollow Sun")
        desktop = pg.display.get_desktop_sizes()[0]
        scale = 2 if desktop[0] >= 1536 and desktop[1] >= 930 else 1
        window = pg.display.set_mode(tuple(n*scale for n in SIZE), pg.RESIZABLE)
        view, audio, g = View(), sounds(), Duel()
        clock = pg.time.Clock()
        while True:
            dt = min(clock.tick(60)/1000,.06)
            dash = drink = strike = False
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                if event.type == pg.WINDOWFOCUSLOST and g.state == "fight":
                    g.state = "paused"
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_q and g.state != "fight":
                        return
                    g = command(g,event.key)
                    dash |= event.key in (pg.K_LSHIFT,pg.K_RSHIFT)
                    drink |= event.key == pg.K_e
                    strike |= event.key == pg.K_SPACE
            keys = pg.key.get_pressed()
            dx = (keys[pg.K_d] or keys[pg.K_RIGHT]) - (keys[pg.K_a] or keys[pg.K_LEFT])
            dy = (keys[pg.K_s] or keys[pg.K_DOWN]) - (keys[pg.K_w] or keys[pg.K_UP])
            steps = max(1,ceil(dt*60))
            for i in range(steps):
                cues = g.step(dt/steps,(dx,dy),strike or keys[pg.K_SPACE],
                              dash and i == 0,drink and i == 0)
                for cue in cues:
                    if cue in audio:
                        audio[cue].play()
            frame = view.draw(g)
            dest = frame.get_rect().fit(window.get_rect())
            window.fill(INK)
            window.blit(pg.transform.scale(frame,dest.size),dest)
            pg.display.flip()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
