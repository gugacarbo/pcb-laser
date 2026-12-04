"""Cabeceiras impressas da v2 (frente: 608 + anel; trás: motor + micro chave) e a micro chave.

    cabeceira(P, g, front) -> (forma, fixações M5)   g = mvp_params.derivadas(P)
    micro_chave(g)         -> (compound, cores por face)
    parts()                -> para `make peca P=cabeceira`

Coordenadas absolutas da máquina (as cabeceiras ficam em y = 0 e y = fy).
"""
import os

import FreeCAD as App
import Part

from . import fasteners
from ._util import poly_face, round_edges, rounded_box

V = App.Vector
VENDOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")


def top_screw(x, y, z_face, seat, length=12.0):
    """M5 DIN 912 + arruela, vertical, numa porca T no rasgo de cima da longarina (rasgo ao longo de Y)."""
    return fasteners.slot_screw_washer(V(x, y, z_face), V(0, 0, 1), V(0, 1, 0), length, seat)


def furos_motor(sz):
    """Centros (x, z) dos 4 M3 do NEMA17 (31 mm)."""
    return [(sx * 15.5, sz + szz * 15.5) for sx in (-1, 1) for szz in (-1, 1)]


def cabeceira(P, g, front):
    """Cabeceira da frente (front=True) ou de trás. Devolve (forma, [(parafuso, porca T, arruela)])."""
    e, xb, xin, fy, ew, edf, edb, end_h, z_rod, sz, seat, es_xc, es_zs, es_yb, es_pilot = (g[k] for k in ('e', 'xb', 'xin', 'fy', 'ew', 'edf', 'edb', 'end_h', 'z_rod', 'sz', 'seat', 'es_xc', 'es_zs', 'es_yb', 'es_pilot'))
    fix = []

    def motor_holes():
        return furos_motor(sz)

    def es_pocket(sgn):
        """Rebaixo da micro chave num lado (sgn): corpo, canal dos fios e pilotos. A alavanca fica toda
        fora da face (es_stickout >= 5,4: o corpo rente à face), sem rebaixo próprio."""
        c_, yf = 0.2, fy - edb
        y_pins = es_yb + 6.125 + 1.0                 # 1 mm além da ponta dos terminais (solda)
        def box(xa, xb_, ya, yb_, za):
            x0, x1 = sorted((sgn * xa, sgn * xb_))
            return Part.makeBox(x1 - x0, yb_ - ya, end_h - za + 1.0, V(x0, ya, za))
        cuts = [box(es_xc - 6.5 - c_, es_xc + 6.5 + c_, yf - 1.0, y_pins, es_zs - c_),          # corpo
                box(es_xc - 2.0, es_xc + 2.0, y_pins - 0.5, fy + 1.0, es_zs + 1.0)]             # fios
        cuts += [Part.makeCylinder(0.8, es_pilot, V(sgn * (es_xc + hx), es_yb + 1.9, es_zs - es_pilot))
                 for hx in (-3.5, 3.5)]
        return cuts

    def end_piece(front):
        ed = edf if front else edb
        y0 = 0.0 if front else fy - ed
        wy0 = 0.0 if front else fy - ew
        def prism(x0, x1, z0, z1):                    # perfil XZ extrudado na profundidade
            return Part.makeBox(x1 - x0, ed, z1 - z0, V(x0, y0, z0))

        wing_h = P["wing_h"] if P["end_style"] == "skeleton" else end_h - e
        bits = [Part.makeBox(e, ew, wing_h, V(sgn * xb - e / 2, wy0, e)) for sgn in (-1, 1)]
        if P["end_style"] == "solid":
            bits.append(prism(-xin, xin, 0, end_h))
        else:
            # Esqueleto: a carga que manda (empuxo do fuso / esquadro) flete a peça em Y;
            # a rigidez vem da altura total de material em cada X, então ficam uma viga
            # embaixo, uma banda em cima, os ombros (varão + encosto na longarina) e o cubo.
            hb, ht = (P["end_beam"], P["end_top"]) if front else (P["end_beam_back"], P["end_top_back"])
            xs = P["rod_x"] - 9.0                       # começo do ombro (parede de 5 mm no varão)
            bits += [prism(-xin, xin, 0, hb), prism(-xin, xin, end_h - ht, end_h)]
            for sgn in (-1, 1):
                bits.append(prism(min(sgn * xs, sgn * xin), max(sgn * xs, sgn * xin), 0, end_h))
            if front:
                # cubo do 608: trapézio (mais largo embaixo), as janelas ao lado ficam inclinadas
                # como as do bloco do motor na de trás
                ht_, hb_ = P["hub_r"], P["hub_r"] + P["hub_flare"]
                pts = [(-hb_, 0.0), (hb_, 0.0), (ht_, end_h), (-ht_, end_h)]
                bits.append(poly_face([(x, y0, z) for x, z in pts]).extrude(V(0, ed, 0)))
            else:
                mh = P["motor_hw"]
                gb, gt = P["motor_grow_bot"], P["motor_grow_top"]               # parede em volta dos rebaixos dos M3
                # bloco do motor com rampas suaves nas pontas (em vez de degrau vivo)
                rb, rt = P["motor_ramp"] * gb, P["motor_ramp"] * gt
                pts = ([(-mh - rb, 0.0), (-mh, -gb), (mh, -gb), (mh + rb, 0.0)] if gb > 0
                       else [(-mh - P["motor_ramp"] * 3.5, 0.0), (mh + P["motor_ramp"] * 3.5, 0.0)])   # mesmo flanco
                pts += ([(mh + rt, end_h), (mh, end_h + gt), (-mh, end_h + gt), (-mh - rt, end_h)] if gt > 0
                        else [(mh + P["motor_ramp"], end_h), (-mh - P["motor_ramp"], end_h)])   # mesmo flanco
                bits.append(poly_face([(x, y0, z) for x, z in pts]).extrude(V(0, ed, 0)))
                if P["endstop"]:
                    # ressalto sob o rebaixo da micro chave (dos dois lados), do flanco do bloco do
                    # motor até o ombro: a banda de cima (8 mm) sozinha seria cortada pelo rebaixo.
                    # Desce 3 mm além dos pilotos dos M2; embaixo dele fica a janela, como na frente
                    zb_ = es_zs - es_pilot - 3.0
                    for sgn in (-1, 1):
                        bits.append(prism(min(sgn * 26.0, sgn * xs), max(sgn * 26.0, sgn * xs), zb_, end_h))
        # orelhas internas: encostam na face de dentro da longarina, na altura do perfil, no
        # comprimento da aba que passa do corpo; 1 M5 horizontal no rasgo de dentro. Com a aba
        # (rasgo de cima) o canto fica preso em dois planos: segura o esquadro da base
        et = P["ear_t"]
        # A orelha vai até a ponta da aba e é unida a ela por um esquadro triangular no canto
        # (de x = xin - et, z = e até x = xin, z = e + wing_h): aba + orelha viram um L só.
        # A face inclinada fica fora do bloco do LM8LUU (x <= rod_x + blk_w/2 = xin - et)
        ey0, ey1 = (y0 + ed, wy0 + ew) if front else (wy0, y0)
        if P["inner_ear"]:
            for sgn in (-1, 1):
                bits.append(Part.makeBox(et, ey1 - ey0, e, V(xin - et if sgn > 0 else -xin, ey0, 0)))
                tri = [(sgn * (xin - et), e), (sgn * xin, e), (sgn * xin, e + wing_h)]
                bits.append(poly_face([(x, ey0, z) for x, z in tri]).extrude(V(0, ey1 - ey0, 0)))
        if P["feet"]:
            # pé integrado: a cabeceira pega a ponta da longarina por cima (aba), por baixo
            # (apoio) e por dentro (corpo) e desce foot_h. Só os cantos descem: o miolo fica
            # foot_h acima do chão (economiza filamento e a máquina não manca)
            fh, fw_ = P["foot_h"], P["foot_wall"]
            for sgn in (-1, 1):
                fb = P["foot_block"]
                bits.append(prism(min(sgn * (xin - fb), sgn * xin), max(sgn * (xin - fb), sgn * xin), -fh, 0.0))
                x0 = xb - e / 2 if sgn > 0 else -xb - e / 2 - fw_
                bits.append(Part.makeBox(e + fw_, ew, fh, V(x0, wy0, -fh)))              # apoio
                if fw_ > 0:                                                              # parede de fora
                    xw = xb + e / 2 if sgn > 0 else -xb - e / 2 - fw_
                    bits.append(Part.makeBox(fw_, ew, fh + e + wing_h, V(xw, wy0, -fh)))
        body = bits[0].fuse(bits[1:]).removeSplitter()
        si = P["shoulder_in"]
        if si > 0:                                      # degrau aba/ombro mais perto dos varões
            for sgn in (-1, 1):
                x0 = xin - si if sgn > 0 else -xin
                body = body.cut(Part.makeBox(si, fy + 2.0, end_h, V(x0, -1.0, e + P["wing_h"])))
            body = body.removeSplitter()
        ri = P["end_r_in"]
        if P["end_style"] == "skeleton":                # janela no ombro, abaixo do varão
            for sgn in (-1, 1):
                wx0, wx1 = P["rod_x"] - 4.0, xin - 7.0
                wz0, wz1 = P["end_beam"] if front else P["end_beam_back"], z_rod - 9.0 - 3.0
                if wx1 - wx0 > 6 and wz1 - wz0 > 6:
                    body = body.cut(rounded_box(min(sgn * wx0, sgn * wx1), max(sgn * wx0, sgn * wx1),
                                                y0 - 1, y0 + ed + 1, wz0, wz1, ri))

        # canto vertical onde a aba e o pé passam do corpo (aba mais funda que o corpo)
        y_in = y0 + ed if front else y0
        def radius_z(m, concave):
            if not concave or abs(m.y - y_in) > 0.01:
                return 0.0
            ok = abs(abs(m.x) - xin) < 0.01
            return P["end_r_root"] if ok and m.z < 0 else 0.0     # só nos pés (na aba ele embolava no R9,8)
        if ew > ed and P["end_r_root"] > 0:
            body, bad = round_edges(body, V(0, 0, 1), radius_z)
            for r, pt in bad:
                print(f"  aviso: cabeceira {'frente' if front else 'trás'}: raiz da aba R{r} em "
                      f"x={pt.x:.1f} z={pt.z:.1f} ficou viva")

        # arredonda o perfil (arestas paralelas a Y). O encaixe da longarina fica vivo.
        def radius(m, concave):
            ax = abs(m.x)
            if xin - 0.01 <= ax <= xin + e + 0.01 and -0.01 <= m.z <= e + 0.01:
                return 0.0                              # canto onde a longarina encosta
            if concave and abs(ax - (xin - P["shoulder_in"])) < 0.01 and abs(m.z - (e + P["wing_h"])) < 0.01:
                return P["wing_gusset"]                 # canto aba/ombro
            if concave and P["feet"] and abs(ax - (xin - P["foot_block"])) < 0.01 and abs(m.z) < 0.01:
                return P["foot_r"]                      # canto pé/viga
            if P["feet"] and m.z < -P["foot_h"] + 0.01:
                return 0.0                              # sola do pé: fica reta (pastilhas)
            if not front and max(P["motor_grow_bot"], P["motor_grow_top"]) > 0 and (
                    m.z < 0.01 or m.z > end_h - 0.01) and ax < P["motor_hw"] + P["motor_ramp"] * 3.5 + 0.01:
                return 0.0                              # rampas do bloco do motor: ângulos abertos, ficam assim
            return ri if concave else P["end_r_out"]
        body, bad = round_edges(body, V(0, 1, 0), radius)
        for r, pt in bad:
            print(f"  aviso: cabeceira {'frente' if front else 'trás'}: canto R{r} em "
                  f"x={pt.x:.1f} z={pt.z:.1f} ficou vivo")
        # pontas das abas e dos pés (além do corpo): quinas arredondadas em vez de caixa crua.
        # Ficam vivas as arestas que encostam na longarina (z = 0 e z = e).
        y_end = wy0 + ew if front else wy0
        re_ = P["wing_tip_r"]
        def tip_z(m, concave):
            return re_ if not concave and abs(m.y - y_end) < 0.01 else 0.0
        def tip_x(m, concave):
            return re_ if (not concave and abs(m.y - y_end) < 0.01
                           and (m.z > e + 0.01 or m.z < -0.01)) else 0.0
        if re_ > 0:
            for ax_, fn in ((V(0, 0, 1), tip_z), (V(1, 0, 0), tip_x)):
                body, bad = round_edges(body, ax_, fn)
                for r, pt in bad:
                    print(f"  aviso: cabeceira {'frente' if front else 'trás'}: ponta R{r} em "
                          f"x={pt.x:.1f} z={pt.z:.1f} ficou viva")
        for sgn in (-1, 1):                          # varões (furo passante)
            body = body.cut(Part.makeCylinder(4.0, ed, V(sgn * P["rod_x"], y0, z_rod), V(0, 1, 0)))
            # trava do varão: inserto M3 x 4 no topo + prisioneiro M3x6 apertando o varão
            gx, gy = sgn * P["rod_x"], y0 + ed / 2
            body = body.cut(Part.makeCylinder(2.0, 4.5, V(gx, gy, end_h - 4.5)))
            body = body.cut(Part.makeCylinder(1.6, end_h - 4.5 - z_rod, V(gx, gy, z_rod)))
            wc = P["wing_cb_wall"] + 5.5             # centro do M5: parede + raio do rebaixo Ø11
            for yy in (wy0 + wc, wy0 + ew - wc):      # M5 nas abas -> rasgo de cima
                body = body.cut(Part.makeCylinder(2.75, end_h - e, V(sgn * xb, yy, e)))
                body = body.cut(Part.makeCylinder(5.5, end_h, V(sgn * xb, yy, e + seat)))   # arruela Ø10
                fix.append(top_screw(sgn * xb, yy, e, seat))
            if P["inner_ear"]:                        # M5 da orelha interna -> rasgo de dentro
                yc = (ey0 + ey1) / 2
                body = body.cut(Part.makeCylinder(2.75, et, V(sgn * (xin - et), yc, e / 2), V(sgn, 0, 0)))
                fix.append(fasteners.slot_screw_washer(V(sgn * xin, yc, e / 2), V(-sgn, 0, 0), V(0, 1, 0),
                                                       12.0, et))
        if front:
            # 608 no lado de dentro + furo do fuso
            body = body.cut(Part.makeCylinder(5.5, ed, V(0, y0, sz), V(0, 1, 0)))
            body = body.cut(Part.makeCylinder(11.1, 7.0, V(0, ed - 7.0, sz), V(0, 1, 0)))
            # anel de trava de fora: rebaixo Ø18 pela frente até o 608 (o anel encosta na pista de dentro);
            # o parafuso do anel é apertado por um furo Ø4 que desce do topo
            body = body.cut(Part.makeCylinder(9.0, ed - 7.0, V(0, 0, sz), V(0, 1, 0)))
            body = body.cut(Part.makeCylinder(2.0, end_h - sz, V(0, (ed - 7.0) / 2 - 0.5, sz)))
        else:
            # acoplador dentro da cabeceira; motor na face de trás (4 M3, 31 mm)
            body = body.cut(Part.makeCylinder(12.0, ed, V(0, y0, sz), V(0, 1, 0)))
            # M3 + arruela por dentro: rebaixo de 7 mm (cabeça embutida), motor_flange de plástico sob a arruela
            mf = P["motor_flange"]
            for x, z in motor_holes():
                c = V(x, y0, z)
                body = body.cut(Part.makeCylinder(1.7, ed, c, V(0, 1, 0)))
                body = body.cut(Part.makeCylinder(P["motor_cb_d"] / 2, ed - mf, c, V(0, 1, 0)))
            if P["endstop"]:
                for sgn in (-1, 1):                   # rebaixo nos dois lados (chave na esquerda)
                    for cut in es_pocket(sgn):
                        body = body.cut(cut)
        return body

    return end_piece(front), fix


def micro_chave(g):
    """Micro chave (STEP em cad/vendor) no lugar, com cor por face. Devolve (compound, cores)."""
    es_xc, es_zs, es_yb = (g[k] for k in ('es_xc', 'es_zs', 'es_yb'))
    # micro chave na cabeceira de trás (fios junto do motor), acionada pelo bloco do LM8LUU
    # da esquerda no fim do curso de trás (home em +Y). A alavanca gira no plano do corpo,
    # então a chave fica DEITADA num rebaixo aberto em cima e na face de dentro (es_pocket),
    # com o rolete para -Y e para fora (x ≈ -40,5, dentro do bloco, x >= 36). Presa por
    # 2 M2x10 autoatarraxantes de cima; os terminais apontam para trás e um canal leva os
    # fios até a face de trás
    es_shape = Part.Shape()
    es_shape.read(os.path.join(VENDOR, "limit_switch_l1.step"))
    es_shape.rotate(V(0, 0, 0), V(0, 0, 1), 180)  # STEP: alavanca em +y, rolete em +x
    # partes com cor própria (no STEP o corpo é um sólido só): terminais, base cinza,
    # botão vermelho, corpo preto e a alavanca de aço. Regiões em y do STEP (já girado: -y)
    def yband(y0, y1):
        return Part.makeBox(60, y1 - y0, 60, V(-30, -y1, -30))
    es_body = max(es_shape.Solids, key=lambda x: x.Volume)
    es_lever = min(es_shape.Solids, key=lambda x: x.Volume)
    es_parts = [
        (es_body.cut(yband(-20, -0.80)).cut(yband(3.45, 20)), (0.07, 0.07, 0.075)),   # corpo
        (es_body.common(yband(-3.26, -0.80)), (0.62, 0.62, 0.60)),                  # base cinza
        (es_body.common(yband(3.45, 20)), (0.80, 0.05, 0.04)),                      # botão
        (es_body.common(yband(-20, -3.26)), (0.70, 0.70, 0.72)),                    # terminais
        (es_lever, (0.80, 0.81, 0.83)),                                             # alavanca
    ]
    es_cols, es_solids = [], []
    for part, col in es_parts:
        part = part.copy()
        part.translate(V(-es_xc, es_yb, es_zs))
        es_solids.append(part)
        es_cols += [col + (1.0,)] * len(part.Faces)
    return Part.makeCompound(es_solids), es_cols


def parts(d=None):
    import mvp_params
    P = dict(mvp_params.P, **(d or {}))
    g = mvp_params.derivadas(P)
    out = [("End_Front_print", cabeceira(P, g, True)[0], "print"),
           ("End_Back_print", cabeceira(P, g, False)[0], "print")]
    if P["endstop"]:
        out.append(("Endstop_Switch", micro_chave(g)[0], "black"))
    return out
