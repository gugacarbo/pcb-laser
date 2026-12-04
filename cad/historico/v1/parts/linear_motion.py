"""Movimento linear: trilho MGN12, carro MGN12H, fuso T8, porca, acoplador, KP08."""
import math

import FreeCAD as App
import Part

V = App.Vector

MGN12 = dict(W=12.0, H=8.0, pitch=25.0, e=10.0, d=3.5, D=6.0, cb=4.5,
             carr_W=27.0, carr_L=45.4, carr_L1=32.4, carr_H=13.0, carr_H1=3.0,
             carr_B=20.0, carr_C=20.0)


def mgn12_rail(length):
    """Trilho MGN12 ao longo de +Y, centrado em X, base em z=0, y∈[0,length]."""
    m = MGN12
    w, h = m["W"], m["H"]
    sec = [(-w / 2, 0), (w / 2, 0), (w / 2, 4.2), (w / 2 - 1.0, 5.2), (w / 2, 6.2),
           (w / 2, h), (-w / 2, h), (-w / 2, 6.2), (-w / 2 + 1.0, 5.2), (-w / 2, 4.2)]
    f = Part.Face(Part.makePolygon([V(x, 0, z) for x, z in sec] + [V(sec[0][0], 0, sec[0][1])]))
    rail = f.extrude(V(0, length, 0))
    n = int((length - 2 * m["e"]) // m["pitch"]) + 1
    off = (length - (n - 1) * m["pitch"]) / 2
    holes = []
    for i in range(n):
        y = off + i * m["pitch"]
        holes.append(Part.makeCylinder(m["d"] / 2, h, V(0, y, 0)))
        holes.append(Part.makeCylinder(m["D"] / 2, m["cb"], V(0, y, h - m["cb"])))
    return rail.cut(Part.makeCompound(holes))


def mgn12h_carriage():
    """Carro MGN12H centrado na origem em X/Y; z=0 é a base do trilho.

    Retorna (corpo_metálico, tampas_e_vedações)."""
    m = MGN12
    W, L1, L, H, H1 = m["carr_W"], m["carr_L1"], m["carr_L"], m["carr_H"], m["carr_H1"]
    chan_w, chan_h = m["W"] + 0.8, m["H"] + 0.6 - H1
    body = Part.makeBox(W, L1, H - H1, V(-W / 2, -L1 / 2, H1))
    body = body.cut(Part.makeBox(chan_w, L1, chan_h, V(-chan_w / 2, -L1 / 2, H1)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(Part.makeCylinder(1.25, 3.5, V(sx * m["carr_B"] / 2, sy * m["carr_C"] / 2, H - 3.5)))
    cap_l = (L - L1) / 2
    caps = []
    for sy in (-1, 1):
        y0 = L1 / 2 if sy > 0 else -L1 / 2 - cap_l
        c = Part.makeBox(W - 1.0, cap_l, H - H1 - 1.0, V(-(W - 1.0) / 2, y0, H1 + 0.5))
        c = c.cut(Part.makeBox(chan_w, cap_l, chan_h, V(-chan_w / 2, y0, H1)))
        caps.append(c)
    nipple = Part.makeCylinder(1.5, 3.0, V(0, L / 2, H - 2.5), V(0, 1, 0))
    return body, Part.makeCompound(caps + [nipple])


# ---------------------------------------------------------------- varão + LM8UU + SK8
LM8UU = dict(d=8.0, D=15.0, L=24.0, groove_w=1.1, groove_pitch=17.5, groove_d=14.3)
SK8 = dict(d=8.0, h=20.0, W=42.0, H=32.8, T=14.0, base_t=6.0, tower_w=22.0, bolt=32.0, bolt_d=5.5)


def smooth_rod(length, d=8.0):
    """Varão retificado ao longo de +Y, eixo em x=z=0, y∈[0,length]."""
    return Part.makeCylinder(d / 2, length, V(0, 0, 0), V(0, 1, 0))


def lm8uu():
    """Rolamento linear LM8UU (Ø8×Ø15×24) ao longo de Y, centrado na origem."""
    m = LM8UU
    L = m["L"]
    b = Part.makeCylinder(m["D"] / 2, L, V(0, -L / 2, 0), V(0, 1, 0))
    for sgn in (-1, 1):   # canais dos anéis de retenção
        y = sgn * m["groove_pitch"] / 2 - m["groove_w"] / 2
        g = Part.makeCylinder(m["D"] / 2, m["groove_w"], V(0, y, 0), V(0, 1, 0)).cut(
            Part.makeCylinder(m["groove_d"] / 2, m["groove_w"], V(0, y, 0), V(0, 1, 0)))
        b = b.cut(g)
    return b.cut(Part.makeCylinder(m["d"] / 2, L, V(0, -L / 2, 0), V(0, 1, 0)))


def sk8():
    """Suporte de varão SK8. Base em z=0, centrado em X/Y, furo do varão ao
    longo de Y na altura h=20. Base 42×14×6, furos M5 a 32 mm."""
    s = SK8
    T, W = s["T"], s["W"]
    base = Part.makeBox(W, T, s["base_t"], V(-W / 2, -T / 2, 0))
    tw = s["tower_w"]
    tower = Part.makeBox(tw, T, s["H"] - tw / 2, V(-tw / 2, -T / 2, 0))
    cap = Part.makeCylinder(tw / 2, T, V(0, -T / 2, s["H"] - tw / 2), V(0, 1, 0))
    body = base.fuse(tower).fuse(cap).removeSplitter()
    body = body.cut(Part.makeCylinder(s["d"] / 2, T, V(0, -T / 2, s["h"]), V(0, 1, 0)))
    body = body.cut(Part.makeBox(1.0, T, s["H"] - s["h"], V(-0.5, -T / 2, s["h"])))   # fenda de aperto
    body = body.cut(Part.makeCylinder(1.75, tw, V(-tw / 2, 0, s["h"] + 7), V(1, 0, 0)))  # parafuso de aperto M3
    for sx in (-1, 1):
        body = body.cut(Part.makeCylinder(s["bolt_d"] / 2, s["base_t"], V(sx * s["bolt"] / 2, 0, 0)))
    return body


def lm8uu_block_print(height_below, height_above, length=30.0, width=26.0, holes_y=(0.0,)):
    """Bloco impresso que segura um LM8UU (eixo ao longo de Y, centro na origem).
    Vai de z=-height_below até z=height_above (topo encosta na mesa)."""
    blk = Part.makeBox(width, length, height_below + height_above,
                       V(-width / 2, -length / 2, -height_below))
    blk = blk.cut(Part.makeCylinder(LM8UU["D"] / 2, length, V(0, -length / 2, 0), V(0, 1, 0)))
    # rasgo inferior para o varão passar com folga
    blk = blk.cut(Part.makeBox(LM8UU["d"] + 3, length, height_below, V(-(LM8UU["d"] + 3) / 2, -length / 2, -height_below)))
    for hy in holes_y:   # furos M3 para fixar na mesa (um par por posição)
        for sx in (-1, 1):
            blk = blk.cut(Part.makeCylinder(1.6, height_above, V(sx * 9.5, hy, 0)))
    return blk


TR8 = dict(d=8.0, pitch=2.0)   # perfil Tr (ISO 2904): flanco 30°


def _tr_dims(d, pitch):
    """Dimensões do perfil trapezoidal ISO 2904 (folga ac = 0,25 para P ≤ 5)."""
    ac = 0.25
    h3 = 0.5 * pitch + ac               # profundidade do filete
    d3 = d - 2 * h3                     # diâmetro do núcleo
    crest = 0.366 * pitch               # largura da crista
    root = crest + 2 * h3 * math.tan(math.radians(15))
    return d3, crest, root


_THREAD_CACHE = {}


def _thread_turn(d, pitch, lead, starts):
    """Um passo de hélice (altura = lead) com todos os filetes, eixo +Z, z∈[~0,lead]."""
    key = (d, pitch, lead, starts)
    if key in _THREAD_CACHE:
        return _THREAD_CACHE[key]
    d3, crest, root = _tr_dims(d, pitch)
    r_in = d3 / 2 - 0.15                # entra um pouco no núcleo (fusão visual)
    r_out = d / 2
    prof = Part.makePolygon([V(r_in, 0, -root / 2), V(r_out, 0, -crest / 2),
                             V(r_out, 0, crest / 2), V(r_in, 0, root / 2), V(r_in, 0, -root / 2)])
    helix = Part.makeHelix(lead, lead, r_in)
    turn = Part.Wire(helix).makePipeShell([prof], True, True)
    solids = []
    for k in range(starts):
        s = turn.copy()
        s.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 * k / starts)
        s.translate(V(0, 0, pitch * k))      # entradas defasadas de um passo
        solids.append(s)
    _THREAD_CACHE[key] = solids
    return solids


def t8_screw(length, pitch=2.0, starts=1, threaded=True):
    """Fuso trapezoidal Tr8 ao longo de +Y, eixo em x=z=0, y∈[0,length].

    pitch: passo entre filetes; starts: nº de entradas (avanço = pitch·starts).
    Tr8×2 → pitch=2, starts=1 · Tr8×8 (impressora 3D) → pitch=2, starts=4.
    Retorna (núcleo, filetes) — filetes é um compound de voltas de hélice.
    """
    d = TR8["d"]
    if not threaded:
        return Part.makeCylinder(d / 2, length, V(0, 0, 0), V(0, 1, 0)), Part.makeCompound([])
    d3, _, root = _tr_dims(d, pitch)
    lead = pitch * starts
    core = Part.makeCylinder(d3 / 2, length)
    base = _thread_turn(d, pitch, lead, starts)
    clip = Part.makeCylinder(d / 2 + 0.1, length)
    turns = []
    z = -lead
    while z < length:
        for s in base:
            c = s.copy()
            c.translate(V(0, 0, z))
            bb = c.BoundBox
            if bb.ZMax <= 0 or bb.ZMin >= length:
                continue
            if bb.ZMin < 0 or bb.ZMax > length:
                c = c.common(clip)
            turns.append(c)
        z += lead
    threads = Part.makeCompound(turns)
    for s in (core, threads):
        s.rotate(V(0, 0, 0), V(1, 0, 0), -90)   # Z -> Y
    return core, threads


def t8_flange_nut():
    """Porca de flange T8 (latão): flange Ø22×3,5 em y∈[-3,5,0], corpo Ø10,2 até y=11,5."""
    fl = Part.makeCylinder(11.0, 3.5, V(0, -3.5, 0), V(0, 1, 0))
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        fl = fl.cut(Part.makeCylinder(1.75, 3.5, V(8 * math.cos(ang), -3.5, 8 * math.sin(ang)), V(0, 1, 0)))
    body = Part.makeCylinder(5.1, 11.5, V(0, 0, 0), V(0, 1, 0))
    nut = fl.fuse(body)
    return nut.cut(Part.makeCylinder(4.0, 15.0, V(0, -3.5, 0), V(0, 1, 0)))


def coupler_5x8(length=25.0, d=19.0):
    """Acoplador 5→8 ao longo de +Y, y∈[0,length]."""
    c = Part.makeCylinder(d / 2, length, V(0, 0, 0), V(0, 1, 0))
    for y in (length * 0.35, length * 0.55):
        groove = Part.makeCylinder(d / 2, 1.2, V(0, y, 0), V(0, 1, 0)).cut(
            Part.makeCylinder(d / 2 - 2.0, 1.2, V(0, y, 0), V(0, 1, 0)))
        c = c.cut(groove)
    return c


def kp08():
    """Mancal KP08 (furo 8, altura de centro 15). Eixo ao longo de Y, centro do
    furo em (0,0,0); base em z=-15. Comprimento 55 em X, espessura 13 em Y.

    Retorna (carcaça, rolamento)."""
    base = Part.makeBox(55, 13, 6, V(-27.5, -6.5, -15))
    hub = Part.makeCylinder(14, 13, V(0, -6.5, 0), V(0, 1, 0))
    hub = hub.common(Part.makeBox(30, 13, 30, V(-15, -6.5, -15)))
    web = Part.makeBox(30, 13, 15, V(-15, -6.5, -15))
    housing = base.fuse(hub).fuse(web).removeSplitter()
    for sx in (-1, 1):
        housing = housing.cut(Part.makeCylinder(2.5, 6, V(sx * 21, 0, -15)))
    housing = housing.cut(Part.makeCylinder(11, 13, V(0, -6.5, 0), V(0, 1, 0)))
    brg = Part.makeCylinder(11, 13, V(0, -6.5, 0), V(0, 1, 0)).cut(
        Part.makeCylinder(4, 13, V(0, -6.5, 0), V(0, 1, 0)))
    return housing, brg
