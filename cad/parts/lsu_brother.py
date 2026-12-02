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
ESTIMADO (não aparece no manual): largura (300 mm com orelhas), posição das orelhas e
furos, polígono de 6 faces Ø~22, posição do diodo em X. CONFERIR NA PEÇA.

Frame de saída (já inclinado 5°, como na impressora):
    origem = boca da janela, no centro da varredura (X = 0);
    X = varredura, Y = para o fundo da LSU, Z = para cima; o feixe sai em -Z.
Frame da carcaça (usado só aqui): mesmo X, y ao longo da tampa a partir da boca, z
perpendicular à tampa (0 = boca). Saída = carcaça girada +5° em X (fundo sobe).
"""
import math

import FreeCAD as App
import Part

from ._util import placed, poly_face

V = App.Vector

TILT = 5.0                       # ° (frente para baixo)
Z0 = 47.3                        # tampa -> boca da janela, medido perpendicular à tampa

# perfil da carcaça no corte (y, z_tampa): z_tampa = 0 na tampa, negativo para baixo
PROFILE = [
    (-48.6, 0.0),      # tampa, frente
    (123.8, 0.0),      # tampa, fundo
    (126.2, -10.4),    # quina do fundo
    (114.3, -20.0),    # fundo, embaixo
    (10.0, -47.3),     # piso subindo para o fundo (passa pela boca)
    (-18.5, -49.0),    # quina mais baixa (frente da janela)
    (-31.8, -36.2),    # degrau da frente
    (-31.8, -20.2),
    (-48.8, -20.2),
]

BR = dict(
    width=280.0,                  # corpo (X) — ESTIMADO
    wall=2.5, lid_t=0.6,
    tab_w=10.0, tab_l=14.0, tab_t=3.0, tab_z=-20.0,  # orelhas: plano paralelo à tampa
    tabs_y=(-40.0, 40.0, 105.0),  # 3 por ponta — ESTIMADO
    poly=(2.1, -7.3), poly_r=11.0, poly_h=2.5, poly_n=6,
    rotor_r=15.0, motor_pcb=(-22.0, 26.0, -10.0),
    lens1=(59.3, -9.4), lens2=(68.7, -19.3),
    back_mirror=(108.0, -10.8), final_mirror=None,     # final: calculado p/ o feixe passar na boca
    window=(-1.0, -43.3),
    focus=18.2,                   # boca da janela -> plano focal (ao longo do feixe)
    scan_full=216.0,              # A4: dimensiona lentes/espelhos
    # conjunto do diodo 405 nm (substitui o bloco LD + lente CO de 780 nm) — posição ESTIMADA:
    # feixe paralelo a X, no plano do polígono, deslocado ld_off em Y do centro dele
    # (Fig. 2-24, vista de cima: o feixe bate na face, não no centro). Fica na ponta +X,
    # fora da largura do leque que desce do espelho traseiro ao final (por baixo do diodo),
    # para o pedestal poder ir até o piso -- e é onde o chicote do LD original sai (Fig. 4-22).
    ld_x=97.5,                    # face da frente da fenda (x): fundo do módulo a 3,5 mm da parede +X
    ld_ped_x0=106.0,              # pedestal começa aqui (espelho final termina em ~102)
    ld_off=6.0,                   # y do feixe - y do polígono
    lid_clear=1.0,                # folga mínima até a tampa
    ld=dict(
        mod_d=12.0, mod_l=30.0,       # módulo comercial Ø12 x 30 (latão), lente rosqueada na frente
        lens_d=9.0, lens_l=4.0,       # célula da lente (M9 x 0,5)
        can_d=5.6, can_l=3.5,         # diodo TO-18 prensado no fundo do módulo
        nose=6.0,                     # sela além da lente (protege a lente, segura a fenda)
        sad_w=22.0, sad_below=12.0, sad_above=4.0,   # sela de alumínio (dissipador)
        car_t=4.0, car_w=36.0, car_over=2.0,        # carro impresso (pontos de ajuste)
        gap=3.0,                      # molas entre o carro e o pedestal (curso de ajuste)
        pt_y=14.5, pt_in=4.0,         # 3 pontos: y = ±pt_y, a pt_in das pontas
        slit_t=0.5, slit_w=1.0, slit_h=5.0,          # fenda trocável (largura em Y, altura em Z)
    ),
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
    d = dict(BR, **(d or {}))
    W, wl = d["width"], d["wall"]
    out = []
    c5, s5 = _cs(TILT)
    beam_dir_h = V(0, -s5, -c5)                        # feixe final no frame da carcaça

    # ---------- caminho óptico (frame da carcaça) ----------
    p_poly = _h(0, *d["poly"])
    p_bm = _h(0, *d["back_mirror"])
    p_exit = _h(0, 0.0, -Z0)
    p_fm = p_exit - beam_dir_h * 14.0 if d["final_mirror"] is None else _h(0, *d["final_mirror"])
    p_focus = p_exit + beam_dir_h * d["focus"]

    # ---------- carcaça: bandeja aberta em cima + tampa ----------
    outer = _yz_prism(PROFILE, -W / 2, W / 2)
    inner_f = poly_face([(0, y, z + Z0) for y, z in PROFILE]).makeOffset2D(-wl)
    inner = inner_f.extrude(V(W - 2 * wl, 0, 0))
    inner.translate(V(-W / 2 + wl, 0, 0))
    ys = [p[0] for p in PROFILE]
    top_cut = Part.makeBox(W - 2 * wl, max(ys) - min(ys) - 2 * wl, wl, V(-W / 2 + wl, min(ys) + wl, Z0 - wl))
    tray = outer.cut(inner).cut(top_cut)
    # janela: rasgo no piso sob o espelho final
    win_w = d["scan_full"] + 14
    slot = Part.makeBox(win_w, 7.0, 12.0, V(-win_w / 2, -3.5, -4.0))
    tray = tray.cut(slot)
    # orelhas (3 por ponta), plano paralelo à tampa, furo Ø3,4 (Taptite M3)
    tz = d["tab_z"] + Z0
    holes = []
    for sx in (-1, 1):
        for ty in d["tabs_y"]:
            x0 = sx * W / 2 if sx > 0 else -W / 2 - d["tab_l"]
            tab = Part.makeBox(d["tab_l"], d["tab_w"], d["tab_t"], V(x0, ty - d["tab_w"] / 2, tz - d["tab_t"]))
            hx = sx * (W / 2 + d["tab_l"] - 5.0)
            tab = tab.cut(Part.makeCylinder(1.7, d["tab_t"], V(hx, ty, tz - d["tab_t"])))
            tray = tray.fuse(tab)
            holes.append((hx, ty))
    out.append(("LSU_Housing", tray.removeSplitter(), "lsu_body", 0))
    lid = _yz_prism([(-48.6, 0.0), (123.8, 0.0), (123.8, d["lid_t"]), (-48.6, d["lid_t"])], -W / 2, W / 2)
    out.append(("LSU_Lid", lid, "steel", 75))
    out.append(("LSU_Window", Part.makeBox(win_w - 4, 6.0, 1.5, V(-(win_w - 4) / 2, -3.0, Z0 + d["window"][1] - 0.75)),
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

    # ---------- diodo 405 nm: módulo Ø12 + sela de alumínio + carro de ajuste ----------
    out += ld405(d, inner)
    k = d["ld"]
    y_a, z_a = py + d["ld_off"], pz + Z0
    # ponto onde o feixe bate na face do polígono (face entre os vértices 0° e 60°)
    a0, a1 = V(r, 0, 0), V(r * 0.5, r * math.sqrt(3) / 2, 0)
    t_hit = d["ld_off"] / a1.y
    x_hit = a0.x + (a1.x - a0.x) * t_hit
    ld = V(d["ld_x"], y_a, z_a)
    p_hit = V(x_hit, y_a, z_a)

    # ---------- lentes e espelhos ----------
    path1 = (p_bm - p_poly).Length
    path2 = (p_fm - p_bm).Length
    path_tot = path1 + path2 + (p_exit - p_fm).Length + d["focus"]

    def span(path):                                     # largura útil do leque A4 + folga
        return d["scan_full"] * path / path_tot + 16.0

    def dir_(a, b):
        v = b - a
        v.normalize()
        return v

    d1, d2 = dir_(p_poly, p_bm), dir_(p_bm, p_fm)
    for nm, (ly, lz), dirv, t, h in (("LSU_Lens1", d["lens1"], d1, 7.0, 8.0),
                                     ("LSU_Lens2", d["lens2"], d2, 5.0, 10.0)):
        c = _h(0, ly, lz)
        out.append((nm, _plate(c, (dirv.y, dirv.z), span((c - p_poly).Length if nm == "LSU_Lens1"
                                                         else path1 + (c - p_bm).Length), t, h), "glass", 40))
    n_bm = d2 - d1
    out.append(("LSU_BackMirror", _plate(p_bm, (n_bm.y, n_bm.z), span(path1), 2.0, 8.0), "mirror", 0))
    n_fm = beam_dir_h - d2
    out.append(("LSU_FinalMirror", _plate(p_fm, (n_fm.y, n_fm.z), span(path1 + path2), 2.0, 9.0), "mirror", 0))

    # ---------- flat cables (ponta +X: motor do polígono e LD) ----------
    for i, zc in enumerate((-14.0, -24.0)):
        out.append((f"LSU_FlatCable_{i + 1}", Part.makeBox(40.0, 16.0, 0.3, V(W / 2, 20.0 + 22 * i, zc + Z0)),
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
    fan(ld, p_hit, 0.5, 0.5, "Beam_LD", V(0, 1, 0))
    fan(p_poly, p_bm, 0.01, hw(path1), "Beam_Fan_1")
    fan(p_bm, p_fm, hw(path1), hw(path1 + path2), "Beam_Fan_2")

    # ---------- inclina 5° (como na impressora) ----------
    out = [(nm, _tilt(sh), ck, tr) for nm, sh, ck, tr in out]
    tz_out = lambda y: to_out(y, d["tab_z"] - d["tab_t"]).z   # noqa: E731
    info = dict(
        exit=V(0, 0, 0),
        focus=d["focus"],                       # boca -> foco, na vertical
        final_mirror=_tilt(Part.Vertex(p_fm)).Point,
        hw_final=hw(path1 + path2),             # meia-largura do leque usado no espelho final
        tab_holes=[(hx, to_out(ty, d["tab_z"] - d["tab_t"]).y, tz_out(ty)) for hx, ty in holes],   # (x, y, z do fundo da orelha)
        tab_size=(d["tab_l"], d["tab_w"], d["tab_t"]),
        tilt=TILT, width=W,
    )
    return out, info


def ld405(d, inner):
    """Conjunto do diodo 405 nm, no frame da carcaça (antes da inclinação de 5°).

    Eixo do feixe paralelo a X (sentido -X, para o polígono), em y = poly_y + ld_off e na
    altura do polígono, que fica só ~7 mm abaixo da tampa. Por isso o dissipador não pode
    abraçar o módulo por cima: é uma SELA de alumínio que envolve o módulo por baixo e
    pelos lados até sad_above acima do eixo, com um parafuso sem cabeça M3 (ponta de
    nylon) de lado, que trava o módulo e deixa girá-lo no eixo.

    Ajustes:
      - colimação: girar a lente rosqueada do módulo;
      - rotação do feixe elíptico: soltar o sem-cabeça e girar o módulo;
      - mira (altura e inclinação do feixe na face do polígono): 3 M3 com molas entre o
        carro e o pedestal (2 atrás, 1 na frente);
      - mira em XY e posição: furos oblongos do pedestal no piso da LSU;
      - largura do feixe: fenda de chapa 0,5 mm, trocável, na frente da sela.
    """
    k = d["ld"]
    py, pz = d["poly"]
    ya, za = py + d["ld_off"], pz + Z0
    x0 = d["ld_x"]                                            # frente da fenda
    R = k["mod_d"] / 2
    if za + k["sad_above"] + d["lid_clear"] > Z0:
        raise ValueError("sela do diodo bate na tampa: reduza sad_above")
    lid_top = Z0 - d["lid_clear"]                             # teto útil sob a tampa
    xs0 = x0 + k["slit_t"]                                    # frente da sela
    sad_l = k["nose"] + k["mod_l"]
    xs1 = xs0 + sad_l                                         # fundo da sela = fundo do módulo
    out = []

    # fenda: chapa na frente da sela, do fundo da sela até o teto útil
    zb = za - k["sad_below"]
    slit = Part.makeBox(k["slit_t"], k["sad_w"], lid_top - zb, V(x0, ya - k["sad_w"] / 2, zb))
    slit = slit.cut(Part.makeBox(k["slit_t"], k["slit_w"], k["slit_h"], V(x0, ya - k["slit_w"] / 2, za - k["slit_h"] / 2)))
    for sy_ in (-1, 1):
        slit = slit.cut(Part.makeCylinder(1.1, k["slit_t"], V(x0, ya + sy_ * 7.5, zb + 3.5), V(1, 0, 0)))
    out.append(("LSU_LD405_Slit", slit, "steel", 0))

    # sela de alumínio
    sad = Part.makeBox(sad_l, k["sad_w"], k["sad_below"] + k["sad_above"], V(xs0, ya - k["sad_w"] / 2, zb))
    sad = sad.cut(Part.makeCylinder(R, sad_l, V(xs0, ya, za), V(1, 0, 0)))
    sad = sad.cut(Part.makeCylinder(1.25, k["sad_w"] / 2, V(xs0 + k["nose"] + k["mod_l"] / 2, ya, za), V(0, 1, 0)))
    for sy_ in (-1, 1):                                      # M2 da fenda (frente), M3 do carro (baixo)
        sad = sad.cut(Part.makeCylinder(0.8, 5.0, V(xs0, ya + sy_ * 7.5, zb + 3.5), V(1, 0, 0)))
        sad = sad.cut(Part.makeCylinder(1.25, 5.0, V(xs0 + sad_l / 2, ya + sy_ * 7.0, zb)))
    out.append(("LSU_LD405_Heatsink", sad.removeSplitter(), "alu", 0))

    # módulo: corpo + célula da lente na frente + bolso do diodo atrás
    xl = xs0 + k["nose"]
    lens = Part.makeCylinder(k["lens_d"] / 2, k["lens_l"], V(xl, ya, za), V(1, 0, 0))
    body = Part.makeCylinder(R, k["mod_l"] - k["lens_l"], V(xl + k["lens_l"], ya, za), V(1, 0, 0))
    body = body.cut(Part.makeCylinder(k["can_d"] / 2, k["can_l"], V(xs1 - k["can_l"], ya, za), V(1, 0, 0)))
    out.append(("LSU_LD405_Module", lens.fuse(body).removeSplitter(), "brass", 0))
    out.append(("LSU_Laser405", Part.makeCylinder(k["can_d"] / 2, k["can_l"], V(xs1 - k["can_l"], ya, za), V(1, 0, 0)),
                "steel", 0))

    # carro impresso sob a sela: 3 pontos de ajuste + 2 M3 para a sela
    cx0, cx1 = xs0 - k["car_over"], xs1 + k["car_over"]
    cz1 = zb
    cz0 = cz1 - k["car_t"]
    car = Part.makeBox(cx1 - cx0, k["car_w"], k["car_t"], V(cx0, ya - k["car_w"] / 2, cz0))
    qx0 = d["ld_ped_x0"]                                      # 3 pontos sobre o pedestal
    pts = [(qx0 + k["pt_in"], ya - k["pt_y"]), (cx1 - k["pt_in"], ya - k["pt_y"]), (cx1 - k["pt_in"], ya + k["pt_y"])]
    for px, pyy in pts:
        car = car.cut(Part.makeCylinder(1.7, k["car_t"], V(px, pyy, cz0)))
    for sy_ in (-1, 1):
        car = car.cut(Part.makeCylinder(1.7, k["car_t"], V(xs0 + sad_l / 2, ya + sy_ * 7.0, cz0)))
        car = car.cut(Part.makeCylinder(3.0, 2.0, V(xs0 + sad_l / 2, ya + sy_ * 7.0, cz0)))
    out.append(("LSU_LD405_Carriage_print", car.removeSplitter(), "print", 0))

    # pedestal impresso: do piso da LSU até gap abaixo do carro (segue o piso), só na ponta
    # +X; o carro e a sela avançam em balanço por cima do leque que desce ao espelho final
    pz1 = cz0 - k["gap"]
    qx0 = d["ld_ped_x0"]
    ped = Part.makeBox(cx1 - qx0, k["car_w"], pz1 + 10.0, V(qx0, ya - k["car_w"] / 2, -10.0))
    ped = ped.common(inner)
    for px, pyy in pts:                                       # insertos M3 dos 3 pontos
        ped = ped.cut(Part.makeCylinder(2.0, 6.0, V(px, pyy, pz1 - 6.0)))
    zf = ped.BoundBox.ZMin
    for sy_ in (-1, 1):                                       # 2 M3 no piso, furo oblongo + rebaixo
        cxm = (qx0 + cx1) / 2
        for dxs in (-2.0, 0.0, 2.0):
            ped = ped.cut(Part.makeCylinder(1.7, 60.0, V(cxm + dxs, ya + sy_ * 10.0, zf - 5.0)))
            ped = ped.cut(Part.makeCylinder(3.2, 60.0, V(cxm + dxs, ya + sy_ * 10.0, zf + 8.0)))
    out.append(("LSU_LD405_Pedestal_print", ped.removeSplitter(), "print", 0))
    return out


def bracket(sx, bottom_z, gap, d=None, x_clear=1.0, width=17.0, wall=7.0):
    """Berço impresso de uma ponta (sx = -1/+1), no frame de saída (antes de transladar).

    Topo paralelo às orelhas, `gap` abaixo delas (calços de foco); base plana em
    `bottom_z` (topo da chapa). Insertos M3 sob cada orelha (Ø4 x 6, perpendiculares à
    tampa) e furos Ø4 x 8 na base (inserto M3, parafuso vindo de baixo da chapa).
    Retorna (shape, [(x, y) dos furos da base]).
    """
    d = dict(BR, **(d or {}))
    W = d["width"]
    x0 = W / 2 + x_clear
    xa, xb_ = (x0, x0 + width) if sx > 0 else (-x0 - width, -x0)
    hx = sx * (W / 2 + d["tab_l"] - 5.0)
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
    W = d["width"]
    hx = sx * (W / 2 + d["tab_l"] - 5.0)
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
