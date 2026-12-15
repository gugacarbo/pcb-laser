"""Base óptica única impressa da LSU (LSU_BaseOptica_print).

Chassi óptico rígido monolítico em quadro fechado, simétrico em X e assentado
continuamente no piso da carcaça (`inner`), sem vigas finas, gaps ou sobras
desnecessárias, projetado para máxima rigidez contra vibração do rotor:

- bloco frontal (`y = -20..-2,5`, alinhado à frente do berço do motor) fundido
  em um único prisma YZ contínuo ao encosto traseiro do espelho final, com
  largura superior limpa em `±64 mm` (alinhada à lente 2) e extensão inferior
  (`z <= 14,5`) até `±71,5 mm` apenas na altura do espelho final;
- paredes laterais contínuas do piso ao topo com face externa reta em `±64 mm`
  de `y = -20` até logo após a lente 2 (`y = 29,5`), estreitando em diagonal
  limpa diretamente aos cantos frontais do bloco traseiro (`y = 42,4`, `±50 mm`)
  sem pontas nem degraus;
- plataformas laterais maciças sob a região do motor (`y = -20..17,5`,
  `x = ±25..64`, topo nivelado em `ZT`, fundo em `z = 18` acima do leque 2),
  sem buracos e deixando a lente 2 (`y >= 19,4`) livre para inserção por cima;
- berço do motor do polígono em U nivelado em `pcb_bot` (trilhos em `x = ±25..34`,
  `y = -20..17,5` + travessa frontal sem gap sob a PCB);
- bloco traseiro com topo único nivelado (`z_rear_top`) unindo paredes laterais
  altas, pilares do espelho do fundo, parede traseira encostada atrás do espelho
  sem fresta e pórtico suspenso da lente 1 sobre o leque 2.

Saída no frame de saída (inclinada 5°), como `brother_parts`: quem chama
translada para `(0, sy, z_exit)`.
"""
import math

import FreeCAD as App
import Part

from . import lsu_brother as lb
from ._util import poly_face, placed

V = App.Vector

PLATE_TOP = lb.Z0 - 24.0       # topo mínimo do quadro base (23,3 mm no frame da carcaça)
FLOOR_ZL = -52.0               # abaixo do piso mais baixo (aparado por `inner`)
Y_FRONT = -20.0                # frente da base (alinhada à frente do berço do motor)
Y_BACK = 76.0                  # fundo da parede traseira (atrás do espelho do fundo)
Z_FLOOR = FLOOR_ZL + lb.Z0     # z inferior auxiliar (aparado por `inner`)


def _rotYZ(v3, deg):
    a = math.radians(deg)
    return V(0, v3.y * math.cos(a) - v3.z * math.sin(a), v3.y * math.sin(a) + v3.z * math.cos(a))


def _path(d):
    """Centros, eixos/normais e direção de saída de cada óptica (frame da carcaça)."""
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


def parts(d=None):
    d = dict(lb.BR, **(d or {}))
    P = _path(d)

    # pré-cálculo das alturas de topo das ópticas para nivelar faces sem degraus
    C1, C2, Cb = P["l1"], P["l2"], P["bm"]
    n1, c1 = _frame(P["ax1"])
    n2, c2 = _frame(P["ax2"])
    nb, cb = _frame(P["n_bm"])
    up1 = c1 if c1.z > 0 else -c1
    up2 = c2 if c2.z > 0 else -c2
    upb = cb if cb.z > 0 else -cb
    z1_top = C1.z + 4.0 * up1.z
    z2_top = C2.z + 5.0 * up2.z + 2.5 * abs(n2.z)
    zb_top = Cb.z + 4.0 * upb.z
    z_rear_top = max(z1_top, zb_top)   # topo único nivelado para Lens1, BackMirror e paredes traseiras
    ZT = max(PLATE_TOP, z2_top)        # topo do quadro nivelado à borda superior da Lens2 (~23,5 mm)
    y1_0, y1_1 = 42.4, 54.6            # faixa em Y do pórtico da Lens1 (>=2 mm de parede no rasgo)

    # vãos (mesma conta de brother_parts)
    opt = lb.optica(d)
    p_exit = V(0, opt["exit_y"], 0.0)
    p1 = (P["l1"] - P["poly"]).Length
    p2 = (P["bm"] - P["l1"]).Length
    p3 = (P["l2"] - P["bm"]).Length
    p4 = (P["fm"] - P["l2"]).Length
    path_tot = p1 + p2 + p3 + p4 + (p_exit - P["fm"]).Length + opt["focus"]

    def span(path):
        return d["scan_full"] * path / path_tot + 16.0

    w1, wb, w2 = span(p1), span(p1 + p2), span(p1 + p2 + p3)
    wfm = span(p1 + p2 + p3 + p4)

    # cavidade interna da caixa (mesma construção de brother_parts), para aparar tudo
    inner_f = poly_face([(0, y, z + lb.Z0) for y, z in lb.PROFILE]).makeOffset2D(-d["wall"])
    inner = inner_f.extrude(V(d["x_right"] - d["x_left"] - 2 * d["wall"], 0, 0))
    inner.translate(V(d["x_left"] + d["wall"], 0, 0))

    # cotas principais do chassi (simétrico em X)
    xm = wfm / 2.0 + 0.25          # parede interna do batente do espelho final (~69,34)
    xe = wfm / 2.0 + 2.40          # largura externa das pontas do espelho final (~71,49)
    x_mid_in, x_mid_out = 55.0, 64.0     # lateral frontal/média reta (alinha com Lens2, 2 mm livre da DriverPlatform)
    x_back_in, x_back_out = 42.0, 50.0   # lateral traseira (2 mm livre do Carriage, 4 mm do Pedestal)
    y_mot1 = 17.5                        # borda traseira do berço do motor e da plataforma (livre da Lens2 em y>=19,4)
    y_l2_end = 29.5                      # logo após a Lens2 (y<=27,3): início da diagonal limpa para o bloco traseiro

    solids = []
    slots = []

    # --- 1. Bloco frontal + berço traseiro do espelho final (prisma YZ único, sem fendas) ---
    n_fm, Cfm = P["n_fm"], P["fm"]
    _, c_fm = _frame(n_fm)
    p_back_lo = Cfm + n_fm * (-1.05) + c_fm * (-4.55)
    p_back_hi = Cfm + n_fm * (-1.05) + c_fm * 4.5
    z_win_clear = 5.8
    t_lo = (z_win_clear - p_back_lo.z) / (p_back_hi.z - p_back_lo.z)
    y_at_win = p_back_lo.y + t_lo * (p_back_hi.y - p_back_lo.y)
    z_fm_top = ZT                      # topo da extensão do espelho final nivelado à face superior ZT

    # corpo principal (largura limpa ±64 mm até ZT, sem bochechas laterais)
    front_yz = [
        (Y_FRONT, Z_FLOOR),
        (-2.5, Z_FLOOR),
        (-2.5, z_win_clear),
        (y_at_win, z_win_clear),
        (p_back_hi.y, p_back_hi.z),
        (p_back_hi.y, ZT),
        (Y_FRONT, ZT),
    ]
    solids.append(_yz_prism(front_yz, -x_mid_out, x_mid_out))

    # extensão inferior do berço do espelho final até as pontas (±71,5), só na altura do espelho
    fm_ext_yz = [
        (-8.0, Z_FLOOR),
        (-2.5, Z_FLOOR),
        (-2.5, z_win_clear),
        (y_at_win, z_win_clear),
        (p_back_hi.y, p_back_hi.z),
        (p_back_hi.y, z_fm_top),
        (-8.0, z_fm_top),
    ]
    solids.append(_yz_prism(fm_ext_yz, -xe, xe))

    # batentes laterais + apoios inferiores nas pontas do espelho final (fora da janela ±68,0)
    def fm_box(x0, x1, v0, v1, w0, w1):
        return _local_box(Cfm, n_fm, c_fm, x0, x1, v0, v1, w0, w1)

    for s in (-1, 1):
        xa, xb = sorted((s * xm, s * xe))
        xc, xd = sorted((s * 68.3, s * xm))
        solids.append(fm_box(xa, xb, -5.0, 1.8, -6.2, 4.5))
        solids.append(fm_box(xc, xd, -1.05, 1.8, -6.2, -4.55))

    # --- 2. Paredes laterais contínuas do piso ao topo (alinhadas sem pontas) ---
    for s in (-1, 1):
        # extensão lateral inferior unindo a ponta do espelho final à parede da Lens2 (z <= z_fm_top)
        fm_wing_pts = [
            (s * xe, -2.5),
            (s * xe, 6.5),
            (s * x_mid_out, 10.5),
            (s * x_mid_out, 21.0),
            (s * x_mid_in, 21.0),
            (s * x_mid_in, 19.0),
            (s * 62.5, 7.5),
            (s * xm, 5.9),
            (s * xm, -2.5),
        ]
        if s < 0:
            fm_wing_pts.reverse()
        solids.append(_xy_prism(fm_wing_pts, Z_FLOOR, z_fm_top))

        # tampa superior lisa do bloquinho da ponta do espelho final (acima do espelho z=13,3 -> elimina o entalhe)
        fm_cap_pts = [
            (s * x_mid_out, -2.5),
            (s * xe, -2.5),
            (s * xe, 6.5),
            (s * x_mid_out, 10.5),
        ]
        if s < 0:
            fm_cap_pts.reverse()
        solids.append(_xy_prism(fm_cap_pts, p_back_hi.z + 0.2, z_fm_top))

        # parede lateral principal (piso até ZT): fecha lateral em ±64 desde y=7,5 até Lens2 e diagonal ao fundo
        wall_pts = [
            (s * x_mid_out, 7.5),
            (s * x_mid_out, y_l2_end),
            (s * x_back_out, y1_0),
            (s * x_back_out, Y_BACK),
            (s * x_back_in, Y_BACK),
            (s * x_back_in, 50.0),
            (s * 44.5, y1_0),
            (s * x_mid_in, y_l2_end),
            (s * x_mid_in, 19.0),
            (s * 62.5, 7.5),
        ]
        if s < 0:
            wall_pts.reverse()
        solids.append(_xy_prism(wall_pts, Z_FLOOR, ZT))

        # plataforma lateral maciça sem buracos (une bloco frontal, trilho do motor e longarina da Lens2)
        # face externa reta em ±64 de Y_FRONT até y_l2_end; fundo em z=18 acima do leque 2
        deck_pts = [
            (s * 25.0, -2.5),
            (s * x_mid_out, -2.5),
            (s * x_mid_out, 19.5),
            (s * x_mid_in, 19.5),
            (s * x_mid_in, y_mot1),
            (s * 25.0, y_mot1),
        ]
        if s < 0:
            deck_pts.reverse()
        solids.append(_xy_prism(deck_pts, 18.0, ZT))

        # parede lateral traseira alta (y = y1_0..Y_BACK): nivelada em z_rear_top
        # no lado +X recua para x_back_in + 0,5 (42,5 mm) para encaixar o laser mais para dentro da peça
        if s > 0:
            pts_hi = [
                (x_back_in - 2.0, y1_0),
                (x_back_in + 0.5, y1_0),
                (x_back_in + 0.5, Y_BACK),
                (x_back_in - 2.0, Y_BACK),
            ]
            solids.append(_xy_prism(pts_hi, 31.0, z_rear_top))
        else:
            pts_hi = [
                (-44.5, y1_0),
                (-x_back_out, y1_0),
                (-x_back_out, Y_BACK),
                (-x_back_in, Y_BACK),
                (-x_back_in, 50.0),
            ]
            pts_hi.reverse()
            solids.append(_xy_prism(pts_hi, ZT - 1.0, z_rear_top))

    # --- 3. Parede traseira inteiriça encostada atrás do BackMirror (sem fresta, nivelada em z_rear_top) ---
    p_bm_lo = Cb + nb * (-1.25) + upb * (-4.0)
    p_bm_hi = Cb + nb * (-1.25) + upb * ((z_rear_top - (Cb.z + nb.z * (-1.25))) / upb.z)
    rear_yz = [
        (p_bm_lo.y, Z_FLOOR),
        (Y_BACK, Z_FLOOR),
        (Y_BACK, z_rear_top),
        (p_bm_hi.y, z_rear_top),
        (p_bm_lo.y, p_bm_lo.z),
    ]
    solids.append(_yz_prism(rear_yz, -x_back_out, x_back_in + 0.5))

    # --- 4. Berço do rotor / MotorPCB (U contínuo nivelado em pcb_bot, sem gap frontal) ---
    m0, m1, mz = d["motor_pcb"]
    pcb_bot = mz + lb.Z0 - 1.6      # 35,7 mm
    for s in (-1, 1):
        xa, xb = sorted((s * 25.0, s * 34.0))
        solids.append(_box(xa, xb, Y_FRONT, y_mot1, ZT - 1.0, pcb_bot))
    solids.append(_box(-25.0, 25.0, Y_FRONT, -13.0, ZT - 1.0, pcb_bot))

    # --- 5. Suporte da Lens2 (rasgo embutido na longarina lateral, topo nivelado em ZT) ---
    for s in (-1, 1):
        sx0, sx1 = sorted((s * (x_mid_in - 1.0), s * (w2 / 2.0 + 0.25)))
        slots.append(_local_box(C2, n2, c2, sx0, sx1, -(5.0 / 2 + 0.25), 5.0 / 2 + 0.25, -5.0, 8.0))

    # --- 6. Suporte do BackMirror (pilares fundidos à parede traseira e longarinas) ---
    xb_in = 34.0                   # engaste de 3,25 mm nas pontas do espelho; >3 mm livre dos leques
    for s in (-1, 1):
        xa, xb = sorted((s * xb_in, s * (x_back_in + 1.0)))
        solids.append(_box(xa, xb, 64.5, Y_BACK, Z_FLOOR, z_rear_top))
        sx0, sx1 = sorted((s * (xb_in - 1.0), s * (wb / 2.0 + 0.25)))
        slots.append(_local_box(Cb, nb, cb, sx0, sx1, -(2.0 / 2 + 0.25), 2.0 / 2 + 0.25, -4.0, 8.0))

    # --- 7. Pórtico da Lens1 (suspenso sobre o leque 2, apoiado nas longarinas altas) ---
    x1_in = 25.0                   # engaste de 3,64 mm na lente; >2 mm livre do leque 1
    p_bm, p_fm = P["bm"], P["fm"]
    slope2 = (p_bm.z - p_fm.z) / (p_bm.y - p_fm.y)

    def z_beam2(y):
        return p_fm.z + (y - p_fm.y) * slope2

    z1_lo0 = z_beam2(y1_0) + 2.5   # ~29,1 mm (em y=42,4)
    z1_lo1 = z_beam2(y1_1) + 1.8   # ~33,8 mm (em y=54,6)
    l1_yz = [(y1_0, z1_lo0), (y1_1, z1_lo1), (y1_1, z_rear_top), (y1_0, z_rear_top)]
    for s in (-1, 1):
        xa, xb = sorted((s * x1_in, s * (x_back_in + 0.5 if s > 0 else 45.5)))
        solids.append(_yz_prism(l1_yz, xa, xb))
        sx0, sx1 = sorted((s * (x1_in - 1.0), s * (w1 / 2.0 + 0.25)))
        slots.append(_local_box(C1, n1, c1, sx0, sx1, -(7.0 / 2 + 0.25), 7.0 / 2 + 0.25, -4.0, 8.0))

    # --- 8. Berço integrado do laser 405 nm (sela + canal do módulo) e do espelho frontal 45° ---
    py_l, pz_l = d["poly"]
    ya_l = py_l + d.get("ld_off", 6.0)
    za_l = pz_l + lb.Z0
    xm_l = d.get("fold_x", 51.0)
    ys_l = d.get("fold_slit_y", 30.0)
    zb_l = za_l - 4.0                           # fundo da sela de alumínio (36,0 mm)
    y_sad0 = ys_l + 0.5                         # após a fenda de 0,5 mm (30,5 mm)
    y_sad1 = y_sad0 + 6.0 + 30.0                # comprimento da sela (36,0 mm -> 66,5 mm)
    # berço superior sob toda a sela alinhado à lateral externa x_mid_out (64 mm, sem degrau)
    solids.append(_box(x_back_in, x_mid_out, y_sad0, y_sad1, 31.0, zb_l))
    # apoio inferior contínuo do berço até o piso (face externa coplanar em x_mid_out = 64 mm)
    solids.append(_box(x_back_out, x_mid_out, y_l2_end, y_sad1, Z_FLOOR, 31.5))
    solids.append(_box(x_back_in, x_mid_out, 50.0, y_sad1, Z_FLOOR, 31.5))
    # canal central rebaixado para o cilindro Ø12 do módulo (desce até za_l - 6 = 34,0)
    slots.append(_box(xm_l - 6.2, xm_l + 6.2, y_sad0 - 0.5, y_sad1 + 1.0, za_l - 6.5, zb_l + 1.0))

    # suporte traseiro integrado do espelho frontal de 45° (nasce da plataforma direita)
    s2 = 1.0 / math.sqrt(2.0)
    u_fm = V(s2, s2, 0.0)
    v_fm = V(s2, -s2, 0.0)                      # aponta para trás da face refletora
    w_fm = V(0.0, 0.0, -1.0)                    # +w = para baixo
    C_fold = V(xm_l, ya_l, za_l)
    w_base = za_l - (ZT - 1.0)                  # desce até dentro da plataforma (z = ZT - 1)
    fold_back = Part.makeBox(11.0, 2.7, w_base + 4.5, V(-5.5, 0.80, -4.5))
    solids.append(placed(fold_back, C_fold, u_fm, v_fm, w_fm))
    fold_shelf = Part.makeBox(11.0, 4.25, 2.95, V(-5.5, -0.75, 6.05))
    solids.append(placed(fold_shelf, C_fold, u_fm, v_fm, w_fm))

    # fusão única + cortes dos rasgos + aparo pela cavidade interna
    shape = solids[0].multiFuse(solids[1:])
    if slots:
        shape = shape.cut(Part.makeCompound(slots))
    shape = shape.common(inner)
    shape = lb._tilt(shape.removeSplitter())
    return [("LSU_BaseOptica_print", shape, "print")]
