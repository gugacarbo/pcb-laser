"""Conjunto do diodo 405 nm (versão de montagem, com todas as peças) que substitui o bloco
LD + lente CO de 780 nm da LSU Brother LU7176001. Chamado por lsu_brother.brother_parts;
ver docs/design.md 6.5.1.

Eixo do feixe paralelo a X (sentido -X, para o polígono), em y = poly_y + ld_off e na
altura do polígono, que fica só ~7 mm abaixo da tampa. Por isso o dissipador não pode
abraçar o módulo por cima: é uma SELA de alumínio que envolve o módulo por baixo e pelos
lados até sad_above acima do eixo, com um sem-cabeça M3 de ponta de nylon de lado, que
trava o módulo e deixa girá-lo no eixo. O leque que desce do espelho do fundo ao espelho
final passa por baixo, então o pedestal só desce ao piso na ponta +X (ld_ped_x0 até a
parede) e o carro avança em balanço por cima do leque, com uma nervura por baixo.

Peças (nomes no documento):
    LSU_LD405_*        peças do conjunto (módulo, lente, sela, fenda, carro, pedestal)
    LSU_Laser405       diodo TO-18 (com os pinos)
    LSU_LD405F_*       fixadores (compostos; 1 sólido = 1 peça na BOM)
    LSU_LD405E_*       elétrica (placa do driver, componentes, conectores, fios, cabo)

Ajustes:
  - colimação: girar a célula da lente (M9 x 0,5) no módulo;
  - rotação do feixe elíptico: soltar o sem-cabeça e girar o módulo;
  - mira (altura e inclinação do feixe na face do polígono): 3 M3 x 16 com molas entre o
    carro e o pedestal, em L (2 atrás, 1 na frente);
  - posição em Y (onde o feixe bate na face): furos oblongos (±2 mm) do pedestal sobre os
    2 M3 do piso;
  - largura do feixe: fenda de chapa 0,5 mm, trocável, na frente da sela.

Roscas modeladas no diâmetro nominal (rosca "cosmética"): o parafuso encosta no furo, não
invade. Insertos e parafusos autoatarraxantes no plástico invadem de propósito (ALLOW em
checks.py).

Frame da carcaça da LSU (antes da inclinação de 5°): X = varredura, y ao longo da tampa a
partir da boca da janela, z perpendicular à tampa com a boca em 0 e a tampa em z0. Quem
chama passa a cavidade interna e a bandeja e inclina as peças junto com a LSU.
Posição ESTIMADA -- conferir na peça.
"""
import math

import FreeCAD as App
import Part

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)

# Parâmetros (entram no dict da LSU; podem ser sobrescritos em brother_parts(d=...)).
LD = dict(
    # feixe paralelo a X, no plano do polígono, deslocado ld_off em Y do centro dele
    # (Fig. 2-24, vista de cima: o feixe bate na face, não no centro). Fica na ponta +X,
    # fora da largura do leque que desce do espelho traseiro ao final (por baixo do diodo),
    # para o pedestal poder ir até o piso -- e é onde o chicote do LD original sai (Fig. 4-22).
    # Caixa compacta (scan 150): o conjunto anda −28 mm em X ao longo do próprio feixe
    # (o alvo na face do polígono não muda); o espelho final para 150 mm termina em ±73,
    # então o pedestal pode começar em 78 (folga de 5 mm) em vez dos 106 do scan 216.
    ld_x=59.5,                    # face da frente da fenda (x); atrás do módulo ficam pinos e fios
    ld_ped_x0=78.0,               # pedestal começa aqui (espelho final de 150 mm termina em ~73)
    ld_ped_x1=107.0,              # pedestal e carro terminam aqui (parede interna em ~110)
    ld_off=6.0,                   # y do feixe - y do polígono
    lid_clear=1.0,                # folga mínima até a tampa
    ld=dict(
        # módulo comercial Ø12 x 30 (latão) + célula da lente M9 x 0,5 com lente de vidro
        mod_d=12.0, mod_l=30.0,
        cell_d=9.0, cell_l=20.0, cell_out=2.0,      # célula: Ø, comprimento, quanto sai na frente
        lens_d=6.0, lens_t=3.0,                     # lente de vidro (tipo G-2, f ~4 mm)
        # diodo TO-18 Ø5,6: flange, capa, pinos (Ø0,45 em círculo Ø2,0)
        can_d=5.6, flange_t=1.0, cap_d=4.4, cap_h=2.6, pin_d=0.45, pin_l=6.5, pin_pcd=2.0,
        nose=6.0,                     # sela além da frente do módulo (protege a lente)
        sad_w=22.0, sad_below=12.0, sad_above=4.0, sad_ch=0.5,   # sela de alumínio
        car_t=4.0, car_w=40.0, car_over=2.0,        # carro impresso
        rib_w=20.0, rib_h=2.5,                      # nervura sob o balanço do carro
        gap=3.0,                      # carro -> pedestal (curso das molas)
        pt_y=15.5, pt_in=4.0,         # 3 pontos: y = ±pt_y, a pt_in das pontas do pedestal
        pocket=3.0,                   # bolso da mola no pedestal
        slit_t=0.5, slit_w=1.0, slit_h=5.0,          # fenda trocável (largura em Y, altura em Z)
        floor_dx=(92.0, 102.0), floor_dy=-4.0,     # 2 M3 no piso (x; y relativo ao feixe), além da janela (rasgo ±82)
        floor_t=4.0,                  # material do pedestal sob a cabeça do M3 do piso
        # driver: placa sobre a plataforma do pedestal, atrás (+Y) do carro
        plat_top=26.0, plat_l=44.0,   # topo da plataforma (z) e comprimento em Y
        pcb_x=(79.5, 106.0), pcb_dy=23.0, pcb_l=40.0, pcb_t=1.6, boss_h=4.0,
        cable_dy=74.0,                # cabo de saída: y (relativo ao feixe) do furo na parede +X
    ),
)


# ------------------------------------------------------------------ ferragens
def _place(sh, base, axis):
    """Forma feita com a haste em -Z a partir da origem -> haste ao longo de `axis`,
    face de apoio da cabeça em `base`."""
    return _tr(sh, App.Placement(base, App.Rotation(V(0, 0, -1), axis)).toMatrix())


def _tr(sh, m):
    s = sh.copy()
    s.transformShape(m)
    return s


def _hexprism(af, h, z0=0.0):
    r = af / math.sqrt(3)
    pts = [V(r * math.cos(math.radians(60 * i + 30)), r * math.sin(math.radians(60 * i + 30)), z0)
           for i in range(7)]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, h))


def _cyl(r, h, p=V(0, 0, 0), dr=Z):
    return Part.makeCylinder(r, h, p, dr)


def din912(L, d=3.0, dk=5.5, k=3.0, s=2.5):
    """Allen cabeça cilíndrica (DIN 912 / ISO 4762)."""
    head = _cyl(dk / 2, k).cut(_hexprism(s, k * 0.6, k * 0.4))
    return head.fuse(_cyl(d / 2, L, V(0, 0, -L))).removeSplitter()


def din7984(L, d=3.0, dk=5.5, k=2.0, s=2.0):
    """Allen cabeça baixa (DIN 7984)."""
    return din912(L, d, dk, k, s)


def din7985(L, d=2.0, dk=4.0, k=1.6):
    """Cabeça panela Phillips (DIN 7985 / ISO 7045)."""
    head = _cyl(dk / 2, k)
    for a in (X, Y):
        w = V(dk, 0.5, 0) if a == X else V(0.5, dk, 0)
        head = head.cut(Part.makeBox(w.x, w.y, 0.8, V(-w.x / 2, -w.y / 2, k - 0.8)))
    return head.fuse(_cyl(d / 2, L, V(0, 0, -L))).removeSplitter()


def st_pan(L, d=2.2, dk=4.2, k=1.6):
    """Autoatarraxante cabeça panela (DIN 7981 ST2,2), ponta cônica."""
    head = _cyl(dk / 2, k)
    shank = _cyl(d / 2, L - 1.0, V(0, 0, -(L - 1.0)))
    tip = Part.makeCone(d / 2, 0.3, 1.0, V(0, 0, -(L - 1.0)), V(0, 0, -1))
    return head.fuse([shank, tip]).removeSplitter()


def grub_nylon(L=4.0, d=3.0, s=1.5, tip=0.8):
    """Sem-cabeça (ISO 4026) com ponta de nylon; apoio = topo, ponta em -L."""
    body = _cyl(d / 2, L - tip, V(0, 0, -(L - tip))).cut(_hexprism(s, 1.5, -1.5))
    return body.fuse(_cyl(d / 2 - 0.4, tip, V(0, 0, -L))).removeSplitter()


def washer(d_in=3.2, d_out=7.0, t=0.5):
    return _cyl(d_out / 2, t).cut(_cyl(d_in / 2, t))


def nut_thin(af=5.5, h=1.8, d=3.0):
    """Porca fina DIN 439 (apoio em z=0, corpo em +Z)."""
    return _hexprism(af, h).cut(_cyl(d / 2, h))


def insert_m3(od=4.6, L=5.7, d=3.0):
    """Inserto roscado M3 de calor (furo Ø4,0 no plástico), topo em z=0, corpo em -Z."""
    s = _cyl(od / 2, L, V(0, 0, -L)).cut(_cyl(d / 2, L, V(0, 0, -L)))
    for zc in (-1.6, -3.9):                           # 2 sulcos do recartilhado
        s = s.cut(_cyl(od / 2, 0.8, V(0, 0, zc - 0.4)).cut(_cyl(od / 2 - 0.3, 0.8, V(0, 0, zc - 0.4))))
    return s


def spring(od=5.0, wire=0.5, L=6.0, n=4.5):
    """Mola de compressão (hélice), base em z=0, altura L (comprimida na montagem)."""
    R = (od - wire) / 2
    try:
        h = Part.makeHelix((L - wire) / n, L - wire, R)
        e = h.Edges[0]
        c = Part.Wire(Part.makeCircle(wire / 2, e.valueAt(e.FirstParameter), e.tangentAt(e.FirstParameter)))
        s = Part.Wire(h.Edges).makePipeShell([c], True, True)
        s.translate(V(0, 0, wire / 2))
        if s.isValid() and s.Volume > 0:
            return s
    except Exception:
        pass
    return _cyl(od / 2, L).cut(_cyl(od / 2 - wire, L))   # reserva: tubo


def route(pts, r):
    """Fio/cabo: cilindros entre os pontos + esferas nas dobras."""
    segs = []
    for a, b in zip(pts, pts[1:]):
        v = b - a
        if v.Length > 1e-6:
            segs.append(Part.makeCylinder(r, v.Length, a, v))
    segs += [Part.makeSphere(r, p) for p in pts[1:-1]]
    return segs[0].multiFuse(segs[1:]).removeSplitter() if len(segs) > 1 else segs[0]


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _span(sh, x, y, zlo=-40.0, zhi=80.0):
    """Trechos de `sh` numa vertical em (x, y): [(z0, z1), ...] de baixo para cima."""
    c = Part.makeLine(V(x, y, zlo), V(x, y, zhi)).common(sh)
    return sorted((min(e.Vertexes[0].Point.z, e.Vertexes[-1].Point.z),
                   max(e.Vertexes[0].Point.z, e.Vertexes[-1].Point.z)) for e in c.Edges)


# ------------------------------------------------------------------ conjunto
def parts(d, inner, z0, tray):
    """Peças do conjunto: ([(nome, shape, cor, transparência)], [cortes na carcaça]).

    d: parâmetros da LSU + LD (usa poly, ld_*, lid_clear, ld, width, wall); inner: sólido
    da cavidade interna (o pedestal segue o piso); z0: tampa -> boca da janela; tray:
    bandeja da carcaça (espessura do piso sob os parafusos).
    """
    k = d["ld"]
    py, pz = d["poly"]
    ya, za = py + d["ld_off"], pz + z0
    wall_in = d.get("x_right", d["width"] / 2) - d["wall"]   # caixa assimétrica: parede +X em x_right
    R = k["mod_d"] / 2
    if za + k["sad_above"] + d["lid_clear"] > z0:
        raise ValueError("sela do diodo bate na tampa: reduza sad_above")
    lid_top = z0 - d["lid_clear"]                             # teto útil sob a tampa
    x0 = d["ld_x"]                                            # frente da fenda
    xs0 = x0 + k["slit_t"]                                    # frente da sela
    xm0 = xs0 + k["nose"]                                     # frente do módulo
    xm1 = xm0 + k["mod_l"]                                    # fundo do módulo = fundo da sela
    zb = za - k["sad_below"]                                  # fundo da sela
    out, fx, cuts = [], {}, []

    def add(nm, sh, ck, tr=0):
        out.append((nm, sh, ck, tr))

    def hw(key, sh):                                          # ferragem -> composto
        fx.setdefault(key, []).append(sh)

    # ---- fenda (chapa 0,5) + 2 M2x4 na frente da sela
    slit = _box(x0, xs0, ya - k["sad_w"] / 2, ya + k["sad_w"] / 2, zb, lid_top)
    slit = slit.cut(_box(x0, xs0, ya - k["slit_w"] / 2, ya + k["slit_w"] / 2,
                         za - k["slit_h"] / 2, za + k["slit_h"] / 2))
    m2 = [(ya + s * 7.5, zb + 3.5) for s in (-1, 1)]
    for yy, zz in m2:
        slit = slit.cut(_cyl(1.1, k["slit_t"], V(x0, yy, zz), X))
        hw("Scr_M2x4_DIN912", _place(din912(4.0, 2.0, 3.8, 2.0, 1.5), V(x0, yy, zz), X))
    add("LSU_LD405_Slit", slit, "steel")

    # ---- sela de alumínio (dissipador)
    sad = _box(xs0, xm1, ya - k["sad_w"] / 2, ya + k["sad_w"] / 2, zb, za + k["sad_above"])
    sad = sad.makeChamfer(k["sad_ch"], sad.Edges)
    sad = sad.cut(_cyl(R, xm1 - xs0, V(xs0, ya, za), X))                     # Ø12 H7
    xg = (xm0 + xm1) / 2
    sad = sad.cut(_cyl(1.5, k["sad_w"] / 2, V(xg, ya, za), Y))               # M3 do sem-cabeça
    for yy, zz in m2:
        sad = sad.cut(_cyl(1.0, 5.0, V(xs0, yy, zz), X))                     # M2 x 5 (fenda)
    xb = (xs0 + xm1) / 2
    for s in (-1, 1):
        sad = sad.cut(_cyl(1.5, 7.0, V(xb, ya + s * 7.0, zb)))               # M3 x 7 (carro)
    add("LSU_LD405_Heatsink", sad.removeSplitter(), "alu")
    hw("Grub_M3x4_nylon", _place(grub_nylon(4.0), V(xg, ya + R + 4.0, za), -Y))

    # ---- módulo Ø12 x 30 + célula M9 + lente + diodo
    mod = _cyl(R, k["mod_l"], V(xm0, ya, za), X)
    mod = mod.cut(_cyl(k["cell_d"] / 2, k["cell_l"] - k["cell_out"] + 2.0, V(xm0, ya, za), X))  # rosca M9 + curso
    mod = mod.cut(_cyl(2.0, k["mod_l"], V(xm0, ya, za), X))                                    # passagem do feixe
    mod = mod.cut(_cyl(k["cap_d"] / 2 + 0.2, k["cap_h"] + k["flange_t"] + 0.4,
                       V(xm1 - k["cap_h"] - k["flange_t"] - 0.4, ya, za), X))                  # capa do diodo
    mod = mod.cut(_cyl(k["can_d"] / 2, k["flange_t"], V(xm1 - k["flange_t"], ya, za), X))     # assento do flange
    add("LSU_LD405_Module", mod.removeSplitter(), "brass")
    xc0 = xm0 - k["cell_out"]
    cell = _cyl(k["cell_d"] / 2, k["cell_l"], V(xc0, ya, za), X)
    cell = cell.cut(_cyl(2.25, k["cell_l"], V(xc0, ya, za), X))                                # abertura Ø4,5
    cell = cell.cut(_cyl(k["lens_d"] / 2, k["lens_t"] + 1.0, V(xc0 + k["cell_l"] - k["lens_t"] - 1.0, ya, za), X))
    for s in (-1, 1):                                                                          # rasgos da chave
        cell = cell.cut(_box(xc0, xc0 + 1.0, ya + s * 3.6 - 0.5, ya + s * 3.6 + 0.5, za - 4.5, za + 4.5))
    add("LSU_LD405_LensCell", cell.removeSplitter(), "brass")
    xl = xc0 + k["cell_l"] - k["lens_t"] - 1.0
    add("LSU_LD405_Lens", _cyl(k["lens_d"] / 2, k["lens_t"], V(xl, ya, za), X), "glass", 40)
    ld = _cyl(k["can_d"] / 2, k["flange_t"], V(xm1 - k["flange_t"], ya, za), X)
    ld = ld.fuse(_cyl(k["cap_d"] / 2, k["cap_h"], V(xm1 - k["flange_t"] - k["cap_h"], ya, za), X))
    pins = []
    for i, a in enumerate((90.0, 210.0, 330.0)):            # PD (cortado), LD-, LD+
        py_ = ya + k["pin_pcd"] / 2 * math.cos(math.radians(a))
        pz_ = za + k["pin_pcd"] / 2 * math.sin(math.radians(a))
        L = 2.0 if i == 0 else k["pin_l"]
        ld = ld.fuse(_cyl(k["pin_d"] / 2, L, V(xm1, py_, pz_), X))
        pins.append(V(xm1 + L, py_, pz_))
    add("LSU_Laser405", ld.removeSplitter(), "steel")

    # ---- carro impresso: placa + nervura sob o balanço
    qx0, qx1 = d["ld_ped_x0"], d["ld_ped_x1"]
    cx0 = xs0 - k["car_over"]
    cz1, cz0 = zb, zb - k["car_t"]
    car = _box(cx0, qx1, ya - k["car_w"] / 2, ya + k["car_w"] / 2, cz0, cz1)
    car = car.fuse(_box(cx0, qx0 - 1.0, ya - k["rib_w"] / 2, ya + k["rib_w"] / 2, cz0 - k["rib_h"], cz0))
    pts = [(qx0 + k["pt_in"], ya - k["pt_y"]), (qx1 - k["pt_in"], ya - k["pt_y"]), (qx1 - k["pt_in"], ya + k["pt_y"])]
    for px, pyy in pts:
        car = car.cut(_cyl(1.7, k["car_t"], V(px, pyy, cz0)))
    for s in (-1, 1):                                        # 2 M3 baixos -> sela
        car = car.cut(_cyl(1.7, k["car_t"], V(xb, ya + s * 7.0, cz0)))
        car = car.cut(_cyl(3.8, 2.7, V(xb, ya + s * 7.0, cz0)))          # rebaixo p/ arruela Ø7
        hw("Washer_M3_car", _tr(washer(), App.Placement(V(xb, ya + s * 7.0, cz0 + 2.2), App.Rotation()).toMatrix()))
        hw("Scr_M3x8_DIN7984", _place(din7984(8.0), V(xb, ya + s * 7.0, cz0 + 2.2), Z))
    add("LSU_LD405_Carriage_print", car.removeSplitter(), "print")

    # ---- pedestal impresso: bloco sob o carro + plataforma do driver atrás (+Y)
    pz1 = cz0 - k["gap"]
    yb0, yb1 = ya - k["car_w"] / 2, ya + k["car_w"] / 2
    ped = _box(qx0, qx1, yb0, yb1, -10.0, pz1)
    ped = ped.fuse(_box(qx0, qx1, yb1 - 1.0, yb1 + k["plat_l"], -10.0, k["plat_top"]))
    ped = ped.common(inner)
    win = d["scan_full"] / 2 + 7.0 + 1.0                     # rasgo da janela no piso (+1): vira ponte
    if qx0 < win:
        ped = ped.cut(_box(qx0 - 1.0, win, -4.5, 4.5, -10.0, _span(inner, qx0, 0.0)[0][0] + 3.0))
    ped = ped.cut(_box(cx0, qx1 + 1.0, yb0 - 1.0, yb1 + 1.0, pz1, cz1 + 5.0))   # folga do carro
    for px, pyy in pts:                                      # bolso da mola + inserto + alívio
        ped = ped.cut(_cyl(2.8, k["pocket"], V(px, pyy, pz1 - k["pocket"])))
        ped = ped.cut(_cyl(2.0, 6.0, V(px, pyy, pz1 - k["pocket"] - 6.0)))
        ped = ped.cut(_cyl(1.7, 4.0, V(px, pyy, pz1 - k["pocket"] - 10.0)))
        zt = pz1 - k["pocket"]
        hw("Insert_M3", _tr(insert_m3(), App.Placement(V(px, pyy, zt), App.Rotation()).toMatrix()))
        hw("Spring_5x8", _tr(spring(L=k["pocket"] + k["gap"]), App.Placement(V(px, pyy, zt), App.Rotation()).toMatrix()))
        hw("Scr_M3x16_DIN912", _place(din912(16.0), V(px, pyy, cz1 + 0.5), -Z))
        hw("Washer_M3_adj", _tr(washer(), App.Placement(V(px, pyy, cz1), App.Rotation()).toMatrix()))
    # 2 M3 no piso: oblongo ±2 em Y + rebaixo para cabeça e arruela; porca fina por baixo
    floor = []
    for fx_ in k["floor_dx"]:
        fy = ya + k["floor_dy"]
        zf = _span(inner, fx_, fy)[0][0]                     # topo do piso (dentro)
        zfb = min([s for s in _span(tray, fx_ + ex, fy + ey) if s[1] > zf - 4.0][0][0]   # fundo do piso,
                  for ex, ey in ((0, 0), (3.6, 0), (-3.6, 0), (0, 3.6), (0, -3.6)))      # sob a arruela
        zc = zf + k["floor_t"]
        for dy in (-2.0, -1.0, 0.0, 1.0, 2.0):
            ped = ped.cut(_cyl(1.7, 60.0, V(fx_, fy + dy, zf - 5.0)))
            ped = ped.cut(_cyl(3.75, 60.0, V(fx_, fy + dy, zc)))
        need = (zc + 0.5) - (zfb - 0.5 - 1.8) + 0.3
        L = min(Ls for Ls in (6, 8, 10, 12, 16, 20) if Ls >= need)
        floor.append((fx_, fy, zf, zfb, zc, L))
        hw("Washer_M3_floor", _tr(washer(), App.Placement(V(fx_, fy, zc), App.Rotation()).toMatrix()))
        hw(f"Scr_M3x{L}_DIN912_floor", _place(din912(float(L)), V(fx_, fy, zc + 0.5), -Z))
        hw("Washer_M3_floor", _tr(washer(), App.Placement(V(fx_, fy, zfb - 0.5), App.Rotation()).toMatrix()))
        hw("Nut_M3_DIN439", _tr(nut_thin(), App.Placement(V(fx_, fy, zfb - 0.5 - 1.8), App.Rotation()).toMatrix()))
        cuts.append(_cyl(1.7, zf - zfb + 2.0, V(fx_, fy, zfb - 1.0)))         # furar o piso Ø3,4
    # bossas da placa do driver (furo piloto Ø1,8 p/ autoatarraxante 2,2)
    px0, px1 = k["pcb_x"]
    pcy0 = ya + k["pcb_dy"]
    pcy1 = pcy0 + k["pcb_l"]
    zp0 = k["plat_top"] + k["boss_h"]
    holes = [(px0 + 3.0, pcy0 + 3.0), (px1 - 3.0, pcy0 + 3.0), (px0 + 3.0, pcy1 - 3.0), (px1 - 3.0, pcy1 - 3.0)]
    for hx, hy in holes:
        ped = ped.fuse(_cyl(3.0, k["boss_h"], V(hx, hy, k["plat_top"])))
        ped = ped.cut(_cyl(0.85, 8.0, V(hx, hy, zp0 - 8.0)))       # M2 rosqueado direto no plástico
    add("LSU_LD405_Pedestal_print", ped.removeSplitter(), "print2")

    # ---- driver: placa (projeto próprio) + componentes indicativos
    zt = zp0 + k["pcb_t"]
    pcb = _box(px0, px1, pcy0, pcy1, zp0, zt)
    for hx, hy in holes:
        pcb = pcb.cut(_cyl(1.2, k["pcb_t"], V(hx, hy, zp0)))
        hw("Scr_M2x6_DIN912", _place(din912(6.0, 2.0, 3.8, 2.0, 1.5), V(hx, hy, zt), -Z))
    add("LSU_LD405E_DriverPCB", pcb, "pcb")

    def comp(u0, u1, v0, v1, h):
        return _box(px0 + u0, px0 + u1, pcy0 + v0, pcy0 + v1, zt, zt + h)

    parts_ = [comp(17.0, 23.6, 8.0, 14.1, 2.3),                       # Q1 MOSFET DPAK
              comp(4.0, 9.0, 9.0, 15.2, 1.75),                        # U1 amp. op. SOIC-8
              comp(12.0, 18.3, 17.0, 20.2, 0.6),                      # R shunt 2512
              comp(3.2, 9.8, 18.7, 25.3, 1.0).fuse(_cyl(3.15, 6.7, V(px0 + 6.5, pcy0 + 22.0, zt + 1.0))),  # C1 eletrolítico
              comp(13.0, 22.5, 23.0, 27.8, 10.0)]                     # RV1 trimpot 3296W (limite de corrente)
    add("LSU_LD405E_DriverParts", Part.makeCompound(parts_), "black")
    # J1: JST-PH 2 vias vertical (diodo) -- base + plugue
    j1 = comp(9.0, 15.0, 1.5, 6.0, 6.0).fuse(_box(px0 + 9.1, px0 + 14.9, pcy0 + 1.6, pcy0 + 5.9, zt + 6.0, zt + 10.0))
    add("LSU_LD405E_J1_PH2", j1, "white")
    # J2: JST-XH 4 vias de entrada lateral (alimentação, GND, EN, MOD) -- plugue sai em +Y
    j2 = comp(7.0, 19.4, 30.4, 40.0, 6.4).fuse(_box(px0 + 7.2, px0 + 19.2, pcy1, pcy1 + 6.0, zt + 0.4, zt + 6.0))
    add("LSU_LD405E_J2_XH4", j2, "white")

    # ---- fios do diodo (26 AWG silicone) com termo-retrátil, até o plugue do J1
    zj1 = zt + 10.0
    for i, (p, ck) in enumerate(((pins[1], "wire_black"), (pins[2], "wire_red"))):
        xk = xm1 + k["pin_l"] + 2.0 + 1.5 * i
        zk = lid_top - 3.6 + 1.5 * i
        xe = px0 + 12.0 + 1.0 - 2.0 * i                     # vias do PH (passo 2,0)
        ye = pcy0 + 3.75
        add(f"LSU_LD405E_Wire_{'LDn' if i == 0 else 'LDp'}",
            route([p, V(xk, p.y, p.z), V(xk, p.y, zk), V(xk, ye, zk), V(xe, ye, zk), V(xe, ye, zj1)], 0.5), ck)
        hw("Shrink_1_5", _cyl(0.75, 5.0, p - V(4.0, 0, 0), X).cut(_cyl(0.55, 5.0, p - V(4.0, 0, 0), X)))

    # ---- cabo de saída (4 vias) + passa-fio no furo da parede +X
    yc = ya + k["cable_dy"]
    zc = zt + 3.2
    xp = px0 + 13.2
    add("LSU_LD405E_Cable", route([V(xp, pcy1 + 6.0, zc), V(xp, yc, zc), V(wall_in + d["wall"] + 12.0, yc, zc)], 1.8),
        "black")
    g = _cyl(3.0, d["wall"], V(wall_in, yc, zc), X)
    g = g.fuse(_cyl(4.5, 1.2, V(wall_in - 1.2, yc, zc), X)).fuse(_cyl(4.5, 1.2, V(wall_in + d["wall"], yc, zc), X))
    hw("Grommet_6", g.cut(_cyl(1.8, d["wall"] + 2.4, V(wall_in - 1.2, yc, zc), X)))
    cuts.append(_cyl(3.0, d["wall"] + 2.0, V(wall_in - 1.0, yc, zc), X))       # furo Ø6 na parede

    for key, shs in fx.items():
        add(f"LSU_LD405F_{key}", Part.makeCompound(shs),
            {"Spring_5x8": "steel", "Grommet_6": "black", "Shrink_1_5": "black", "Insert_M3": "brass"}.get(key, "steel"))
    return out, cuts


def beam(d, z0):
    """(origem, alvo) do feixe: da fenda até o ponto onde bate na face do polígono
    (face entre os vértices 0° e 60°, deslocada ld_off do centro)."""
    py, pz = d["poly"]
    r = d["poly_r"]
    y_a, z_a = py + d["ld_off"], pz + z0
    a0, a1 = V(r, 0, 0), V(r * 0.5, r * math.sqrt(3) / 2, 0)
    t_hit = d["ld_off"] / a1.y
    x_hit = a0.x + (a1.x - a0.x) * t_hit
    return V(d["ld_x"], y_a, z_a), V(x_hit, y_a, z_a)


def beam_folded(d, z0):
    """Feixe dobrado: (fenda, centro do espelho frontal, alvo no polígono). O laser fica atrás
    (+Y) e bate no espelho de 45° em fold_x, que devolve o feixe em -X para o mesmo ponto da
    face do polígono do feixe direto; polígono->espelhos->janela não muda."""
    _, hit = beam(d, z0)
    py, pz = d["poly"]
    ya, za = py + d["ld_off"], pz + z0
    xm = d.get("fold_x", 68.0)
    return V(xm, d.get("fold_slit_y", 58.0), za), V(xm, ya, za), hit


def parts_folded(d, inner, z0, tray):
    """Conjunto do LD405 compacto (eixo do feixe em -Y) com espelho frontal de 45°
    antes do polígono. Sem suportes avulsos nem eletrônica/driver: o dissipador e o
    espelho frontal apoiam diretamente nos berços integrados à LSU_BaseOptica_print.
    Retorna ([(nome, shape, cor, transp)], cortes)."""
    from ._util import placed
    k = d["ld"]
    py, pz = d["poly"]
    ya, za = py + d["ld_off"], pz + z0
    xm = d.get("fold_x", 59.0)                    # eixo do feixe (x do espelho frontal)
    ys = d.get("fold_slit_y", 30.0)               # frente da fenda (y); o feixe vai em -Y
    R = k["mod_d"] / 2
    if za + k["sad_above"] + d["lid_clear"] > z0:
        raise ValueError("sela do diodo bate na tampa: reduza sad_above")
    out, fx, cuts = [], {}, []

    def add(nm, sh, ck, tr=0):
        out.append((nm, sh, ck, tr))

    def hw(key, sh):
        fx.setdefault(key, []).append(sh)

    # ---- espelho frontal de 45° (devolve o feixe em -X; suporte integrado à base óptica)
    s2 = 1 / math.sqrt(2)
    mir = Part.makeBox(18.0, 1.5, 12.0, V(-9.0, -0.75, -6.0))
    mir = placed(mir, V(xm, ya, za), V(s2, s2, 0), V(s2, -s2, 0), V(0, 0, -1))
    add("LSU_FoldMirror", mir, "mirror")

    # ---- fenda + 2 M2x4 na frente da sela (eixo em -Y); sela rasa: só 4 mm abaixo do eixo
    zb, zt_sad = za - 4.0, za + k["sad_above"]
    slit = _box(xm - 9.0, xm + 11.0, ys, ys + k["slit_t"], zb, zt_sad)
    slit = slit.cut(_box(xm - k["slit_w"] / 2, xm + k["slit_w"] / 2, ys - 1.0, ys + 1.5,
                         za - k["slit_h"] / 2, za + k["slit_h"] / 2))
    m2 = [(xm + s * 7.5, za - 1.5) for s in (-1, 1)]
    for xx, zz in m2:
        slit = slit.cut(_cyl(1.1, k["slit_t"], V(xx, ys, zz), Y))
        hw("Scr_M2x4_DIN912", _place(din912(4.0, 2.0, 3.8, 2.0, 1.5), V(xx, ys, zz), Y))
    add("LSU_LD405_Slit", slit, "steel")

    # ---- sela de alumínio (rasa: 4 mm abaixo do eixo, aberta por baixo)
    y_sad1 = ys + k["slit_t"] + k["nose"] + k["mod_l"]        # fundo da sela = fundo do módulo
    y_sad0 = ys + k["slit_t"]
    sad = _box(xm - 8.0, xm + 10.0, y_sad0, y_sad1, zb, zt_sad)
    sad = sad.makeChamfer(k["sad_ch"], sad.Edges)
    sad = sad.cut(_cyl(R, y_sad1 - y_sad0, V(xm, y_sad0, za), Y))
    ymid = (y_sad0 + y_sad1) / 2
    sad = sad.cut(_cyl(1.5, 9.0, V(xm + 10.0, ymid, za), -X))     # M3 do sem-cabeça (lado +X)
    for xx, zz in m2:
        sad = sad.cut(_cyl(1.0, 5.0, V(xx, y_sad0, zz), Y))
    add("LSU_LD405_Heatsink", sad.removeSplitter(), "alu")
    hw("Grub_M3x4_nylon", _place(grub_nylon(4.0), V(xm + 10.0 + 4.0, ymid, za), -X))

    # ---- módulo Ø12 + célula M9 + lente + diodo (eixo em Y, feixe para -Y)
    y_m0 = y_sad0 + k["nose"]
    y_m1 = y_m0 + k["mod_l"]
    mod = _cyl(R, k["mod_l"], V(xm, y_m0, za), Y)
    mod = mod.cut(_cyl(k["cell_d"] / 2, k["cell_l"] - k["cell_out"] + 2.0, V(xm, y_m0, za), Y))
    mod = mod.cut(_cyl(2.0, k["mod_l"], V(xm, y_m0, za), Y))
    mod = mod.cut(_cyl(k["cap_d"] / 2 + 0.2, k["cap_h"] + k["flange_t"] + 0.4,
                       V(xm, y_m1 - k["cap_h"] - k["flange_t"] - 0.4, za), Y))
    mod = mod.cut(_cyl(k["can_d"] / 2, k["flange_t"], V(xm, y_m1 - k["flange_t"], za), Y))
    add("LSU_LD405_Module", mod.removeSplitter(), "brass")
    yc0 = y_m0 - k["cell_out"]
    cell = _cyl(k["cell_d"] / 2, k["cell_l"], V(xm, yc0, za), Y)
    cell = cell.cut(_cyl(2.25, k["cell_l"], V(xm, yc0, za), Y))
    cell = cell.cut(_cyl(k["lens_d"] / 2, k["lens_t"] + 1.0, V(xm, yc0 + k["cell_l"] - k["lens_t"] - 1.0, za), Y))
    for s in (-1, 1):
        cell = cell.cut(_box(xm + s * 3.6 - 0.5, xm + s * 3.6 + 0.5, yc0, yc0 + 1.0, za - 4.5, za + 4.5))
    add("LSU_LD405_LensCell", cell.removeSplitter(), "brass")
    add("LSU_LD405_Lens", _cyl(k["lens_d"] / 2, k["lens_t"], V(xm, yc0 + k["cell_l"] - k["lens_t"] - 1.0, za), Y), "glass", 40)
    ld = _cyl(k["can_d"] / 2, k["flange_t"], V(xm, y_m1 - k["flange_t"], za), Y)
    ld = ld.fuse(_cyl(k["cap_d"] / 2, k["cap_h"], V(xm, y_m1 - k["flange_t"] - k["cap_h"], za), Y))
    for i, a in enumerate((90.0, 210.0, 330.0)):
        px_ = xm + k["pin_pcd"] / 2 * math.cos(math.radians(a))
        pz_ = za + k["pin_pcd"] / 2 * math.sin(math.radians(a))
        L = 2.0 if i == 0 else k["pin_l"]
        ld = ld.fuse(_cyl(k["pin_d"] / 2, L, V(px_, y_m1, pz_), Y))
    add("LSU_Laser405", ld.removeSplitter(), "steel")

    for key, shs in fx.items():
        add(f"LSU_LD405F_{key}", Part.makeCompound(shs), "steel")
    return out, cuts
