"""Apoios das lentes (LSU_LensClamp_*, LSU_LensShim_*) e do espelho final na LSU_BaseOptica_print.

Cada lente encosta sempre nos mesmos pontos, sem folga e sem ser torcida:

- na espessura, 3 ressaltos: dois na ponta -X (um alto, um baixo) e um na ponta +X;
- na altura, um filete em cada ponta. Na lente 2 há um calço entre o filete e a lente: o nominal
  já entra na conta, então trocar o calço de uma ponta sobe ou desce aquele lado;
- em X fica só a folga do rasgo (`folga_x`): desvio em X se corrige por software.

Em cada ponta, uma garra rígida puxada por M3 com mola aperta a quina de cima da lente com uma face
a 45°, que empurra ao mesmo tempo para baixo e contra os ressaltos. Quem faz a força é a mola de aço:
a garra impressa não trabalha como mola e não perde aperto com o tempo. A garra corre num canal da
base (não gira) e apoia o calcanhar no fundo dele.

O espelho final é colado em 3 ressaltos, em vez de encostar numa face impressa de 137 mm.

Frame da base óptica. `m` = normal da lente do lado dos ressaltos para o lado da garra.
"""
import sys

from build123d import Plane

from _comum import V, box, chanfra, compound, cyl, extrude, moved, poly_face, round_edges
from fasteners import din912, washer_din125
from ld405 import spring

AP = dict(
    pad=0.5,                      # altura dos ressaltos da espessura (e recuo da parede atrás deles)
    pad_w=2.0, pad_h=1.6,         # ressalto: largura em X e altura
    folga=0.5,                    # parede do lado da garra -> lente
    folga_x=0.25,                 # ponta da lente -> fim do rasgo
    filete_w=1.6,                 # filete que apoia a lente por baixo
    ins_d=4.0, ins_l=4.0,         # inserto M3 x 4 (furo Ø4)
    scr_l=16.0, spring_l=6.0,     # M3 x 16; mola Ø5 x 8 montada (~2,7 N)
    jogo=0.1,                     # garra -> parede do canal, cada lado
    cego=2.0,                     # espessura mínima nas pontas da garra
    calcanhar=0.5,                # altura do calcanhar da garra
    fm_pads=((-40.0, -2.0), (40.0, -2.0), (0.0, 0.8)),   # ressaltos do espelho final (x, altura)
    fm_pad_r=2.5,
)
# por lente; y e z no frame da base, x para o lado +X (a ponta -X é espelhada)
LENTES = {
    1: dict(x_in=25.0,            # começo do assento em X
            filete=0.3, calco=0.0,   # altura do filete e calço nominal
            pads=(2.3, -2.3), topo=9.5,          # alturas dos 2 ressaltos; topo do rasgo (da lente)
            canal_y=(44.4, 52.8), canal_x=(44.0, 44.0), canal_z=41.0,
            garra_x=(25.2, 41.0), garra_z=46.0, aba=None,
            ponta=0.6,            # quanto a face a 45° passa da quina da lente
            scr=(34.0, 48.6)),
    2: dict(x_in=55.0, filete=0.5, calco=0.3,
            pads=(1.5, -3.0), topo=5.2,
            canal_y=(20.4, 28.7), canal_x=(76.0, 72.0),   # -X aberto; +X termina na coluna do laser
            canal_z=18.5,
            garra_x=(55.4, 68.4), garra_z=24.3, aba=(16.6, 21.8),   # aba: frente em y e altura de baixo
            ponta=0.8, scr=(63.5, 24.55)),
}


FM_LIVRE = 66.5                   # |x| até onde nada apoia o espelho final por baixo


def _xpar(x0, x1, sx):
    return min(sx * x0, sx * x1), max(sx * x0, sx * x1)


def _bloco(r, sx, x0, x1, m0, m1, u0, u1):
    """Caixa no frame da lente: X do mundo, `m` (espessura) e `up`."""
    C, m, up = r["C"], r["m"], r["up"]
    xa, xb = _xpar(x0, x1, sx)
    pts = [C + m * a + up * b for a, b in ((m0, u0), (m1, u0), (m1, u1), (m0, u1))]
    return extrude(poly_face([(xa, p.Y, p.Z) for p in pts]), (xb - xa, 0, 0))


def _quina(r):
    """Quina de cima da lente do lado da garra (y, z) e sentido de m em Y."""
    p = r["C"] + r["m"] * (r["t"] / 2) + r["up"] * (r["h"] / 2)
    return p, (1 if r["m"].Y > 0 else -1)


def _ponta(r, L, k=AP):
    """Perfil (y, z) da ponta da garra: face a 45° sobre a quina, com as duas pontas cegas (`cego`)."""
    e, s = _quina(r)
    o, zt, c = L["ponta"], L["garra_z"], k["cego"]
    fim = zt - e.Z - c                                # a face a 45° para antes do topo
    return [(e.Y + s * o, e.Z - o), (e.Y - s * fim, e.Z + fim), (e.Y - s * fim, zt),
            (e.Y + s * (o + c), zt), (e.Y + s * (o + c), e.Z - o)]


def _assento(L, r, k=AP):
    """(parede dos ressaltos, parede da garra, fundo do rasgo, topo do filete) no frame da lente."""
    t2, h2 = r["t"] / 2, r["h"] / 2
    return -t2 - k["pad"], t2 + k["folga"], -h2 - L["calco"] - L["filete"], -h2 - L["calco"]


def base_corta(refs, fm, k=AP):
    out = []
    for i, L in LENTES.items():
        r = refs[i]
        m0, m1, u0, _ = _assento(L, r, k)
        x1 = r["w"] / 2 + k["folga_x"]
        for sx in (-1, 1):
            out.append(_bloco(r, sx, L["x_in"] - 1.5, x1, m0, m1, u0, L["topo"]))
            y0, y1 = L["canal_y"]
            xa, xb = _xpar(x1 - 0.01, L["canal_x"][sx > 0], sx)
            out.append(box(xb - xa, y1 - y0, 30.0, (xa, y0, L["canal_z"])))
            xs, ys = L["scr"]
            out.append(cyl(k["ins_d"] / 2, k["ins_l"] + 1.5, (sx * xs, ys, L["canal_z"] - k["ins_l"] - 1.5)))
            if not L["aba"]:                          # ponta da garra atrás da lente
                e, s = _quina(r)
                ya, yb = sorted((e.Y - s * 1.0, e.Y + s * (L["ponta"] + k["cego"] + 0.3)))
                xa, xb = _xpar(L["x_in"] - 1.0, x1, sx)
                out.append(box(xb - xa, yb - ya, 30.0, (xa, ya, e.Z - L["ponta"] - 0.8)))
    r = refs[1]                                       # vão central por onde a lente 1 desce
    m0, m1, *_ = _assento(LENTES[1], r, k)
    x = LENTES[1]["x_in"] - 0.5
    out.append(_bloco(r, 1, -x, x, m0, m1, 2.0, LENTES[1]["topo"]))
    # recuo da face atrás do espelho final
    out.append(_bloco(fm, 1, -fm["w"] / 2 - k["folga_x"], fm["w"] / 2 + k["folga_x"],
                      -fm["t"] / 2 - k["pad"], -fm["t"] / 2 + 0.01, -fm["h"] / 2 - 0.05, fm["h"] / 2 + 4.0))
    for x, n1 in ((FM_LIVRE, -fm["t"] / 2 + 0.01), (fm["w"] / 2 + k["folga_x"], -fm["t"] / 2 - 0.06)):
        out.append(_bloco(fm, 1, -x, x, -fm["t"] / 2 - k["pad"], n1, -fm["h"] / 2 - 0.4, 0.0))   # tira a lasca na quina da janela
    return out


def base_soma(refs, fm, k=AP):
    """Ressaltos e filetes; entram depois dos cortes."""
    out = []
    for i, L in LENTES.items():
        r = refs[i]
        m0, _, u0, u1 = _assento(L, r, k)
        x1 = r["w"] / 2
        xc = (L["x_in"] + x1) / 2
        for sx in (-1, 1):
            for u in (L["pads"] if sx < 0 else (0.0,)):
                out.append(_bloco(r, sx, xc - k["pad_w"] / 2, xc + k["pad_w"] / 2, m0 - 0.3, m0 + k["pad"],
                                  u - k["pad_h"] / 2, u + k["pad_h"] / 2))
            f = k["filete_w"] / 2
            out.append(_bloco(r, sx, L["x_in"], x1 + k["folga_x"] + 0.2, -f, f, u0 - 0.3, u1))
    a = -fm["t"] / 2
    for x, u in k["fm_pads"]:
        # raiz de 1,8 mm: o do meio passa do topo aparado do encosto e não pode virar uma aba fina
        out.append(cyl(k["fm_pad_r"], k["pad"] + 1.8, fm["C"] + V(x, 0, 0) + fm["m"] * (a - k["pad"] - 1.8) + fm["up"] * u, fm["m"]))
    return out


def garra(i, sx, r, k=AP):
    """LSU_LensClamp_<i><L|R>_print. Imprime de cabeça para baixo (topo plano na mesa)."""
    L = LENTES[i]
    j = k["jogo"]
    x0, x1 = L["garra_x"]
    x_arm = r["w"] / 2 + k["folga_x"] + 0.2           # o braço começa depois da ponta da lente
    y0, y1 = L["canal_y"]
    zf, zt = L["canal_z"], L["garra_z"]
    xs, ys = L["scr"]
    zb = zf + k["calcanhar"]
    x_p = r["w"] / 2 + k["folga_x"] - j               # a ponta fica dentro do rasgo da lente...
    ponta = extrude(poly_face([(x0, y, z) for y, z in _ponta(r, L)]), (x_arm + 1.0 - x0, 0, 0))
    ya = L["aba"][0] if L["aba"] else y0 + j          # ...e só entra no braço na largura do canal
    s = ponta.intersect(box(x_p - x0, 100.0, 100.0, (x0, 0, 0))).solids()[0]
    e, _ = _quina(r)
    z_p = L["aba"][1] if L["aba"] else e.Y + e.Z - (y1 - j) + k["cego"]        # sem aresta em faca na passagem
    s = s.fuse(ponta.intersect(box(x_arm + 1.0 - x0, y1 - j - ya, 100.0, (x0, ya, z_p))).solids()[0])
    braco = box(x1 - x_arm, y1 - y0 - 2 * j, zt - zb, (x_arm, y0 + j, zb))
    if L["aba"]:
        braco = braco.fuse(box(x1 - x_arm, y1 - j - ya, zt - L["aba"][1], (x_arm, ya, L["aba"][1])))
    braco, f1 = round_edges(braco, V(0, 0, 1), lambda p, c: 1.5 if p.X > x1 - 0.1 and not c else 0.0)
    s = s.fuse(braco).clean()
    s, f2 = chanfra(s, lambda p, n: 0.4 if p.Z > zt - 0.1 and p.X > x_arm + 1.0 else 0.0)
    if f1 or f2:
        print(f"⚠ garra {i}: suavização não aplicada {f1} {f2}", file=sys.stderr)
    s = s.fuse(box(2.2, y1 - y0 - 2 * j - 1.0, k["calcanhar"] + 0.5, (x1 - 2.9, y0 + j + 0.5, zf)))   # calcanhar
    s = s.cut(cyl(1.7, 40.0, (xs, ys, zf - 5.0))).clean()
    return s if sx > 0 else s.mirror(Plane.YZ)


def calco(sx, r, k=AP):
    """Calço nominal da lente 2, solto sobre o filete."""
    L = LENTES[2]
    m0, m1, _, u1 = _assento(L, r, k)
    return _bloco(r, sx, L["x_in"] + 0.2, r["w"] / 2, m0 + 0.2, m1 - 0.2, u1, u1 + L["calco"])


def pecas(refs, k=AP):
    out, pos = [], []
    for i, L in LENTES.items():
        for sx, lado in ((-1, "L"), (1, "R")):
            out.append((f"LSU_LensClamp_{i}{lado}_print", garra(i, sx, refs[i], k), "print2"))
            pos.append((sx * L["scr"][0], L["scr"][1], L["canal_z"], L["garra_z"]))
    t = washer_din125(3.0).bounding_box().size.Z
    ins = cyl(2.3, k["ins_l"], (0, 0, -k["ins_l"])).cut(cyl(1.5, k["ins_l"], (0, 0, -k["ins_l"])))
    p, sl = "LSU_LensClamp_", k["spring_l"]
    out += [
        (p + "Insert_M3x4", compound([moved(ins, x, y, zf) for x, y, zf, _ in pos]), "brass"),
        (p + "Scr_M3x16_DIN912", compound([moved(din912(3.0, k["scr_l"]), x, y, zt + sl + t) for x, y, _, zt in pos]), "steel"),
        (p + "Washer_M3_DIN125", compound([moved(washer_din125(3.0), x, y, zt + sl) for x, y, _, zt in pos]), "steel"),
        (p + "Spring_5x8", compound([moved(spring(5.0, 0.5, sl, 5.0), x, y, zt) for x, y, _, zt in pos]), "steel"),
        ("LSU_LensShim_0p3", compound([calco(sx, refs[2], k) for sx in (-1, 1)]), "steel"),
    ]
    return out


def parts(d=None):
    import base_optica as bo
    refs, _ = bo.refs_opticas(d)
    return [(nm, bo._tilt(s), c) for nm, s, c in pecas(refs)]
