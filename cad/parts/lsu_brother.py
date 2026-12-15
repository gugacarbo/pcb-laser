"""Unidade laser Brother LU7176001 (MFC-8890DW; mesma família de HL-5340D/5350DN/5370DW,
DCP-8080DN/8085DN, MFC-8480DN/8690DW).

Fonte: Service Manual MFC-8890DW e família (SM-FAX105), Fig. 2-24 (corte do caminho
óptico, p. 65 do PDF), Fig. 4-22 e 5-164 (remoção), tabela de torque. O corte foi
medido na figura (escala pelo cilindro OPC Ø30 -> ~5,2 px/mm, erro de ~±15%).

Do manual (certo):
    - 1 feixe, 1 polígono (motor com flat cable próprio), 770-810 nm, 5 mW, classe 3B.
    - caminho dobrado: diodo + lente CO (fenda) -> polígono (perto da frente)
      -> lente 1 -> espelho do fundo -> lente 2 -> espelho final (frente, embaixo)
      -> janela -> cilindro.
    - a carcaça fica inclinada ~5° na impressora (frente para baixo) e o feixe sai na
      vertical.
    - presa por 6 parafusos Taptite cup S M3x6 (0,7 N·m); 2 flat cables (motor do
      polígono e LD) saindo pela ponta do lado da placa principal.
Medido na figura (±15%): perfil em YZ, posições do polígono, lentes, espelhos, janela e
foco (~18 mm abaixo da boca da janela).
ESTIMADO (não aparece no manual): posição das orelhas e furos originais, polígono de
6 faces Ø~22. CONFERIR NA PEÇA.
A carcaça original da Brother foi substituída por uma caixa impressa compacta
(LSU_Case_print + LSU_Lid_print, parede de 3 mm): as distâncias ópticas no plano YZ
(polígono, lentes, espelhos, janela/foco e piso) são as mesmas, mas a largura foi
dimensionada para os 150 mm úteis (scan_full) e é assimétrica (x_left/x_right) porque
o conjunto do LD405 ocupa o lado +X. O conjunto do diodo 405 nm fica em parts/ld405.py.

Frame de saída (já inclinado 5°, como na impressora):
    origem = boca da janela, no centro da varredura (X = 0);
    X = varredura, Y = para o fundo da LSU, Z = para cima; o feixe sai em -Z.
Frame da carcaça (usado só aqui): mesmo X, y ao longo da tampa a partir da boca, z
perpendicular à tampa (0 = boca). Saída = carcaça girada +5° em X (fundo sobe).
"""
import math

import FreeCAD as App
import Part

from . import ld405
from ._util import placed, poly_face

V = App.Vector

TILT = 5.0                       # ° (frente para baixo)
Z0 = 47.3                        # tampa -> boca da janela, medido perpendicular à tampa

# perfil da caixa no corte (y, z_tampa): z_tampa = 0 no rim da bandeja, negativo para baixo.
# Frente e fundo aparados em relação à carcaça Brother (-48,8..126,2 -> -31,8..118); do piso
# (10,-47,3) para trás o perfil é o original (inclinado da janela, foco, fundo sob o berço).
PROFILE = [
    (-27.0, 0.0),      # rim, frente
    (116.0, 0.0),      # rim, fundo
    (118.0, -10.4),    # quina do fundo
    (114.3, -20.0),    # fundo, embaixo
    (10.0, -47.3),     # piso subindo para o fundo (passa pela boca)
    (-18.5, -49.0),    # quina mais baixa (frente da janela)
    (-27.0, -36.2),    # frente
]

BR = dict(
    x_left=-89.0, x_right=99.0,   # caixa impressa assimétrica (X); parede interna em -86/+96
    width=188.0,                  # x_right - x_left (compatibilidade)
    wall=3.0, lid_t=3.0,          # parede da bandeja e espessura da tampa plana impressa
    tab_w=12.0, tab_l=13.0, tab_t=3.0, tab_z=-20.0,  # orelhas: furo a 8 mm da parede (coluna Ø12 livre, folga de 2)
    tabs_y=(-38.0, 38.0, 100.0),  # 3 por ponta; a da frente vai por um braço na parede lateral (caixa aparada na frente)
    lid_screws_x=(-80.0, -55.0, 88.0), lid_screw_y=(-20.0, 109.0),  # 6× M3 da tampa (bossas no rim)
    fold_x=51.0, fold_slit_y=30.0,  # LD compacto integrado à base + espelho frontal 45° (ld405.parts_folded)
    poly=(2.1, -7.3), poly_r=11.0, poly_h=2.5, poly_n=6,
    rotor_r=15.0, motor_pcb=(-22.0, 26.0, -10.0),
    # posições da configuração compacta do simulador (build/percurso-laser.html, lock=0):
    # espelho do fundo aproximado 40 mm do polígono, lente 2 recuada ao longo do feixe;
    # as normais calculadas pelas direções já reproduzem os tilts do simulador (só a lente 2 pede -5,7°)
    lens1=(48.61, -8.87), lens2=(23.34, -29.31), l2_tilt=-5.7,
    back_mirror=(68.02, -9.48), final_mirror=(2.25, -38.25),
    fm_shift=0.0,                 # espelho final deslizado isto ao longo do feixe que chega (+ = para o fundo); ver optica()
    window=(-1.0, -43.3), window_w=140.0,   # largura do rasgo/vidro (só o feixe de 150 mm útil)
    focus=18.2,                   # boca da janela -> plano focal (ao longo do feixe), com o espelho final da Brother
    scan_full=150.0,              # caixa compacta dimensionada para os 150 mm úteis (não o A4 todo)
)


def _cs(deg):
    a = math.radians(deg)
    return math.cos(a), math.sin(a)


def to_out(y, z_lid):
    """(y, z da tampa) -> vetor no frame de saída (sem o X)."""
    c, s = _cs(TILT)
    zz = z_lid + Z0
    return V(0, y * c - zz * s, y * s + zz * c)


def _h(x, y, z_lid):
    return V(x, y, z_lid + Z0)


def _tilt(shape):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), TILT)
    return s


FM_REF = 14.0                    # espelho final da Brother: 14 mm acima da boca, ao longo do feixe de saída


def optica(d=None):
    """Caminho óptico no plano YZ com o espelho final deslizado `fm_shift` ao longo do feixe que chega.

    As lentes f-θ fixam o comprimento espelho do fundo -> plano focal; os espelhos só dobram o
    caminho. A referência é a Brother: espelho final FM_REF acima da boca (y = 0 na carcaça) e foco
    `focus` abaixo dela. Deslizar o espelho troca comprimento entre o trecho que chega e o que sai:
    + (para o fundo) afasta o foco da carcaça e leva a boca para trás. A boca é onde o feixe cruza
    o plano da boca de referência (paralelo à tampa). Só matemática (sem FreeCAD).

    Retorna, no frame da carcaça (y, z_tampa): `final_mirror`, `exit_y`, `focus` (boca -> foco); e no
    frame de saída (inclinado, origem na boca de referência): `beam_y` (y do feixe vertical) e
    `drop` (origem -> plano focal, para baixo).
    """
    d = dict(BR, **(d or {}))
    c5, s5 = _cs(TILT)
    by, bz = d["back_mirror"]
    fy0, fz0 = FM_REF * s5, FM_REF * c5 - Z0             # espelho de referência (boca em (0, -Z0))
    lin0 = math.hypot(fy0 - by, fz0 - bz)
    uy, uz = (fy0 - by) / lin0, (fz0 - bz) / lin0
    length = lin0 + FM_REF + d["focus"]                  # espelho do fundo -> plano focal (fixo)
    if d["final_mirror"] is None:
        fy, fz = fy0 - uy * d["fm_shift"], fz0 - uz * d["fm_shift"]
    else:
        fy, fz = d["final_mirror"]
    t = (fz + Z0) / c5                                   # espelho -> plano da boca, ao longo do feixe
    ey = fy - s5 * t
    focus = length - math.hypot(fy - by, fz - bz) - t
    return dict(final_mirror=(fy, fz), exit_y=ey, focus=focus, beam_y=ey * c5, drop=focus - ey * s5)


def _yz_prism(pts, x0, x1):
    f = poly_face([(x0, y, z + Z0) for y, z in pts])
    return f.extrude(V(x1 - x0, 0, 0))


def _plate(center, normal_yz, w, t, h):
    """Placa (espelho/lente) larga em X, espessura t ao longo da normal (no plano YZ)."""
    n = V(0, normal_yz[0], normal_yz[1])
    n.normalize()
    a = V(1, 0, 0)
    c = a.cross(n)
    box = Part.makeBox(w, t, h, V(-w / 2, -t / 2, -h / 2))
    return placed(box, center, a, n, c)


def brother_parts(scan_len, d=None):
    """[(nome, shape, cor, transparência)] no frame de saída + dict de informações."""
    d = dict(BR, **ld405.LD, **(d or {}))
    xl, xr = d["x_left"], d["x_right"]
    W, wl = xr - xl, d["wall"]
    out = []
    c5, s5 = _cs(TILT)
    beam_dir_h = V(0, -s5, -c5)                        # feixe final no frame da carcaça

    # ---------- caminho óptico (frame da carcaça) ----------
    p_poly = _h(0, *d["poly"])
    p_bm = _h(0, *d["back_mirror"])
    opt = optica(d)
    ey = opt["exit_y"]
    p_exit = _h(0, ey, -Z0)
    p_fm = _h(0, *opt["final_mirror"])

    # ---------- caixa impressa: bandeja aberta em cima + tampa plana ----------
    outer = _yz_prism(PROFILE, xl, xr)
    inner_f = poly_face([(0, y, z + Z0) for y, z in PROFILE]).makeOffset2D(-wl)
    inner = inner_f.extrude(V(W - 2 * wl, 0, 0))
    inner.translate(V(xl + wl, 0, 0))
    ys = [p[0] for p in PROFILE]
    top_cut = Part.makeBox(W - 2 * wl, max(ys) - min(ys) - 2 * wl, wl, V(xl + wl, min(ys) + wl, Z0 - wl))
    tray = outer.cut(inner).cut(top_cut)
    # bossas dos 6 M3 da tampa: nascem das paredes da frente/fundo, 10 mm abaixo do rim,
    # furo Ø4,0 para inserto heat-set (a tampa senta no rim em z_tampa = 0)
    y_front, y_back = min(ys) + wl, max(ys) - wl       # faces internas no topo
    for hx in d["lid_screws_x"]:
        for hy, yface, sgn in ((d["lid_screw_y"][0], y_front, 1), (d["lid_screw_y"][1], y_back, -1)):
            y0, y1 = (yface - 1.0, hy + 4.5) if sgn > 0 else (hy - 4.5, yface + 1.0)
            boss = Part.makeBox(9.0, y1 - y0, 10.0, V(hx - 4.5, y0, Z0 - 10.0))
            tray = tray.fuse(boss).cut(Part.makeCylinder(2.0, 6.5, V(hx, hy, Z0 - 6.0)))
    # janela: rasgo no piso sob o espelho final (acompanha a boca quando o espelho desliza)
    win_w = d["window_w"]
    slot = Part.makeBox(win_w, 7.0, 12.0, V(-win_w / 2, ey - 3.5, -4.0))
    tray = tray.cut(slot)
    # orelhas (3 por ponta), plano paralelo à tampa, furo Ø3,4 (M3)
    tz = d["tab_z"] + Z0
    holes = []
    for sx in (-1, 1):
        for ty in d["tabs_y"]:
            x0 = xr if sx > 0 else xl - d["tab_l"]
            tab = Part.makeBox(d["tab_l"], d["tab_w"], d["tab_t"], V(x0, ty - d["tab_w"] / 2, tz - d["tab_t"]))
            hx = xr + d["tab_l"] - 5.0 if sx > 0 else xl - d["tab_l"] + 5.0
            tab = tab.cut(Part.makeCylinder(1.7, d["tab_t"], V(hx, ty, tz - d["tab_t"])))
            tray = tray.fuse(tab)
            if ty == d["tabs_y"][0]:      # braço da orelha da frente: corre por fora da parede lateral até a frente aparada
                ax0 = xr if sx > 0 else xl - 3.0
                arm = Part.makeBox(3.0, -18.0 - ty, d["tab_t"], V(ax0, ty, tz - d["tab_t"]))
                tray = tray.fuse(arm)
            holes.append((hx, ty))
    out.append(("LSU_Case_print", tray.removeSplitter(), "lsu_body", 0))
    # tampa plana impressa sobre o rim (z_tampa 0..lid_t), 6 furos Ø3,4 sobre as bossas
    lid = Part.makeBox(W, max(ys) - min(ys), d["lid_t"], V(xl, min(ys), Z0))
    lid_scr = []
    for hx in d["lid_screws_x"]:
        for hy in d["lid_screw_y"]:
            lid = lid.cut(Part.makeCylinder(1.7, d["lid_t"], V(hx, hy, Z0)))
            lid_scr.append(ld405._place(ld405.din912(8.0), V(hx, hy, Z0 + d["lid_t"]), -ld405.Z))
    out.append(("LSU_Lid_print", lid, "print", 75))
    out.append(("LSU_Lid_Screws", Part.makeCompound(lid_scr), "steel", 0))
    out.append(("LSU_Window", Part.makeBox(win_w - 4, 6.0, 1.5, V(-(win_w - 4) / 2, ey - 3.0, Z0 + d["window"][1] - 0.75)),
                "glass", 60))

    # ---------- polígono de 6 faces + motor ----------
    py, pz = d["poly"]
    r = d["poly_r"]
    hexa = poly_face([(r * math.cos(math.radians(60 * k)), py + r * math.sin(math.radians(60 * k)), pz + Z0)
                      for k in range(d["poly_n"])]).extrude(V(0, 0, d["poly_h"]))
    hexa.translate(V(0, 0, -d["poly_h"] / 2))
    out.append(("LSU_Polygon", hexa, "mirror", 0))
    m0, m1, mz = d["motor_pcb"]
    rotor_z0 = mz + Z0
    out.append(("LSU_PolygonMotor", Part.makeCylinder(d["rotor_r"], pz - d["poly_h"] / 2 - mz, V(0, py, rotor_z0)),
                "black", 0))
    out.append(("LSU_MotorPCB", Part.makeBox(70.0, m1 - m0, 1.6, V(-35.0, m0, rotor_z0 - 1.6)), "pcb", 0))

    # ---------- diodo 405 nm dobrado (parts/ld405.py): atrás, via espelho frontal ----------
    ld_out, ld_cuts = ld405.parts_folded(d, inner, Z0, tray)
    out += ld_out
    if ld_cuts:                                         # furos do diodo na caixa (piso e parede +X)
        out = [(nm, sh.cut(Part.makeCompound(ld_cuts)).removeSplitter() if nm == "LSU_Case_print" else sh, ck, tr)
               for nm, sh, ck, tr in out]
    ld, p_fold, p_hit = ld405.beam_folded(d, Z0)

    # ---------- lentes e espelhos ----------
    path1 = (p_bm - p_poly).Length
    path2 = (p_fm - p_bm).Length
    path_tot = path1 + path2 + (p_exit - p_fm).Length + opt["focus"]

    def span(path):                                     # largura útil do leque A4 + folga
        return d["scan_full"] * path / path_tot + 16.0

    def dir_(a, b):
        v = b - a
        v.normalize()
        return v

    def _rotYZ(v3, deg):
        a = math.radians(deg)
        return V(0, v3.y * math.cos(a) - v3.z * math.sin(a), v3.y * math.sin(a) + v3.z * math.cos(a))

    d1, d2 = dir_(p_poly, p_bm), dir_(p_bm, p_fm)
    for nm, (ly, lz), dirv0, t, h, tilt in (("LSU_Lens1", d["lens1"], d1, 7.0, 8.0, d.get("l1_tilt", 0.0)),
                                            ("LSU_Lens2", d["lens2"], d2, 5.0, 10.0, d.get("l2_tilt", 0.0))):
        dirv = _rotYZ(dirv0, tilt)
        c = _h(0, ly, lz)
        out.append((nm, _plate(c, (dirv.y, dirv.z), span((c - p_poly).Length if nm == "LSU_Lens1"
                                                         else path1 + (c - p_bm).Length), t, h), "glass", 40))
    n_bm = _rotYZ(d2 - d1, d.get("bm_tilt", 0.0))
    out.append(("LSU_BackMirror", _plate(p_bm, (n_bm.y, n_bm.z), span(path1), 2.0, 8.0), "mirror", 0))
    n_fm = _rotYZ(beam_dir_h - d2, d.get("fm_tilt", 0.0))
    out.append(("LSU_FinalMirror", _plate(p_fm, (n_fm.y, n_fm.z), span(path1 + path2), 2.0, 9.0), "mirror", 0))

    # ---------- flat cable do motor do polígono (ponta +X); o do LD original sai com o bloco
    # de 780 nm -- no lugar dele vai o cabo do driver 405 (ld405.py) ----------
    for i, zc in enumerate((-14.0,)):
        out.append((f"LSU_FlatCable_{i + 1}", Part.makeBox(40.0, 16.0, 0.3, V(xr, 8.0 + 22 * i, zc + Z0)),
                    "steel", 0))

    # ---------- feixe (só visual): leque da parte usada da linha ----------
    def fan_sh(a, b, wa, wb, t, ax=V(1, 0, 0)):        # ax: direção da largura (⊥ ao feixe)
        f = Part.Face(Part.makePolygon([a - ax * wa, a + ax * wa, b + ax * wb, b - ax * wb, a - ax * wa]))
        n = ax.cross(b - a)
        n.normalize()
        sh = f.extrude(n * t)
        sh.translate(n * (-t / 2))
        return sh

    def fan(a, b, wa, wb, nm, ax=V(1, 0, 0)):
        out.append((nm, fan_sh(a, b, wa, wb, 0.4, ax), "beam", 55))

    hw = lambda path: scan_len / 2 * path / path_tot   # noqa: E731
    fan(ld, p_fold, 0.5, 0.5, "Beam_LD", V(1, 0, 0))          # fenda -> espelho frontal (eixo -Y)
    fan(p_fold, p_hit, 0.5, 0.5, "Beam_LD2", V(0, 1, 0))      # espelho frontal -> face do polígono (eixo -X)
    fan(p_poly, p_bm, 0.01, hw(path1), "Beam_Fan_1")
    fan(p_bm, p_fm, hw(path1), hw(path1 + path2), "Beam_Fan_2")

    # ---------- inclina 5° (como na impressora) ----------
    out = [(nm, _tilt(sh), ck, tr) for nm, sh, ck, tr in out]
    tz_out = lambda y: to_out(y, d["tab_z"] - d["tab_t"]).z   # noqa: E731
    info = dict(
        exit=V(0, opt["beam_y"], opt["focus"] - opt["drop"]),   # boca real (frame de saída)
        focus=opt["focus"],                     # boca -> foco, na vertical
        drop=opt["drop"], beam_y=opt["beam_y"],  # origem -> plano focal; y do feixe
        final_mirror=_tilt(Part.Vertex(p_fm)).Point,
        hw_final=hw(path1 + path2),             # meia-largura do leque usado no espelho final
        tab_holes=[(hx, to_out(ty, d["tab_z"] - d["tab_t"]).y, tz_out(ty)) for hx, ty in holes],   # (x, y, z do fundo da orelha)
        tab_size=(d["tab_l"], d["tab_w"], d["tab_t"]),
        tilt=TILT, width=W,
    )
    return out, info


def bracket(sx, bottom_z, gap, d=None, x_clear=1.0, width=17.0, wall=7.0):
    """Berço impresso de uma ponta (sx = -1/+1), no frame de saída (antes de transladar).

    Topo paralelo às orelhas, `gap` abaixo delas (calços de foco); base plana em
    `bottom_z` (topo da chapa). Insertos M3 sob cada orelha (Ø4 x 6, perpendiculares à
    tampa) e furos Ø4 x 8 na base (inserto M3, parafuso vindo de baixo da chapa).
    Retorna (shape, [(x, y) dos furos da base]).
    """
    d = dict(BR, **(d or {}))
    x_end = d["x_right"] if sx > 0 else d["x_left"]
    x0 = x_end + sx * x_clear
    xa, xb_ = (x0, x0 + width) if sx > 0 else (x0 - width, x0)
    hx = x_end + sx * (d["tab_l"] - 5.0)
    zt = d["tab_z"] - d["tab_t"] - gap                     # topo (z da tampa)
    ty = d["tabs_y"]
    ya, yb = ty[0] - d["tab_w"] / 2 - 2, ty[-1] + d["tab_w"] / 2 + 2
    blk = _yz_prism([(ya, zt), (yb, zt), (yb, zt - 120.0), (ya, zt - 120.0)], xa, xb_)
    for t in ty:                                          # insertos sob as orelhas
        blk = blk.cut(Part.makeCylinder(2.0, 6.0, _h(hx, t, zt - 6.0)))
    blk = _tilt(blk)
    blk = blk.common(Part.makeBox(400, 400, 200, V(-200, -200, bottom_z)))
    base = []
    for t in ty:                                          # base: parafuso M3 por baixo
        y = to_out(t, zt).y
        blk = blk.cut(Part.makeCylinder(2.0, 8.0, V(hx, y, bottom_z)))
        base.append((hx, y))
    for t0, t1 in zip(ty[:-1], ty[1:]):                   # janelas entre as colunas
        a, b = t0 + d["tab_w"] / 2 + 4, t1 - d["tab_w"] / 2 - 4
        pa, pb = to_out(a, zt - wall), to_out(b, zt - wall)
        if min(pa.z, pb.z) - (bottom_z + wall) < 6:
            continue
        win = poly_face([(xa, pa.y, pa.z), (xa, pb.y, pb.z), (xa, pb.y, bottom_z + wall), (xa, pa.y, bottom_z + wall)])
        blk = blk.cut(win.extrude(V(xb_ - xa, 0, 0)))
    return blk.removeSplitter(), base


def standoffs(sx, bottom_z, gap, d=None, r=6.0, flange_r=9.0, flange_t=3.0):
    """Colunas impressas, uma sob cada orelha de uma ponta (sx = -1/+1), no frame de saída.

    Cilindro Ø2r no eixo do furo da orelha (perpendicular à tampa, 5° da vertical), topo
    `gap` abaixo da orelha (calços de foco), base plana em `bottom_z` com aba Ø2·flange_r
    para assentar. Inserto M3 em cima (Ø4 x 6, no eixo) e embaixo (Ø4 x 8, vertical).
    Retorna [(shape, (x, y) do furo da base)].
    """
    d = dict(BR, **(d or {}))
    x_end = d["x_right"] if sx > 0 else d["x_left"]
    hx = x_end + sx * (d["tab_l"] - 5.0)
    zt = d["tab_z"] - d["tab_t"] - gap                     # topo (z da tampa)
    clip = Part.makeBox(400, 400, 200, V(-200, -200, bottom_z))
    out = []
    for t in d["tabs_y"]:
        col = Part.makeCylinder(r, 120.0, _h(hx, t, zt - 120.0))
        col = col.cut(Part.makeCylinder(2.0, 6.0, _h(hx, t, zt - 6.0)))
        col = _tilt(col).common(clip)
        base = min(col.Faces, key=lambda f: f.CenterOfMass.z).CenterOfMass
        col = col.fuse(Part.makeCylinder(flange_r, flange_t, V(base.x, base.y, bottom_z)))
        col = col.cut(Part.makeCylinder(2.0, 8.0, V(base.x, base.y, bottom_z)))
        out.append((col.removeSplitter(), (base.x, base.y)))
    return out
