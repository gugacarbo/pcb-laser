"""Base óptica única impressa da LSU (LSU_BaseOptica_print).

Chassi óptico monolítico de alta rigidez construído com paredes contínuas e
rampas estruturais (sem degraus bruscos, buracos ou paredes finas), mantendo
apenas as posições e ângulos ópticos reais (motor/polígono, lentes 1/2, espelho traseiro e espelho final):

- contorno externo contínuo com rampas de amarração (`±71,5 mm` na frente,
  rampas simétricas do bloco da `Lens2` ao bloco traseiro em `X = ±42,5`; o
  laser 405 nm e o seu espelho de 45° não são suportados pela base) e fechamento
  traseiro amarrado em `Y = 74,0 mm`);
- fundo plano contínuo em `Z = 3,0 mm` (horizontal em relação à mesa, pronto
  para impressão 3D sem suportes e para fixação nos futuros suportes);
- plataformas laterais sob a PCB do motor com mísula inferior inclinada (ligação
  triangularizada ao bloco frontal para máxima rigidez contra vibração do rotor);
- cavidade interna acompanhando em rampa a divergência do `Beam_Fan_2`, com
  passagem livre da janela de saída e do `FocusPtr_Block_print`.

Saída no frame de saída (via `lb._tilt`, atualmente 0° / horizontal), como
`brother_parts`: quem chama translada para `(0, sy, z_exit)`.
"""
import math

import FreeCAD as App
import Part

from . import lsu_brother as lb
from ._util import poly_face, placed

V = App.Vector

X_OUT = 71.5          # meia-largura externa frontal (143 mm total, alinhada às pontas do espelho final)
Y_FRONT = -14.0       # face frontal reta (cobre todo o motor do polígono e 13 mm na frente do espelho final)
Y_BACK = 74.0         # face traseira reta (4,2 mm maciço atrás do espelho traseiro)
Y_CHANF = 14.0        # início da rampa lateral reta (71,5, 14) -> (42,5, Y_BACK), sem quina em y = 29,5
Z_BOT = 3.0           # plano inferior único (acima da chapa LSU_Cradle, plano para impressão 3D)


def _rotYZ(v3, deg):
    a = math.radians(deg)
    return V(0, v3.y * math.cos(a) - v3.z * math.sin(a), v3.y * math.sin(a) + v3.z * math.cos(a))


def _path(d):
    """Centros, eixos/normais e direção de saída de cada óptica (frame interno)."""
    def H(y, zl):
        return V(0, y, zl + lb.Z0)

    def dir_(a, b):
        v = b - a
        v.normalize()
        return v

    p_poly, p_bm, p_fm = H(*d["poly"]), H(*d["back_mirror"]), H(*d["final_mirror"])
    d1, d2 = dir_(p_poly, p_bm), dir_(p_bm, p_fm)
    beam = V(0, -math.sin(math.radians(lb.TILT)), -math.cos(math.radians(lb.TILT)))
    n_bm = _rotYZ(d2 - d1, d.get("bm_tilt", 0.0))
    n_bm.normalize()
    n_fm = _rotYZ(beam - d2, d.get("fm_tilt", 0.0))
    n_fm.normalize()
    dout = d2 - n_fm * (2 * d2.dot(n_fm))
    return {
        "poly": p_poly, "bm": p_bm, "fm": p_fm,
        "l1": H(*d["lens1"]), "l2": H(*d["lens2"]),
        "ax1": _rotYZ(d1, d.get("l1_tilt", 0.0)),
        "ax2": _rotYZ(d2, d.get("l2_tilt", 0.0)),
        "n_bm": n_bm, "n_fm": n_fm, "dout": dout,
    }


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _xy_prism(pts, z0, z1):
    f = poly_face([(x, y, z0) for x, y in pts])
    return f.extrude(V(0, 0, z1 - z0))


def _yz_prism(pts, x0, x1):
    f = poly_face([(x0, y, z) for y, z in pts])
    return f.extrude(V(x1 - x0, 0, 0))


def _frame(n):
    """u = X, v = n, w = c = X x n (base destra). Retorna (n, c)."""
    n = V(0, n.y, n.z)
    n.normalize()
    return n, V(1, 0, 0).cross(n)


def _local_box(C, n, c, x0, x1, y0, y1, up0, up1):
    """Caixa no frame local (u=X, v=n, w=c); `up` = eixo local com z para cima."""
    z0, z1 = (up0, up1) if c.z > 0 else (-up1, -up0)
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    return placed(b, C, V(1, 0, 0), n, c)


def _aliviar(shape, wall=3.0, cell=17.0, floor=3.0, min_depth=5.0, min_area=40.0, manter=()):
    """Bolsões abertos por cima nas regiões maciças (economia de filamento sem pontes).

    Cada face de topo plana e grande é dividida numa grade de células `cell` x `cell` separadas
    por nervuras de `wall` mm. Para cada célula procura-se (bisseção) o fundo mais baixo em que
    o bolsão ainda fica a >= `wall` mm de qualquer outra superfície da peça (rasgos, cavidade do
    feixe, apoios) e a >= `floor` mm do fundo. Bolsões abertos por cima imprimem sem
    suporte; as nervuras em grade mantêm a rigidez de caixa. `manter`: retângulos (x0, x1, y0, y1)
    que ficam maciços (mais `wall` em volta), p.ex. sob a placa do motor do polígono."""
    zb = shape.BoundBox.ZMin
    tops = [f for f in shape.Faces
            if f.Surface.__class__.__name__ == "Plane" and f.BoundBox.ZLength < 1e-6 and f.Area > 300.0
            and f.normalAt(0, 0).z * (1 if f.Orientation == "Forward" else -1) > 0.99]
    pockets = []
    for f in tops:
        zt = f.BoundBox.ZMax
        try:
            inner = f.makeOffset2D(-wall)
        except Exception:
            continue
        bb, pitch = f.BoundBox, cell + wall
        x = bb.XMin + wall
        while x < bb.XMax:
            y = bb.YMin + wall
            while y < bb.YMax:
                r = Part.makePlane(cell, cell, V(x, y, zt)).common(inner)
                for x0, x1, y0, y1 in manter:
                    r = r.cut(Part.makePlane(x1 - x0 + 2 * wall, y1 - y0 + 2 * wall, V(x0 - wall, y0 - wall, zt)))
                y += pitch
                if not r.Faces or r.Area < min_area:
                    continue
                r = Part.makeCompound(r.Faces)
                folga = Part.makeCompound([ff.makeOffset2D(wall) for ff in r.Faces])

                def cabe(z):
                    h = zt - 0.5 - (z - wall)                  # até 0,5 mm abaixo do topo (o topo é aberto)
                    ex = folga.extrude(V(0, 0, h))
                    ex.translate(V(0, 0, (z - wall) - zt))
                    return ex.cut(shape).Volume < 1e-3

                lo, hi = zb + floor + wall, zt - min_depth
                if not cabe(hi):
                    continue
                for _ in range(6):
                    m = (lo + hi) / 2
                    if cabe(m):
                        hi = m
                    else:
                        lo = m
                pr = r.extrude(V(0, 0, zt - hi + 1.0))
                pr.translate(V(0, 0, hi - zt))
                pockets.append(pr)
            x += pitch
    return shape.cut(Part.makeCompound(pockets)).removeSplitter() if pockets else shape


def _para_impressao(shape, r_canto=4.0, ch_fundo=0.5):
    """Acabamento para FDM com o fundo (z = Z_BOT) na mesa: cantos verticais externos
    arredondados (menos empeno) e chanfro no contorno do fundo (pé de elefante). Se o OCC
    falhar em algum passo, mantém a forma anterior."""
    def _tenta(fn, sh):
        try:
            out = fn(sh)
            if out.isValid() and len(out.Solids) == 1:
                return out
        except Exception:
            pass
        return sh

    def cantos(sh):
        es = [e for e in sh.Edges
              if abs(e.BoundBox.ZMin - Z_BOT) < 1e-6 and e.BoundBox.ZLength > 20.0
              and e.BoundBox.XLength < 1e-6 and e.BoundBox.YLength < 1e-6
              and abs(abs(e.BoundBox.XMin) - X_OUT) < 1e-6 and abs(e.BoundBox.YMin - Y_FRONT) < 1e-6]
        return sh.makeFillet(r_canto, es) if es else sh

    def fundo(sh):
        bot = max((f for f in sh.Faces if abs(f.BoundBox.ZMax - Z_BOT) < 1e-6 and abs(f.BoundBox.ZMin - Z_BOT) < 1e-6),
                  key=lambda f: f.Area)
        return sh.makeChamfer(ch_fundo, bot.OuterWire.Edges)

    for fn in (cantos, fundo):
        shape = _tenta(fn, shape)
    return shape


def parts(d=None):
    d = dict(lb.BR, **(d or {}))
    P = _path(d)

    # frames locais das ópticas
    C1, C2, Cb, Cfm = P["l1"], P["l2"], P["bm"], P["fm"]
    n1, c1 = _frame(P["ax1"])
    n2, c2 = _frame(P["ax2"])
    nb, cb = _frame(P["n_bm"])
    n_fm, c_fm = _frame(P["n_fm"])
    up1 = c1 if c1.z > 0 else -c1
    upb = cb if cb.z > 0 else -cb

    # vãos ópticos (mesma conta de brother_parts)
    opt = lb.optica(d)
    p_exit = V(0, opt["exit_y"], 0.0)
    p1 = (C1 - P["poly"]).Length
    p2 = (Cb - C1).Length
    p3 = (C2 - Cb).Length
    p4 = (Cfm - C2).Length
    path_tot = p1 + p2 + p3 + p4 + (p_exit - Cfm).Length + opt["focus"]

    def span(path):
        return d["scan_full"] * path / path_tot + 16.0

    w1, wb, w2 = span(p1), span(p1 + p2), span(p1 + p2 + p3)
    wfm = span(p1 + p2 + p3 + p4)

    # níveis principais
    _, _, mz = d["motor_pcb"]
    z_main = mz + lb.Z0 - 1.6                              # 35,7 mm (fundo da PCB do motor)
    z_rear = max(C1.z + 4.0 * up1.z, Cb.z + 4.0 * upb.z)   # ~42,5 mm (topo nivelado traseiro)

    py_l, pz_l = d["poly"]
    za_l = pz_l + lb.Z0                                    # altura do feixe do laser (40,0 mm)

    # plano do leque 2 (BackMirror -> Lens2), + folga: limite inferior das faces sobre ele
    k2 = (Cb.z - C2.z) / (Cb.y - C2.y)

    def fan2_z(y, gap=1.4):
        return C2.z + (y - C2.y) * k2 + gap

    # cotas internas
    xm = wfm / 2.0 + 0.25                                  # batente lateral do espelho final (~68,94)
    x_l2_in = 55.0                                         # engaste lateral da Lens2 (meia-largura 58,60)
    x_rear = 42.5                                          # meia-largura do bloco traseiro alto (simétrico ±42,5)
    y_mot1 = 17.5                                          # fim do apoio do motor (livre da Lens2 em y >= 19,4)
    y_l2_0, y_l2_1 = 17.5, 29.5                            # faixa da Lens2 (alinhada a y_mot1, parede >= 1,7 mm)
    y_l1_0, y_l1_1 = 41.0, 56.0                            # faixa do pórtico da Lens1 (>= 3 mm em volta do rasgo)

    solids = []
    slots = []

    # --- 1. Bloco frontal + encosto do espelho final (largura total ±71,5, topo único em z_main) ---
    p_back_lo = Cfm + n_fm * (-1.05) + c_fm * (-4.55)
    p_back_hi = Cfm + n_fm * (-1.05) + c_fm * 4.5
    z_win_clear = 5.8
    t_lo = (z_win_clear - p_back_lo.z) / (p_back_hi.z - p_back_lo.z)
    y_at_win = p_back_lo.y + t_lo * (p_back_hi.y - p_back_lo.y)

    # sem apoio do motor (a planejar): o bloco frontal só sobe até o topo do encosto do espelho final
    z_front = p_back_hi.z
    front_yz = [
        (Y_FRONT, Z_BOT),
        (-2.0, Z_BOT),
        (-2.0, z_win_clear),
        (y_at_win, z_win_clear),
        (p_back_hi.y, p_back_hi.z),
        (p_back_hi.y, z_front),
        (Y_FRONT, z_front),
    ]
    solids.append(_yz_prism(front_yz, -X_OUT, X_OUT))

    # batentes laterais + apoio inferior das pontas do espelho final (fora da janela ±68,0)
    clip_bot = _box(-X_OUT, X_OUT, Y_FRONT, Y_BACK, Z_BOT, z_main)
    for s in (-1, 1):
        xa, xb = sorted((s * xm, s * X_OUT))
        solids.append(_box(xa, xb, -2.0, 6.5, Z_BOT, z_front))
        xc, xd = sorted((s * 66.5, s * (xm + 0.5)))   # >= 2,4 mm de largura (feixe útil até |x| ~60)
        fm_sup = _local_box(Cfm, n_fm, c_fm, xc, xd, -1.05, 1.8, -7.0, -4.55)   # 2,45 mm de espessura
        solids.append(fm_sup.common(clip_bot))
        # pé vertical sob a face traseira inclinada do apoio (tirava uma cunha de 1,5 mm junto ao fundo)
        bb = fm_sup.common(clip_bot).BoundBox
        solids.append(_box(min(xc, xd), max(xc, xd), -2.0, min(bb.YMax, 1.2), Z_BOT, Z_BOT + 1.8))

    # --- 2. Paredes laterais contínuas com rampas estruturais (sem degraus de 90°) ---
    # lado esquerdo (-X): parede única contínua do bloco frontal até o canto traseiro em rampa limpa
    # externa: (-71,5, 29,5) -> (-42,5, 74,0); interna acompanha o leque 2 em rampa (-55, 29,5) -> (-42,5, 48) -> (-42,5, 74)
    wall_L = [
        (-X_OUT, 6.0),
        (-X_OUT, Y_CHANF),
        (-x_rear, Y_BACK),
        (-x_rear, 48.0),
        (-x_l2_in, y_l2_1),
        (-x_l2_in, y_l2_0),
        (-62.5, 6.0),
    ]
    wall_L.reverse()
    wall_R = [(-x, y) for x, y in reversed(wall_L)]
    # paredes simétricas: altura total (z_main) até o início da Lens2; atrás dela o topo desce para
    # z_r_back, 0,5 mm sob o módulo 405 nm (que não é mais suportado pela base)
    z_r_back = za_l - 6.5 - 0.5                             # 33,0 mm
    for w in (wall_L, wall_R):
        solids.append(_xy_prism(w, Z_BOT, z_r_back))

    # --- 3. Plataformas laterais sob a PCB do motor com mísula inferior inclinada (rigidez vertical) ---
    # apoiam em L no bloco frontal e nas paredes laterais; mísula sobe de z = 19,0 em y = -2,5 até 26,0 em y_mot1
    k_fm = (C2.z - Cfm.z) / (C2.y - Cfm.y)                 # feixe Lens2 -> espelho final
    yb = p_back_hi.y
    zb = max(p_back_hi.z, Cfm.z + (yb - Cfm.y) * k_fm + 3.0)
    z_deck = min(zb + (y_mot1 - yb), z_main - 4.0)         # 45° (imprime sem suporte)
    deck_yz = [
        (-2.5, zb),
        (yb, zb),
        (yb + (z_deck - zb), z_deck),
        (y_mot1, z_deck),
        (y_mot1, z_main),
        (-2.5, z_main),
    ]
    # (plataformas do motor removidas: apoio do motor e do espelho 45° do laser serão planejados depois)

    # --- 4. Bloco traseiro simétrico (±x_rear = ±42,5 mm, topo nivelado em z_rear) ---
    # parede traseira: desce até Z_BOT em y >= 70,0 (livre do FocusPtr_Block_print em y <= 68,96)
    # e encosta sem fresta atrás do BackMirror acima de z = 12,0
    p_bm_lo = Cb + nb * (-1.25) + upb * (-4.0)
    p_bm_hi = Cb + nb * (-1.25) + upb * ((z_rear - (Cb.z + nb.z * (-1.25))) / upb.z)
    # maciço desde o fundo atrás e abaixo do espelho (o vão y < 70, z < 12 era do medidor de foco, removido)
    rear_yz = [
        (p_bm_lo.y, Z_BOT),
        (Y_BACK, Z_BOT),
        (Y_BACK, z_rear),
        (p_bm_hi.y, z_rear),
        (p_bm_lo.y, p_bm_lo.z),
    ]
    solids.append(_yz_prism(rear_yz, -x_rear, x_rear))

    # pilares laterais do BackMirror (engaste de 3,25 mm nas pontas do espelho)
    xb_in = 34.0
    for s in (-1, 1):
        xa, xb = sorted((s * xb_in, s * x_rear))
        solids.append(_box(xa, xb, 64.5, Y_BACK, 12.0, z_rear))
        sx0, sx1 = sorted((s * (xb_in - 1.0), s * (wb / 2.0 + 0.25)))
        slots.append(_local_box(Cb, nb, cb, sx0, sx1, -(2.0 / 2 + 0.25), 2.0 / 2 + 0.25, -4.0, 8.0))

    # pórtico suspenso da Lens1 (face inferior sobe de 30,5 para 33,2 mm, >= 1,4 mm de parede sob a lente)
    x1_in = 25.0
    z1_lo0, z1_lo1 = fan2_z(y_l1_0), fan2_z(y_l1_1)
    l1_yz = [
        (y_l1_0, z1_lo0),
        (y_l1_1, z1_lo1),
        (y_l1_1, z_rear),
        (y_l1_0, z_rear),
    ]
    side_hi_yz = [
        (y_l1_1, z1_lo1),
        (64.5, 37.0),
        (64.5, z_rear),
        (y_l1_1, z_rear),
    ]
    for s in (-1, 1):
        # parede lateral alta conectando o pórtico da Lens1 ao pilar do BackMirror sem degrau em X (|x| = 34..42,5)
        xa, xb = sorted((s * xb_in, s * x_rear))
        solids.append(_yz_prism(side_hi_yz, xa, xb))
        xa, xb = sorted((s * x1_in, s * x_rear))
        solids.append(_yz_prism(l1_yz, xa, xb))
        sx0, sx1 = sorted((s * (x1_in - 1.0), s * (w1 / 2.0 + 0.25)))
        slots.append(_local_box(C1, n1, c1, sx0, sx1, -(7.0 / 2 + 0.25), 7.0 / 2 + 0.25, -4.0, 9.5))

    # travessa sobre a Lens1: fecha os dois consoles num pórtico (não ficam mais em balanço só na parede);
    # rasgo da lente atravessa a travessa para a inserção continuar por cima
    z_br = z_rear + 4.0
    # pés verticais sob o pórtico da Lens1 e as paredes altas: o leque 2 estreita em direção ao
    # BackMirror (meia-largura ~42 em y = 41 -> ~31 em y = 64), então por fora dele o material desce
    # em parede vertical até o fundo, sem a face inclinada em balanço (1,5 mm de folga do leque)
    def fan2_half(y):
        return 42.1 - (y - 41.0) * 0.483

    for s in (-1, 1):
        # baixo (até z_r_back, sob o módulo 405 nm): do leque até a parede lateral (a rampa interna tinha ~3,6 mm de vão)
        lo = [(fan2_half(y_l2_1 + 6.0) + 1.5, y_l2_1 + 6.0), (x_l2_in, y_l2_1), (x_l2_in + 2.0, y_l2_1),   # ponta chanfrada (x_rear + 2.0, 48.0),
              (x_rear + 2.0, 64.5), (fan2_half(64.5) + 1.5, 64.5)]
        # alto (até z_rear): sob o pórtico e as paredes altas, sem passar de |x| = x_rear
        y_hi = 41.0 + (42.1 + 1.5 - x_rear) / 0.483             # onde a folga do leque cruza |x| = x_rear
        hi = [(x_rear, y_hi), (x_rear, 64.5), (fan2_half(64.5) + 1.5, 64.5)]
        for pts, z1 in ((lo, z_r_back), (hi, z_rear)):
            pts = [(s * x, y) for x, y in pts]
            if s < 0:
                pts.reverse()
            solids.append(_xy_prism(pts, Z_BOT, z1))

    # tampo contínuo da Lens1 até o bloco do BackMirror: fecha pórtico + paredes altas + bloco traseiro
    # num quadro (rigidez à torção; a distância Lens1 -> BackMirror não flexiona)
    solids.append(_box(-x_rear, x_rear, y_l1_0, Y_BACK, z_rear - 0.5, z_br))
    # rasgo do BackMirror atravessando o tampo (o espelho continua entrando por cima)
    slots.append(_local_box(Cb, nb, cb, -(wb / 2.0 + 0.25), wb / 2.0 + 0.25, -(2.0 / 2 + 0.25), 2.0 / 2 + 0.25, -4.0, 16.0))
    slots.append(_local_box(C1, n1, c1, -(x1_in - 0.5), x1_in - 0.5, -(7.0 / 2 + 0.25), 7.0 / 2 + 0.25, 2.0, 9.5))

    # --- 5. Rasgos da Lens2 (rasgo inclinado na altura da lente + canal vertical alinhado de inserção) ---
    for s in (-1, 1):
        sx0, sx1 = sorted((s * (x_l2_in - 1.0), s * (w2 / 2.0 + 0.25)))
        slots.append(_local_box(C2, n2, c2, sx0, sx1, -(5.0 / 2 + 0.25), 5.0 / 2 + 0.25, -5.0, 5.2))
        slots.append(_box(sx0, sx1, 19.1, 27.6, 21.5, z_main + 1.0))

    # fusão única + cortes dos rasgos + inclinação óptica (atualmente 0°)
    shape = solids[0].multiFuse(solids[1:])
    if slots:
        shape = shape.cut(Part.makeCompound(slots))
    m0, m1, _ = d["motor_pcb"]
    sob_pcb = (-35.0, 35.0, m0, m1)                          # placa do motor do polígono: apoio maciço (vibração)
    # rampa lateral reta: corta tudo que sobra fora da linha (±X_OUT, Y_CHANF) -> (±x_rear, Y_BACK)
    for s in (-1, 1):
        tri = [(s * X_OUT, Y_CHANF), (s * (X_OUT + 1.0), Y_CHANF), (s * (X_OUT + 1.0), Y_BACK + 1.0),
               (s * x_rear, Y_BACK + 1.0), (s * x_rear, Y_BACK)]
        if s < 0:
            tri.reverse()
        shape = shape.cut(_xy_prism(tri, Z_BOT - 1.0, z_br + 1.0))
    shape = shape.removeSplitter()
    # alívios simples e simétricos, abertos por cima (imprimem sem suporte), paredes e piso de 3 mm
    pockets = []
    for w in (wall_L, wall_R):
        # parede lateral atrás da Lens2: casca de 3 mm (bolsão = contorno recuado 3 mm)
        f = Part.Face(Part.makePolygon([V(x, y, Z_BOT + 3.0) for x, y in w] + [V(w[0][0], w[0][1], Z_BOT + 3.0)]))
        f = f.common(_box(-X_OUT, X_OUT, y_l2_1 + 3.0, Y_BACK, Z_BOT + 3.0, z_main).Faces[4]).Faces[0]
        inner = f.makeOffset2D(-3.0, join=2)
        pockets.append(inner.extrude(V(0, 0, z_r_back + 1.0 - (Z_BOT + 3.0))))
    shape = shape.cut(Part.makeCompound(pockets)).removeSplitter()
    shape = _para_impressao(shape)
    shape = lb._tilt(shape)
    return [("LSU_BaseOptica_print", shape, "print")]
