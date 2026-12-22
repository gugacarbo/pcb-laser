"""Base óptica única impressa da LSU (LSU_BaseOptica_print): a versão que entra na montagem.

Lê as cotas ópticas de `lsu_brother.py` (`BR`, `Z0`, `TILT`, `optica()`). Quatro formas simples:

1. barra da frente, que leva o espelho final;
2. blocos das pontas da lente 2, ligados à barra pelas laterais;
3. uma parede inclinada por lado, rente ao leque do feixe, com aba no pé; atrás ela vira a torre que
   leva a lente 1;
4. parede traseira com nervuras e viga de cima, do suporte ajustável (`espelho_fundo.py`).

Sobre elas ficam os assentos da placa do motor e, só em +X, os do carro do laser (`rotor_laser.py`).

O corpo é suavizado antes dos cortes ópticos: ressaltos, rasgos, cone e V ficam com as quinas exatas.
Imprime como montada, com o fundo na mesa. A versão antiga em `cad/parts/base_optica.py` está parada.

    uv run python cad/b123d/base_optica.py          # exporta build/b123d/base_optica.{step,stl}
"""
import math
import os
import sys

from build123d import Axis, Face, Plane, Solid, Vector, Wire, export_step, export_stl

import apoios_opticos as ao
import espelho_fundo as ef
import lsu_brother as lb
import rotor_laser as rl
from _comum import chanfra, round_edges

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = Vector

# corpo (mm)
X_OUT = 75.0           # meia-largura: 6 mm de parede ao lado da ponta do espelho final
Y_FRONT, Y_BACK = -14.0, 74.0
CH_FRENTE = 4.0        # chanfro de 45° na frente da barra
Z_LIG = 8.0            # topo da ligação baixa entre a barra e o bloco da lente 2
Z_BOT = 3.0
Z_PAREDE = 33.0        # topo das paredes inclinadas (o diodo de 405 nm passa por cima)
PAREDE = 7.5           # espessura das paredes inclinadas, medida em X
PE = (8.0, 5.0)        # aba no pé das paredes: largura e altura
X_FORA = 45.0          # face de fora da parede atrás, abaixo de Z_PAREDE
X_TORRE = (34.0, 42.5)   # torre de trás: por dentro fica o espelho do fundo; por fora, o diodo
Y_L1 = (41.0, 58.6)    # bloco da lente 1
X_L1 = 25.0            # até onde ele avança para o centro
Y_L2 = (16.7, 32.3)    # bloco da lente 2
X_L2 = 54.0            # começo do assento da lente 2
Z_L2 = 21.5            # topo do bloco da lente 2
Z_LABIO = 17.4         # topo do lábio que segura a lente 2 pela frente
Z_JANELA = 5.8         # a barra da frente deixa a saída do feixe livre abaixo disto
FOLGA_FEIXE = 1.4      # estrutura -> plano do leque 2
PONTA = 2.2            # encosto do espelho final: quanto a aresta de cima é aparada em Y
# suavização
R_CANTO = 4.0          # cantos verticais da barra
R_INTERNO = 3.0        # quinas internas verticais (alívio de tensão)
CHANFRO = 0.8          # arestas de cima
CH_MESA = 0.5          # fundo (pé de elefante)


def _unit(v):
    return v.normalized()


def _rotYZ(v3, deg):
    a = math.radians(deg)
    return V(0, v3.Y * math.cos(a) - v3.Z * math.sin(a), v3.Y * math.sin(a) + v3.Z * math.cos(a))


def _path(d):
    def H(y, zl):
        return V(0, y, zl + lb.Z0)

    def dir_(a, b):
        return _unit(b - a)

    p_poly, p_bm, p_fm = H(*d["poly"]), H(*d["back_mirror"]), H(*d["final_mirror"])
    d1, d2 = dir_(p_poly, p_bm), dir_(p_bm, p_fm)
    beam = V(0, -math.sin(math.radians(lb.TILT)), -math.cos(math.radians(lb.TILT)))
    n_bm = _unit(_rotYZ(d2 - d1, d.get("bm_tilt", 0.0)))
    n_fm = _unit(_rotYZ(beam - d2, d.get("fm_tilt", 0.0)))
    dout = d2 - n_fm * (2 * d2.dot(n_fm))
    return {
        "poly": p_poly, "bm": p_bm, "fm": p_fm,
        "l1": H(*d["lens1"]), "l2": H(*d["lens2"]),
        "ax1": _rotYZ(d1, d.get("l1_tilt", 0.0)),
        "ax2": _rotYZ(d2, d.get("l2_tilt", 0.0)),
        "n_bm": n_bm, "n_fm": n_fm, "dout": dout,
    }


def _box(x0, x1, y0, y1, z0, z1):
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane(origin=(x0, y0, z0)))


def _face(pts3):
    return Face(Wire.make_polygon([V(*p) for p in pts3], close=True))


def _xy_prism(pts, z0, z1):
    return Solid.extrude(_face([(x, y, z0) for x, y in pts]), V(0, 0, z1 - z0))


def _yz_prism(pts, x0, x1):
    return Solid.extrude(_face([(x0, y, z) for y, z in pts]), V(x1 - x0, 0, 0))


def _frame(n):
    n = _unit(V(0, n.Y, n.Z))
    return n, V(1, 0, 0).cross(n)


def _local_box(C, n, c, x0, x1, y0, y1, up0, up1):
    z0, z1 = (up0, up1) if c.Z > 0 else (-up1, -up0)
    return _box(x0, x1, y0, y1, z0, z1).moved(Plane(origin=C, x_dir=V(1, 0, 0), z_dir=c).location)


def _larguras(d, P):
    """Larguras úteis (leque + margem) na lente 1, espelho do fundo, lente 2 e espelho final."""
    opt = lb.optica(d)
    p_exit = V(0, opt["exit_y"], 0.0)
    pts = [P["poly"], P["l1"], P["bm"], P["l2"], P["fm"]]
    acum = [0.0]
    for a, b in zip(pts, pts[1:]):
        acum.append(acum[-1] + (b - a).length)
    tot = acum[-1] + (p_exit - P["fm"]).length + opt["focus"]
    return [d["scan_full"] * c / tot + 16.0 for c in acum[1:]]


def refs_opticas(d=None):
    """({1: lente 1, 2: lente 2}, espelho final): centro `C`, `m` (dos ressaltos para a garra), `up`, `t`, `h`, `w`."""
    d = dict(lb.BR, **(d or {}))
    P = _path(d)
    w1, _, w2, wfm = _larguras(d, P)

    def ref(C, eixo, w, th):
        n, c = _frame(eixo)
        return dict(C=C, m=n, up=c if c.Z > 0 else -c, w=w, t=th[0], h=th[1])

    return ({1: ref(P["l1"], P["ax1"], w1, d["lens1_th"]), 2: ref(P["l2"], P["ax2"], w2, d["lens2_th"])},
            ref(P["fm"], P["n_fm"], wfm, d["final_mirror_th"]))


def espelho_fundo_ref(d):
    """(centro da face refletora, normal para o feixe, direção "para cima") do espelho do fundo."""
    P = _path(d)
    n, c = _frame(P["n_bm"])
    return P["bm"], n, (c if c.Z > 0 else -c)


def _tilt(shape):
    return shape.rotate(Axis.X, lb.TILT) if lb.TILT else shape



def _suaviza(lado):
    """Raios nas quinas verticais e chanfros em cima e embaixo do lado +X; o encosto do espelho final e o
    plano de simetria ficam vivos."""
    def vivo(p):
        return p.X < 0.01 or (-2.5 < p.Y < 6.0 and p.Z < 16.0)

    def raio(p, concava):
        if vivo(p) or p.Z > 43.0 and p.Y > 64.0 or (Y_L1[0] - 1 < p.Y < 48.0 and p.X > X_TORRE[1]) \
                or (p.X > 62.0 and abs(p.Y - Y_L2[1]) < 0.1):       # quinas abertas: raio não muda nada
            return 0.0
        if p.X > 54.0 and abs(p.Y - Y_L2[0]) < 0.1:
            return 0.0                                # bloco da lente 2: só chanfro em cima
        if p.Y > 60.0 and p.X < 20.0:                 # nervuras de trás: rasas
            return 2.0 if concava else 1.0
        if concava:
            return 2.0 if p.Z > 40.0 else R_INTERNO   # em cima, entre o bloco da lente 1 e a viga, só cabe 2
        if p.Y < 0:
            return R_CANTO if p.Z < 14.0 else 2.0     # barra; coluna da placa do motor
        return 1.5

    def chanfro(p, n):
        def nivel(z):
            return abs(p.Z - z) < 0.1

        if nivel(Z_BOT):
            return CH_MESA
        if nivel(rl.RL["z_rotor"]):                   # assentos da placa do motor: planos até a borda
            return 0.0
        if vivo(p) or n.Z < 0 or p.Z < 10.0:          # por baixo e na aba do pé não faz diferença
            return 0.0
        if nivel(Z_L2):                               # paredes finas do canal da garra: pouco ou nada
            return CH_MESA if p.X > X_L2 + 1.0 and Y_L2[0] + 0.1 < p.Y < Y_L2[1] + 0.1 else 0.0
        # encontros com a torre: o chanfro morreria numa quina interna e abriria a malha
        if (nivel(ef.MM["open_z"][0]) and p.X > 15.0 or nivel(Z_PAREDE) and (p.Y > 50.0 or p.X < 48.0 and p.Y > 30.0)
                or 40.0 < p.Z < 50.0 and p.X < 36.0 and p.Y > Y_L1[1] + 0.5):
            return 0.0
        return CHANFRO

    lado, falhas = round_edges(lado, V(0, 0, 1), raio)
    lado, f2 = chanfra(lado, chanfro)
    if falhas or f2:
        print(f"⚠ base óptica: {len(falhas)} raio(s) e {len(f2)} chanfro(s) não aplicados", file=sys.stderr)
        if os.environ.get("VERBOSO"):
            print(*falhas, *f2, sep="\n", file=sys.stderr)
    return lado


def _lado_direito(d, P, xm, z_lente, z_front, y_encosto):
    """Sólidos do lado +X: ligação com a barra, bloco da lente 2, parede inclinada, torre e bloco da lente 1."""
    C2, Cb = P["l2"], P["bm"]
    k2 = (Cb.Z - C2.Z) / (Cb.Y - C2.Y)

    def z_leque(y):                                   # altura livre acima do leque 2
        return C2.Z + (y - C2.Y) * k2 + FOLGA_FEIXE

    # borda do leque 2 (com folga) em planta: x = x0 - m·(y - 41)
    m, x0 = 0.483, 43.6

    def x_dentro(y):
        return max(X_TORRE[0], x0 - m * (y - 41.0))

    def x_fora(y):
        return max(X_FORA, x_dentro(y) + PAREDE)

    y0 = Y_L2[1]                                      # a parede nasce atrás da lente 2
    yi = 41.0 + (x0 - X_TORRE[0]) / m                 # onde a face de dentro fica reta
    y_r = 41.0 + (x0 + PAREDE - X_FORA) / m           # e onde a de fora fica reta
    y_g = y0 + 8.0                                    # o bloco da lente 2 morre na parede em cunha
    x_aba = x_fora(y0) + PE[0]
    parede = [(x_dentro(y0), y0), (x_fora(y0), y0), (X_FORA, y_r), (X_FORA, Y_BACK), (X_TORRE[0], Y_BACK),
              (X_TORRE[0], yi)]
    torre = [(X_TORRE[0], Y_L1[0]), (X_TORRE[1], Y_L1[0]), (X_TORRE[1], Y_BACK), (X_TORRE[0], Y_BACK)]
    aba = [(x_dentro(y0), y0), (x_aba, y0), (X_FORA + PE[0], y_r), (X_FORA + PE[0], Y_BACK),
           (X_TORRE[0], Y_BACK), (X_TORRE[0], yi)]
    bloco2 = [(X_L2, Y_L2[0]), (X_OUT, Y_L2[0]), (X_OUT, y0), (x_aba, y0), (x_fora(y_g), y_g),
              (x_dentro(y_g), y_g), (x_dentro(y0), y0), (X_L2, y0)]
    ligacao = [(62.5, 6.0), (X_OUT, 6.0), (X_OUT, 21.0), (X_L2, 21.0), (X_L2, 15.5)]
    y_a, y_b = Y_L1
    # bloco da lente 1: por baixo acompanha o leque; abaixo de Z_PAREDE alcança a parede inclinada
    lente1 = _yz_prism([(y_a, z_leque(y_a)), (y_b, z_leque(y_b)), (y_b, z_lente), (y_a, z_lente)], X_L1, X_TORRE[1])
    y_t = min(y_b, C2.Y + (Z_PAREDE - FOLGA_FEIXE - C2.Z) / k2)       # onde o leque passa do topo da parede
    apoio1 = _yz_prism([(y_a, z_leque(y_a)), (y_t, z_leque(y_t))] + ([(y_t, Z_PAREDE)] if y_t == y_b else [])
                       + [(y_a, Z_PAREDE)], X_L1 + 1.0, x_fora(y_a))
    contorno = _xy_prism([(0, y_a), (x_fora(y_a), y_a), (X_FORA, y_r), (X_FORA, y_b), (0, y_b)], 0, 100)
    tor = _xy_prism(torre, Z_BOT, z_lente)
    leque = _yz_prism([(0.0, -50.0), (0.0, z_leque(0.0)), (yi, z_leque(yi)), (yi, -50.0)], 0.0, x0)
    fora_leque = _xy_prism([(0, y_a - 1), (x_dentro(y_a - 1), y_a - 1), (X_TORRE[0], yi), (0, yi)], 0, 100)
    tor = tor.cut(leque.intersect(fora_leque).solids()[0])       # o leque passa por baixo da torre
    return [
        _box(xm, X_OUT, y_encosto, Y_L2[0] + 1.0, Z_BOT, z_front),
        _xy_prism(ligacao, Z_BOT, Z_LIG),
        _xy_prism(bloco2, Z_BOT, Z_L2),
        _xy_prism(parede, Z_BOT, rl.RL["z_rotor"]),
        _xy_prism(parede, Z_BOT, Z_PAREDE).intersect(_box(0, 200, y_a, 200, 0, 100)).solids()[0],
        rl.base_rotor(Z_BOT)[0],
        _xy_prism(aba, Z_BOT, Z_BOT + PE[1]),
        tor, lente1, apoio1.intersect(contorno).solids()[0],
    ]


def parts(d=None):
    d = dict(lb.BR, **(d or {}))
    P = _path(d)
    C1, Cb, Cfm = P["l1"], P["bm"], P["fm"]
    n_fm, c_fm = _frame(P["n_fm"])
    refs, fm = refs_opticas(d)
    xm = fm["w"] / 2.0 + 0.25
    z_lente = max((C + V(0, 0, 4.0 * abs(_frame(n)[1].Z))).Z for C, n in ((C1, P["ax1"]), (Cb, P["n_bm"]))) + 4.0

    # barra da frente: por trás acompanha o espelho final, na frente tem chanfro de 45°
    lo, hi = (Cfm + n_fm * (-1.05) + c_fm * u for u in (-4.55, 4.5))
    inc = (hi.Z - lo.Z) / (hi.Y - lo.Y)
    y_ponta, z_front = hi.Y - PONTA, hi.Z
    perfil = [(Y_FRONT, Z_BOT), (-2.0, Z_BOT), (-2.0, Z_JANELA), (lo.Y + (Z_JANELA - lo.Z) / inc, Z_JANELA),
              (y_ponta, z_front - PONTA * inc), (y_ponta, z_front), (Y_FRONT + CH_FRENTE, z_front), (Y_FRONT, z_front - CH_FRENTE)]
    solidos = [_yz_prism(perfil, 0.0, X_OUT)] + _lado_direito(d, P, xm, z_lente, z_front, -2.0)
    meio = _box(0, X_OUT, Y_FRONT, Y_BACK, Z_BOT, 100)
    # tirante entre os blocos da lente 1: fecha o quadro em cima; ponte de 50 mm, sem suporte
    solidos.append(_box(0.0, X_L1 + 2.0, Y_L1[0], Y_L1[0] + 4.0, z_lente - 4.5, z_lente))
    solidos += [s for t in ef.base_soma(Y_BACK, X_TORRE[1], Z_BOT, z_lente) for s in ([t & meio] if t & meio else [])]
    lado = _suaviza(solidos[0].fuse(*solidos[1:]).clean()).fuse(rl.base_rotor(Z_BOT)[1])
    corpo = lado.fuse(lado.mirror(Plane.YZ)).fuse(*rl.base_laser(Z_BOT)).clean()

    # funções ópticas, depois de suavizar: apoio de baixo do espelho final, assentos e furos
    apoios = []
    piso = _box(-X_OUT, X_OUT, Y_FRONT, Y_BACK, Z_BOT, 40.0)
    for s in (-1, 1):
        x0, x1 = sorted((s * ao.FM_LIVRE, s * (xm + 0.5)))
        a = _local_box(Cfm, n_fm, c_fm, x0, x1, -1.05, 1.8, -7.0, -4.55).intersect(piso).solids()[0]
        apoios += [a, _box(x0, x1, -2.0, min(a.bounding_box().max.Y, 1.2), Z_BOT, Z_BOT + 1.7)]
    w2 = refs[2]["w"] / 2 + 0.25
    cortes = [_box(*sorted((s * (X_L2 - 1.0), s * w2)), Y_L2[0] - 1.0, 21.0, Z_LABIO, 60.0) for s in (-1, 1)]
    corpo = corpo.fuse(*apoios).cut(*cortes, *ef.base_corta(Y_BACK), *ao.base_corta(refs, fm), *rl.base_corta())
    corpo = corpo.fuse(*ao.base_soma(refs, fm)).clean()
    return [("LSU_BaseOptica_print", _tilt(corpo), "print")]


def main():
    out = os.path.join(RAIZ, "build", "b123d")
    os.makedirs(out, exist_ok=True)
    nome, sh, _ = parts()[0]
    bb = sh.bounding_box()
    print(f"{nome}: válida={sh.is_valid} sólidos={len(sh.solids())} vol={sh.volume:.1f} mm³ "
          f"caixa={bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} z={bb.min.Z:.1f}..{bb.max.Z:.1f}")
    export_step(sh, os.path.join(out, "base_optica.step"))
    export_stl(sh, os.path.join(out, "base_optica.stl"))
    print(f"==> {out}/base_optica.step, .stl")


if __name__ == "__main__":
    main()
