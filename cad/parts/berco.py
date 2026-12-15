"""Berço da LSU da v2: pilares impressos nas longarinas e chapa de alumínio (coordenadas absolutas).

    pilares(P, g, cy0, cy1, z_cb) -> (peças, fixações M5, info)   info: post_ys, post_x, xo, h_p
    chapa(P, g, ...)              -> forma (sem as janelas do monitor e do medidor de foco)
    parts()                       -> para `make peca P=berco` (calcula a LSU para achar as cotas)

cy0..cy1: extensão em Y das colunas da LSU (+ 4 mm); z_cb: fundo da chapa = topo dos pilares.
"""
import FreeCAD as App
import Part

from . import fasteners
from ._util import rounded_box

V = App.Vector


def pilares(P, g, cy0, cy1, z_cb):
    e, xb, fy, ew = (g[k] for k in ('e', 'xb', 'fy', 'ew'))
    fix, out = [], []
    pl, pw = P["post_l"], P["post_wall"]
    post_y = (cy0 + 2.0, min(cy1 - 4.0, fy - ew - 2.0) - pl)   # frente 2 mm da borda: +4 invadia o monitor de potência sob a chapa
    post_ys = post_y if P["post_back"] else post_y[:1]    # só a frente, se não houver pilares de trás
    h_p = z_cb
    pwd = P["post_w"]
    xo = xb + e / 2                                   # face de fora da longarina
    post_x = xo + pwd / 2                             # centro do pilar (insertos / chapa)
    for side, sgn in (("L", -1), ("R", 1)):
        for tag, py0 in zip("FB", post_ys):
            x0 = xo if sgn > 0 else -xo - pwd
            # casca leve: parede de dentro (M5 na longarina) + 2 laterais + tampo; aberto por fora e
            # embaixo (acesso aos M5). Os insertos ficam em ressaltos Ø11 pendurados no tampo.
            ps, pt = P["post_side"], P["post_top"]
            post = Part.makeBox(pwd, pl, h_p, V(x0, py0, 0))
            wx0 = x0 + pw if sgn > 0 else x0
            post = post.cut(Part.makeBox(pwd - pw, pl - 2 * ps, h_p - pt, V(wx0, py0 + ps, 0)))
            # janela na parede de dentro, acima da longarina (as laterais levam a carga)
            wz0, wz1 = e + 6.0, h_p - pt - 14.0
            if wz1 - wz0 > 6:
                win = rounded_box(x0, x0 + pwd, py0 + ps + 4.0, py0 + pl - ps - 4.0, wz0, wz1, 3.0, axis="X")
                post = post.cut(win.cut(Part.makeBox(pwd - pw, pl, h_p, V(wx0, py0, 0))))
            for yy in (py0 + 10.0, py0 + pl - 10.0):
                post = post.fuse(Part.makeCylinder(5.5, 12.0, V(sgn * post_x, yy, z_cb - 12.0)))
            for yy in (py0 + 10.0, py0 + pl - 10.0):
                post = post.cut(Part.makeCylinder(2.75, pw, V(sgn * xo, yy, e / 2), V(sgn, 0, 0)))
                fix.append(fasteners.slot_screw_washer(V(sgn * xo, yy, e / 2), V(sgn, 0, 0), V(0, 1, 0),
                                                       12.0, pw))
                post = post.cut(Part.makeCylinder(3.2, 10.0, V(sgn * post_x, yy, z_cb - 10.0)))   # inserto M5
            out.append((f"Post_{side}{tag}_print", post.removeSplitter(), "print"))
    # coluna que nasce na cabeceira do motor (mesma peça): por fora da longarina, do chão até a chapa
    return out, fix, dict(post_ys=post_ys, post_x=post_x, xo=xo, h_p=h_p, pl=pl)


def chapa(P, g, z_cb, cy0, cy1, cw, post_ys, post_x, base_holes, col_x=0.0, col_y=0.0):
    sy, fy, edb = (g[k] for k in ('sy', 'fy', 'edb'))
    ct, pl = P["cradle_t"], P["post_l"]
    ccw, cmw = P["cap_col_w"], P["cap_mid_w"]
    plate = Part.makeBox(2 * cw, cy1 - cy0, ct, V(-cw, cy0, z_cb))
    plate = plate.cut(Part.makeBox(P["scan_len"] + 20, 10, ct, V(-(P["scan_len"] + 20) / 2, sy - 5, z_cb)))
    for sgn in (-1, 1):
        for py0 in post_ys:
            for yy in (py0 + 10.0, py0 + pl - 10.0):
                plate = plate.cut(Part.makeCylinder(2.75, ct, V(sgn * post_x, yy, z_cb)))
        if ccw > 0:
            plate = plate.cut(Part.makeCylinder(2.75, ct, V(sgn * col_x, col_y, z_cb)))
    if cmw > 0:
        plate = plate.cut(Part.makeCylinder(2.75, ct, V(0, fy - edb / 2, z_cb)))
    for x, y in base_holes:
        plate = plate.cut(Part.makeCylinder(1.7, ct, V(x, y, z_cb)))
    return plate


def referencias_lsu(P, g):
    """Cotas que o berço tira da LSU: fundo da chapa, colunas (compounds) e furos delas."""
    from . import lsu_brother
    from ._util import moved
    sy, z_exit = g["sy_lsu"], g["z_exit"]
    lparts, _ = lsu_brother.brother_parts(P["scan_len"], g["lsu_d"])
    z_low = next(moved(s, 0, sy, z_exit).BoundBox.ZMin for n, s, _, _ in lparts if n == "LSU_Case_print")
    z_ct = z_low - P["cradle_clear"]
    brackets, base_holes = [], []
    for sgn in (-1, 1):
        cols = lsu_brother.standoffs(sgn, z_ct - z_exit, P["lsu_shim"])
        brackets.append(Part.makeCompound([moved(c, 0, sy, z_exit) for c, _ in cols]))
        base_holes += [(x, sy + y) for _, (x, y) in cols]
    return z_ct - P["cradle_t"], brackets, base_holes


def parts(d=None):
    import mvp_params
    P = dict(mvp_params.P, **(d or {}))
    g = mvp_params.derivadas(P)
    z_cb, brackets, base_holes = referencias_lsu(P, g)
    yb_all = [b.BoundBox for b in brackets]
    cy0, cy1 = min(b.YMin for b in yb_all) - 4.0, max(b.YMax for b in yb_all) + 4.0
    out, _, info = pilares(P, g, cy0, cy1, z_cb)
    cw = max(b.XMax for b in yb_all) + 4.0
    out.append(("LSU_Cradle", chapa(P, g, z_cb, cy0, cy1, cw, info["post_ys"], info["post_x"], base_holes), "alu"))
    return out
