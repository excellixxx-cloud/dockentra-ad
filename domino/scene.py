"""«Dominoes» — a problem-first ad for Dockentra, in Blender (Cycles, CPU).
    python3.13 scene.py OUT_DIR WIDTH SAMPLES first:last[:step] | f1,f2,...
24 fps, 96 BPM (one beat = 15 frames).
  0–195    six slabs land one by one, each a client's problem and each bigger than the last
  195–285  the first one tips; contact physics carries it down the row towards a small shop
  285      a green Dockentra slab comes up through the floor and catches the last one
  345–405  it pushes the row upright again; 405–480 every problem turns into its answer
  510–565  the answers sink away, the camera settles on the logo → 2D end card
pose(f) is baked to linear keys, so any frame renders on its own."""
import bpy, math, sys, os, json, time
from mathutils import Vector
OUT, WIDTH, SPP, FR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); A = HERE + "/assets/"; B = json.load(open(HERE + "/blocks.json")); N = len(B)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection
cl = lambda x: max(0.0, min(1.0, x)); lerp = lambda a, b, k: a + (b - a) * k; seg = lambda f, a, d: (f - a) / d
def io(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)
def out(x): x = cl(x); return 1 - (1 - x) ** 3
def back(x, s=1.4): x = cl(x) - 1; return x * x * ((s + 1) * x + s) + 1
def srgb(h): return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) + (1,)

# ---------------------------------------------------------------- the row and its physics
LAND = [-20, 45, 75, 105, 135, 165]
for b in B: b["t"] = .085 * b["h"] + .08
y = 0
for i, b in enumerate(B):
    b["y"] = y                                                             # pivot: the far bottom edge
    if i < N - 1: y += .40 * b["h"] + .12 + B[i + 1]["t"]
CATCH = math.radians(21); HS = 2.7; YS = B[-1]["y"] + HS * math.tan(CATCH) + .02      # the green slab's front face
YSHOP = YS + .55 + 1.25
def contact(i, th):
    """largest lean of slab i that still rests on slab i+1 leaning by th"""
    b, c = B[i], B[i + 1]; bx, bz = c["y"] - c["t"] * math.cos(th), c["t"] * math.sin(th); nx, nz = -math.cos(th), math.sin(th)
    lo, hi = 0.0, math.pi / 2
    for _ in range(40):
        m = (lo + hi) / 2
        d = (b["y"] + b["h"] * math.sin(m) - bx) * nx + (b["h"] * math.cos(m) - bz) * nz
        lo, hi = (m, hi) if d >= 0 else (lo, m)
    return lo
def simulate(g, w0=.5, dt=1 / 480):
    th = [0.0] * N; j, w, t, log = 0, w0, 0, []
    while th[-1] < CATCH and t < 20:
        w += g / B[j]["h"] * (math.sin(th[j]) + .02) * dt; th[j] += w * dt
        if j < N - 1 and th[j] >= contact(j, 0): j += 1; w *= .62; hits.append(t)
        for i in range(j - 1, -1, -1): th[i] = contact(i, th[i + 1])
        if int(t / dt) % 5 == 0: log.append(list(th))
        t += dt
    log.append(list(th)); return t, log
lo, hi = .5, 60
for _ in range(22):                                                        # pick gravity so that the catch falls on frame 285
    hits = []; m = math.sqrt(lo * hi); T_, LOG = simulate(m); lo, hi = (m, hi) if T_ > 90 / 24 else (lo, m)
HITS = [round(195 + h * 24, 1) for h in hits]; print("TIMING", "g %.2f" % m, "hits", HITS, "catch", round(195 + T_ * 24, 1))
json.dump({"land": LAND[1:], "hits": HITS}, open(HERE + "/timing.json", "w"))
def lean(f):
    if f <= 195: return [0.0] * N
    if f < 285: x = (f - 195) / 24 * 96; i = min(int(x), len(LOG) - 2); k = min(x - i, 1); return [lerp(a, b, k) for a, b in zip(LOG[i], LOG[i + 1])]
    e = f - 285; last = CATCH - .035 * math.exp(-e / 5) * math.sin(e * .7) if f < 345 else CATCH * (1 - back(seg(f, 345, 34), .5))
    th = [0.0] * N; th[-1] = max(last, -.01)
    for i in range(N - 2, -1, -1): th[i] = contact(i, max(th[i + 1], 0)) * (1 - io(seg(f, 368 - i * 2, 16)))
    return th

# ---------------------------------------------------------------- materials
def mat(name, color, rough=.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color); b.inputs["Roughness"].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
    return m
def tex(nt, file):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(A + file); t.extension = "EXTEND"; t.interpolation = "Cubic"; return t
def image_mat(name, file, rough=.5, emit=0):
    m = mat(name, "#FFFFFF", rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = tex(nt, file); nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if emit: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m
def turning(name, i, face):
    """problem → answer: a front climbs the slab, with a thin mint edge"""
    b = B[i]; m = mat(name, "#101317", .42); nt = m.node_tree; L = nt.links; p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])
    def M(op, a, c):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for k, v in enumerate((a, c)):
            if hasattr(v, "is_output"): L.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n.outputs[0]
    v = nt.nodes.new("ShaderNodeValue"); v.name = "turn"
    s = M("ADD", M("MULTIPLY", sx.outputs[2], .86 / b["h"]), M("ADD", M("MULTIPLY", sx.outputs[0], .14 / b["w"]), .07))
    d = M("SUBTRACT", v.outputs[0], s); on = M("GREATER_THAN", d, 0.0); edge = M("MULTIPLY", on, M("LESS_THAN", d, .05 / b["h"] ** .5))
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(on, mx.inputs["Factor"])
    a_, b_ = [q for q in mx.inputs if q.name in "AB" and q.type == "RGBA"]
    if face: L.new(tex(nt, f"pain{i}.png").outputs[0], a_); L.new(tex(nt, f"answer{i}.png").outputs[0], b_)
    else: a_.default_value = srgb("#101317"); b_.default_value = srgb("#0F5F4A" if i < N - 1 else "#FFFFFF")
    L.new([q for q in mx.outputs if q.type == "RGBA"][0], p.inputs["Base Color"]); p.inputs["Emission Color"].default_value = srgb("#4FDCA9"); L.new(M("MULTIPLY", edge, 3.0), p.inputs["Emission Strength"])
    return m, v.outputs[0]
SET = mat("set", "#E6EBE8", .7); GREEN = mat("green", "#0F5F4A", .38); WALLW = mat("wall", "#F5F3EC", .6); MINT = mat("mint", "#4FDCA9", .5); INK = mat("ink", "#101317", .4)
WARM = mat("warm", "#FFFFFF", .5); w_ = WARM.node_tree.nodes["Principled BSDF"]; w_.inputs["Emission Color"].default_value = srgb("#FFC879"); w_.inputs["Emission Strength"].default_value = 2.2

# ---------------------------------------------------------------- geometry
def obj(name, v, f, m, parent=None, smooth=False, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    if uv:
        l = me.uv_layers.new(name="UVMap")
        for lp in me.loops: l.data[lp.index].uv = uv(v[lp.vertex_index])
    o = bpy.data.objects.new(name, me); COL.objects.link(o); me.materials.append(m); o.parent = parent
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def box(name, x0, x1, y0, y1, z0, z1, m, parent=None, bev=.02):
    v = [(x, y_, z) for z in (z0, z1) for x, y_ in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    o = obj(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, parent)
    if bev: d = o.modifiers.new("b", "BEVEL"); d.width = bev; d.segments = 3
    return o
def face(name, w, h, y_, m, parent, z0=0, flip=False, inset=.03):
    a, c = w / 2 - inset, inset; v = [(-a, y_, z0 + c), (a, y_, z0 + c), (a, y_, z0 + h - c), (-a, y_, z0 + h - c)]
    return obj(name, v, [(3, 2, 1, 0) if flip else (0, 1, 2, 3)], m, parent, uv=lambda p: ((-p[0] if flip else p[0]) / w + .5, (p[2] - z0) / h))
n_ = 96; prof = [(0, 0), (20, 0)] + [(20 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in [math.pi / 2 * i / 16 for i in range(1, 17)]] + [(26, 40)]
v = [(r * math.cos(2 * math.pi * j / n_), 4 + r * math.sin(2 * math.pi * j / n_), z) for r, z in prof for j in range(n_)]
obj("stage", v, [(i * n_ + j, i * n_ + (j + 1) % n_, (i + 1) * n_ + (j + 1) % n_, (i + 1) * n_ + j) for i in range(len(prof) - 1) for j in range(n_)], SET, smooth=True)
SL, TURN = [], []
for i, b in enumerate(B):
    r = bpy.data.objects.new(f"slab{i}", None); COL.objects.link(r)
    mb, vb = turning(f"body{i}", i, False); mf, vf = turning(f"face{i}", i, True)
    box(f"b{i}", -b["w"] / 2, b["w"] / 2, -b["t"], 0, 0, b["h"], mb, r, bev=.025); face(f"f{i}", b["w"], b["h"], -b["t"] - .002, mf, r)
    if i == N - 1: face("fb", b["w"], b["h"], .002, image_mat("painback", "pain5.png", .42), r, flip=True)
    SL.append(r); TURN.append((vb, vf))
CATCHER = bpy.data.objects.new("catcher", None); COL.objects.link(CATCHER)
box("c", -1.35, 1.35, 0, .55, 0, HS, GREEN, CATCHER, bev=.04); face("cf", 2.7, 2.7, .552, image_mat("slab", "slab.png", .4), CATCHER, flip=True, inset=.06)
SHOP = bpy.data.objects.new("shop", None); COL.objects.link(SHOP); SHOP.location = (.75, YSHOP, 0)      # its front looks at +y
W, D, H = 1.15, .8, .92
box("s1", -W / 2, W / 2, -D / 2, D / 2, 0, H, WALLW, SHOP, .012); box("s2", -W / 2 - .04, W / 2 + .04, -D / 2 - .04, D / 2 + .04, H, H + .07, INK, SHOP, .01)
face("sign", .98, .245, D / 2 + .006, image_mat("sign", "sign.png", .5, .25), SHOP, z0=H - .27, flip=True, inset=0)
box("win", -.50, .10, D / 2 - .01, D / 2 + .008, .16, .50, WARM, SHOP, 0); box("door", .20, .46, D / 2 - .01, D / 2 + .01, 0, .50, GREEN, SHOP, .006); box("dw", .25, .41, D / 2, D / 2 + .014, .20, .44, WARM, SHOP, 0)
for x in (-.50, -.2, .10): box("mu", x - .012, x + .012, D / 2, D / 2 + .02, .15, .51, INK, SHOP, 0)
for k in range(9):
    x0 = -W / 2 + k * W / 9; x1 = x0 + W / 9; yy = D / 2
    obj("aw", [(x0, yy, .66), (x1, yy, .66), (x1, yy + .26, .54), (x0, yy + .26, .54), (x1, yy + .26, .49), (x0, yy + .26, .49)], [(0, 3, 2, 1), (3, 5, 4, 2)], MINT if k % 2 == 0 else WALLW, SHOP)

# ---------------------------------------------------------------- light: cold and low for the problems, bright after the catch
def area(name, size, color):
    l = bpy.data.lights.new(name, "AREA"); l.color = srgb(color)[:3]; l.size = size; o = bpy.data.objects.new(name, l); COL.objects.link(o); return o
KEY, RIM, FILL = area("key", 5, "#FFF4E6"), area("rim", 4, "#DDEBFF"), area("fill", 9, "#EAF6F1")
WLD = bpy.data.worlds.new("w"); S.world = WLD; WLD.use_nodes = True; BGN = WLD.node_tree.nodes["Background"].inputs; BGN[0].default_value = srgb("#DCE6E2")
def aim(o, loc, tgt): o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- camera: (frame, position, target, half-width tangent)
CD = bpy.data.cameras.new("cam"); CAM = bpy.data.objects.new("cam", CD); COL.objects.link(CAM); S.camera = CAM; CD.sensor_fit = "HORIZONTAL"; CD.sensor_width = 36; CD.clip_end = 200
G = B[-1]; ENDW = 3.1; ZC = G["h"] - .06 - ENDW * 16 / 9 / 2; YF = G["y"] - G["t"]; ENDT = .15
FRONT = ((-.55, -11.8, 5.6), (0, 3.4, 2.62), .156)
K = [(0, (-1.5, -7.2, 1.35), (0, 0, .78), .150), (45, (-1.2, -7.6, 1.8), (0, .2, .95), .150), (105, (-1.0, -9.4, 3.4), (0, 1.4, 1.6), .150), (165, FRONT[0], FRONT[1], .156), (195, (-.2, -11.7, 5.5), (0, 3.4, 2.6), .156),
     (222, (5.0, -8.6, 4.0), (0, 2.4, 1.8), .21), (248, (10.8, .4, 2.9), (0, 4.6, 2.2), .33), (268, (9.0, 11.6, 1.7), (.2, 8.2, 2.5), .40), (285, (3.3, YSHOP + 6.9, .8), (.1, YS, 2.35), .36), (345, (2.5, YSHOP + 6.5, .85), (.1, YS, 2.25), .36),
     (375, (10.6, 4.0, 3.4), (0, 4.6, 2.4), .36), (405, (.9, -11.9, 5.7), FRONT[1], .156), (510, (-.5, -11.6, 5.5), (0, 3.5, 2.62), .156), (565, (0, YF - ENDW / 2 / ENDT, ZC), (0, YF, ZC), ENDT), (580, (0, YF - ENDW / 2 / ENDT, ZC), (0, YF, ZC), ENDT)]
def cam(f):
    i = max(j for j in range(len(K) - 1) if K[j][0] <= f); a, b = K[i], K[i + 1]; d = b[0] - a[0]; t = (f - a[0]) / d
    vec = lambda k: Vector(k[1]).to_tuple() + tuple(k[2]) + (k[3],); A_, B_ = vec(a), vec(b)
    if a[0] in (285, 405, 510, 565): e = io(t) if a[0] == 510 else t * t * (3 - 2 * t); return [lerp(p, q, e) for p, q in zip(A_, B_)]
    P, Q = vec(K[max(i - 1, 0)]), vec(K[i + 2]); dp, dq = b[0] - K[max(i - 1, 0)][0], K[i + 2][0] - a[0]; r = []
    for p, q, u, w in zip(A_, B_, P, Q):
        va = 0 if a[0] in (0, 345) else (q - u) / dp * d; vb = 0 if b[0] in (285, 405) else (w - p) / dq * d
        r.append(p * (2 * t ** 3 - 3 * t * t + 1) + va * (t ** 3 - 2 * t * t + t) + q * (3 * t * t - 2 * t ** 3) + vb * (t ** 3 - t * t))
    return r
TURNS = [405, 420, 435, 450, 465, 482]; SINK = [508 + i * 3 for i in range(N - 1)]
def pose(f):
    th = lean(f)
    for i, b in enumerate(B):
        k = cl(seg(f, LAND[i] - 9, 9)); z = 9.5 * (1 - k * k) + (.05 * b["h"] ** .5 * abs(math.sin((f - LAND[i]) * .8)) * math.exp(-(f - LAND[i]) / 2.2) if f >= LAND[i] else 0)
        if i < N - 1: z -= (b["h"] + .3) * io(seg(f, SINK[i], 22))
        SL[i].location = (0, b["y"], z); SL[i].rotation_euler = (-th[i], 0, 0)
        for s in TURN[i]: s.default_value = 1.35 * io(seg(f, TURNS[i] - 4, 20)) - .02
    CATCHER.location = (0, YS, -HS - .1 + (HS + .1) * back(seg(f, 276, 9), .8)) if f < 480 else (0, YS, -(HS + .1) * io(seg(f, 480, 20)))
    b = io(seg(f, 290, 50)) * .35 + io(seg(f, 385, 40)) * .65; dim = io(seg(f, 30, 165)) * (1 - io(seg(f, 285, 40)))
    cy = cam(f)[4]
    aim(KEY, (-7, cy - 5, 11), (0, cy + 1, 1.5)); KEY.data.energy = lerp(1900, 2350, b) * (1 - .22 * dim)
    aim(RIM, (8, cy + 8, 7), (0, cy, 2)); RIM.data.energy = 1100
    aim(FILL, (3, cy + (9 if 262 < f < 372 else -13), 8), (0, cy, 2)); FILL.data.energy = lerp(500, 1300, b) if not 262 < f < 372 else 1300
    BGN[1].default_value = lerp(.66, .84, b) - .10 * dim
    c = cam(f); q = sum(math.exp(-(f - l) / 2.5) * math.cos((f - l) * 2.1) * a for l, a in [(LAND[i], .012 + .012 * i) for i in range(1, N)] + [(285, .16)] if f >= l)
    CAM.location = (c[0], c[1], c[2] + q); CAM.rotation_euler = (Vector((c[3], c[4], c[5] + q * .4)) - Vector(CAM.location)).to_track_quat("-Z", "Y").to_euler(); CD.lens = 18 / c[6]

for o in SHOP.children: o.hide_render = False
MOV = SL + [CATCHER, CAM, KEY, RIM, FILL]
if ":" in FR: p = [int(x) for x in FR.split(":")]; want = list(range(p[0], p[1] + 1, p[2] if len(p) > 2 else 1))
else: want = [int(x) for x in FR.split(",")]
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
for f in sorted({g for f in want for g in (f - 1, f, f + 1)}):
    pose(max(f, 0))
    for o in MOV: o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    for o in (KEY, RIM, FILL): o.data.keyframe_insert("energy", frame=f)
    CD.keyframe_insert("lens", frame=f); BGN[1].keyframe_insert("default_value", frame=f)
    for pr in TURN:
        for s in pr: s.keyframe_insert("default_value", frame=f)
S.render.engine = "CYCLES"; C = S.cycles; C.device = "CPU"; C.samples = SPP; C.use_adaptive_sampling = False; C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.denoising_input_passes = "RGB_ALBEDO_NORMAL"
C.max_bounces = 3; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transmission_bounces = 0; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 3
S.render.use_persistent_data = True; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .4
S.render.resolution_x = WIDTH; S.render.resolution_y = WIDTH * 16 // 9; S.render.fps = 24
S.view_settings.view_transform = "Khronos PBR Neutral"; S.render.image_settings.file_format = "PNG"; S.render.image_settings.compression = 30
os.makedirs(OUT, exist_ok=True)
for f in want:
    p = f"{OUT}/f{f:04d}.png"
    if os.path.exists(p) and os.environ.get("SKIP"): continue
    for o in SHOP.children: o.hide_render = f < 205 or f > 372      # the shop is a reveal, not a set dressing
    t = time.time(); S.frame_set(f); S.render.filepath = p; bpy.ops.render.render(write_still=True); print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
