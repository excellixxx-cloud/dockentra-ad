"""Soundtrack for «Domino»: python3.13 domino/music.py -> domino/out/mix.wav (48 kHz, -14 LUFS, TP <= -1 dBTP)

96 BPM; one beat = 15 frames of the 24 fps film, so every event of the picture sits on the beat.
  beats 0–13    D minor: low piano, a ticking pulse, one deeper thud and one lower note for every problem that lands
  beats 13–19   the fall: wooden clacks from timing.json over a rising tremolo; the catch (frame 285) cuts it all off
  beats 23–27   G major opens while the slabs are pushed upright
  beats 27–38   D major groove; every answer rings one step higher; beat 38 resolves on the logo and rings out
Instruments and reverb come from sorok/music.py."""
import json, sys, tempfile, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / "sorok/music.py").read_text().split("# ================================================================== the score")[0]
src = src.replace("DUR = 20.0", "DUR = 645 / 24")
exec(compile(src, str(ROOT / "sorok/music.py"), "exec"), globals())
B = 0.625; F = lambda f: f / 24; T = json.loads((ROOT / "domino/timing.json").read_text())
CATCH = F(285); ANS = [405, 420, 435, 450, 465, 482]
pno, pads, strs, low, drm, sfx, imp = (stereo() for _ in range(7))
P = lambda m, at, v, ln=3.0, felt=0.5: put(pno, piano(m, v, ln, felt), at, 1.0, pan_of(m))
env = lambda n, tau, a=0.002: np.minimum(tt(n) / a, 1) * np.exp(-tt(n) / tau)

def thud(at, size, gain, dst):
    """a heavy slab meets the floor: pitch drop, body, a little grit"""
    n = int(1.1 * SR); t = tt(n); f = 95 - 48 * size
    x = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * np.exp(-t / 0.025))) / SR) * env(n, 0.13 + 0.2 * size)
    x += band(noise(n), 80, 700) * env(n, 0.035 + 0.02 * size) * 0.5 + band(noise(n), 1500, 5000) * env(n, 0.012) * 0.12
    put(dst, x.astype(np.float32), at, gain)
def clack(at, size, gain, dst=None):
    """slab against slab: two short damped modes plus the body of the bigger one"""
    n = int(0.5 * SR); t = tt(n); f = 620 - 380 * size
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, 0.05), (2.3, .5, 0.025), (4.1, .25, 0.012)))
    x += np.sin(2 * np.pi * (120 - 60 * size) * t) * np.exp(-t / 0.1) * 0.9 + band(noise(n), 900, 5000) * np.exp(-t / 0.01) * 0.5
    put(sfx if dst is None else dst, (x * np.minimum(t / 0.001, 1)).astype(np.float32), at, gain)
def whoosh(at, ln, lo, hi, gain, up=True, dst=None):
    n = int(ln * SR); k = (tt(n) / ln)[:]; k2 = k if up else 1 - k
    x = noise(n); y = band(x, lo, lo * 3) * (1 - k2) + band(x, hi / 3, hi) * k2
    e = np.sin(np.pi * k ** (1.6 if up else 0.7)) ** 1.5
    put(sfx if dst is None else dst, (y * e).astype(np.float32), at, gain)
def tick(at, gain, pan):
    n = int(0.06 * SR); put(drm, (band(noise(n), 5000, 12000) * env(n, 0.012)).astype(np.float32), at, gain, pan)
def kick(at, gain):
    n = int(0.4 * SR); t = tt(n)
    put(drm, (np.sin(2 * np.pi * np.cumsum(48 * (1 + 2.2 * np.exp(-t / 0.02))) / SR) * env(n, 0.12)).astype(np.float32), at, gain)
def clap(at, gain):
    n = int(0.25 * SR); x = sum(band(noise(n), 900, 4200) * np.exp(-np.maximum(tt(n) - d, 0) / 0.05) * (tt(n) >= d) for d in (0, .011, .022))
    put(drm, x.astype(np.float32), at, gain, 0.1)
def bell(m, at, gain):
    n = int(2.2 * SR); t = tt(n); f = mtof(m)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, .7), (2, .35, .4), (3, .12, .2), (5.4, .08, .06)))
    put(sfx, (x * np.minimum(t / .002, 1)).astype(np.float32), at, gain, pan_of(m))

# ---- problems pile up
for beat, nb, bass, pad in ((0, 4, 38, [50, 57, 62, 65]), (4, 4, 34, [50, 53, 58, 62]), (8, 4, 31, [50, 55, 58, 62]), (12, 7, 33, [49, 52, 57, 64])):
    P(bass, beat * B, .55, 4, .55); P(bass + 12, beat * B + .01, .35, 4, .55)
    put(low, sub(bass if bass > 32 else bass + 0, nb * B + .1, .1, .3), beat * B, .3)
    put(pads, sawpad(pad, nb * B + .6, 380 + 45 * beat, 520 + 90 * beat, .5, .6), beat * B, .32)
OST = {0: [62, 65, 69, 65], 4: [62, 65, 70, 65], 8: [62, 67, 70, 67], 12: [61, 64, 69, 64], 16: [61, 64, 70, 64]}
for e in range(38):                                        # restless eighths, a little louder with every problem
    P(OST[e // 8 * 4][e % 4], e * B / 2, .13 + .008 * e + .05 * (e % 4 == 0), 1.2, .7)
for q in range(76): tick(q * B / 4, .05 + .0016 * q if q % 2 == 0 else .025 + .0012 * q, .3 if q % 4 else -.3)
for i, f in enumerate(T["land"]):
    s = i / 4; whoosh(F(f) - .34, .36, 200, 1800, .12 + .05 * s); thud(F(f), s, .55 + .3 * s, sfx); P((50, 48, 46, 45, 43)[i], F(f), .5, 3, .35)
# ---- the fall
for i, f in enumerate(T["hits"]): clack(F(f), i / 4, .4 + .13 * i)
ln = CATCH - F(195); n = int(ln * SR); t = tt(n)
trem = sawpad([57, 61, 64, 70], ln, 600, 4200, .8, .03, .008, True) * (.6 + .4 * np.sin(2 * np.pi * (6 + 3 * t) * t))[:, None] * (t / ln)[:, None] ** 1.3
put(strs, trem.astype(np.float32), F(195), .75)
cut = np.ones(N, np.float32); c = int(CATCH * SR); cut[c:c + 700] = np.linspace(1, 0, 700); cut[c + 700:int(23 * B * SR) - 2400] = 0
# ---- the catch: one deep hit, its tail, silence
thud(CATCH, 1, 1.2, imp); clack(CATCH, 1, .7, imp)
for m, v in ((26, .8), (38, .7), (45, .45)): put(imp, piano(m, v, 3, .6), CATCH, .9)
# ---- the push back
R = 23 * B
for m, v in ((31, .5), (43, .5), (50, .35), (55, .35), (59, .3), (62, .3), (69, .3)): P(m, R + .02 * (m % 5), v, 4.5, .45)
put(pads, sawpad([55, 59, 62, 69], 4 * B + .5, 700, 3000, .8, .5), R, .42); put(low, sub(31, 4 * B, .1, .2), R, .32)
put(strs, sawpad([62, 67, 71], 4 * B, 900, 4200, 2.0, .06, .005, True, 1.0), R, .32)
for k, m in enumerate((62, 67, 69, 71, 74, 76, 78, 79)): P(m, R + k * B / 2, .2 + .03 * k, 2, .5)
whoosh(R + .4, 4 * B - .4, 200, 6000, .16)
for i in range(5): clack(F(384 - 2 * i), i / 4, .1 + .03 * i)                         # the row settles upright
# ---- the answers
for beat, nb, bass, pad in ((27, 2, 38, [57, 62, 66, 69]), (29, 2, 37, [57, 61, 64, 69]), (31, 2, 35, [57, 59, 62, 66]), (33, 3, 31, [55, 59, 62, 69]), (36, 2, 33, [57, 62, 64, 69])):
    t0 = beat * B; P(bass, t0, .6, 3, .45); P(bass + 12, t0 + .008, .45, 3, .45)
    put(pads, sawpad(pad, nb * B + .4, 1600, 3000, .06, .4), t0, .36)
    for e in range(nb * 2):
        put(low, sub(bass, B / 2 * .9, .01, .06), t0 + e * B / 2, .42)
        P(pad[1:][e % 3] + 12, t0 + e * B / 2, .34 if e % 2 == 0 else .24, 1.6, .4)
        for m in pad[1:]: P(m, t0 + e * B / 2 + B / 4 * (e % 2) * 0, .13, 1.0, .5)
for b in range(27, 37):
    kick(b * B, .75); tick(b * B + B / 2, .16, .25); tick(b * B + B / 4, .06, -.3); tick(b * B + B * 3 / 4, .06, -.3)
    if (b - 27) % 2: clap(b * B, .2)
for f, m in zip(ANS, (74, 76, 78, 81, 83, 86)): bell(m, F(f), .2); P(m, F(f), .5, 2.6, .3)
whoosh(F(500), F(45), 250, 2500, .14, up=False); whoosh(F(548), F(24), 400, 7000, .12)
# ---- the logo
E = 38 * B
for k, (m, v) in enumerate(((26, .7), (38, .65), (45, .5), (54, .4), (57, .4), (62, .42), (66, .4), (69, .38), (76, .36), (78, .3))): P(m, E + .012 * k, v, 3.1, .4)
put(low, sub(38, DUR - E, .02, 1.2), E, .42); kick(E, .8)
put(pads, sawpad([57, 62, 66, 69, 76], DUR - E, 3200, 1400, .05, 1.8), E, .42)
bell(90, E + B, .07); bell(86, E + .02, .12); bell(93, E + 2 * B, .05)

def loudness(x, r): return x * (r / np.sqrt((x[np.abs(x).max(1) > 1e-4] ** 2).mean()))
C = cut[:, None]
mix = (verb(pno * C, IR_HALL, .34) * .95 + verb(pads * C, IR_HALL, .3) * .5 + verb(strs * C, IR_HALL, .4) * .5 + low * C * .7
       + verb(drm * C, IR_ROOM, .18) * .55 + verb(sfx * C, IR_ROOM, .3) * .62 + verb(imp, IR_HALL, .3) * .95)
# tone: less sub, more presence, so it still speaks on a phone
mix = band(mix, 34, None); mix = mix - .4 * band(mix, 0, 65) + 1.5 * band(mix, 1500, None) + 1.2 * band(mix, 4500, None); mix /= np.percentile(np.abs(mix), 99.8)
mix = np.tanh(mix * .85) / np.tanh(.85 * 1.6); mix += .1 * band(mix, 8000, None)
fade = int(.5 * SR); mix[-fade:] *= (np.linspace(1, 0, fade) ** 1.5)[:, None]
OUT = ROOT / "domino/out"; OUT.mkdir(exist_ok=True)
with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
    with wave.open(tmp.name, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix / np.abs(mix).max() * .85, -1, 1) * 32767).astype("<i2").tobytes())
    loudnorm(tmp.name, OUT / "mix.wav", I=-14, TP=-1.0)
x = mix.mean(1); print("RMS dB per beat:", [round(float(20 * np.log10(np.sqrt((x[int(b * B * SR):int((b + 1) * B * SR)] ** 2).mean()) + 1e-6))) for b in range(43)])
