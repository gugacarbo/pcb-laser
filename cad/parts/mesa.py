"""Mesa de alumínio, placa, esquadro de registro e presilhas da v2 (coordenadas absolutas).

    furos(P, g) -> dict(blk_holes, br_t, br_y0, br_ext, br_holes)   (blocos LM8LUU e suporte da porca)
    mesa(P, g)  -> [(nome, forma, chave_de_cor), ...]
    parts()     -> para `make peca P=mesa`
"""
import FreeCAD as App
import Part

from . import fasteners

V = App.Vector


def furos(P, g):
    tp = g["tp"]
    blk_holes = [(bx, by) for by in (-P["blk_hole_y"], P["blk_hole_y"]) for bx in (-9.5, 9.5)]
    br_t = 16.0
    br_y0 = tp - br_t / 2
    br_ext = 8.0                                      # topo do suporte alongado para a frente (-Y)
    br_holes = [(bx, by) for by in (4.5 - br_ext, br_t - 4.5) for bx in (-11.0, 11.0)]   # insertos do suporte da porca: fileiras a 15 mm
    return dict(blk_holes=blk_holes, br_t=br_t, br_y0=br_y0, br_ext=br_ext, br_holes=br_holes)


def mesa(P, g):
    tp, z_tb, z_board = (g[k] for k in ('tp', 'z_tb', 'z_board'))
    f = furos(P, g)
    blk_holes, br_y0, br_holes = f["blk_holes"], f["br_y0"], f["br_holes"]
    out = []
    table = Part.makeBox(P["table_x"], P["table_y"], P["table_t"], V(-P["table_x"] / 2, tp - P["table_y"] / 2, z_tb))
    # M3x8 DIN 7991 (escareado) por cima da mesa nos insertos dos blocos e do suporte da porca:
    # a cabeça fica 0,2 mm abaixo do topo, fora do caminho da placa. Comprimento 8 inclui a
    # cabeça: 5 mm de rosca no inserto de 5,7. Suporte
    # da porca: escareado oblongo ±1 mm em X (alinhar a porca ao fuso antes de apertar).
    zt = z_tb + P["table_t"]
    for sx in (-1, 1):
        for bx, dy in blk_holes:
            table = table.cut(fasteners.countersink_cut(V(sx * P["rod_x"] + bx, tp + dy, zt), P["table_t"]))
    for bx, by in br_holes:
        table = table.cut(fasteners.countersink_cut(V(bx, br_y0 + by, zt), P["table_t"], slot=1.0))
    t_pts = [(sx * P["rod_x"] + bx, tp + dy) for sx in (-1, 1) for bx, dy in blk_holes]
    t_pts += [(bx, br_y0 + by) for bx, by in br_holes]
    csk_sink = (fasteners.CSK_M3["top_d"] - fasteners.DIN7991[3.0]["head_d"]) / 2
    t_scr = []
    for x, y in t_pts:
        sc = fasteners.din7991(3.0, 8.0)
        sc.translate(V(x, y, zt - csk_sink))
        t_scr.append(sc)
    bx2, by2 = P["board_x"] / 2, P["board_y"] / 2
    clamp_x = (-P["clamp_x"], P["clamp_x"]) if P["board_clamps"] else ()
    for cx in clamp_x:                                # presilhas: rosca M3 na mesa (macho)
        table = table.cut(Part.makeCylinder(1.25, P["table_t"], V(cx, tp + by2 + 3.5, z_tb)))
    board = Part.makeBox(P["board_x"], P["board_y"], P["board_t"], V(-bx2, tp - by2, z_board))
    out.append(("Table", table, "table"))
    out.append(("PCB_Board", board, "pcb"))
    out.append(("Tbl_Scr_M3x8_DIN7991", Part.makeCompound(t_scr), "steel"))
    if P["registration"]:
        fh, fw, fl = P["board_t"] - 0.2, 5.0, 50.0
        x0, y0 = -bx2 - fw, tp - by2 - fw
        fence = Part.makeBox(fl + fw, fw, fh, V(x0, y0, z_board)).fuse(
            Part.makeBox(fw, fl + fw, fh, V(x0, y0, z_board))).removeSplitter()
        out.append(("Reg_Fence_print", fence, "print"))
    if clamp_x:
        # presilhas na borda de trás: apertam a placa contra a mesa (o esquadro dá o canto)
        ov, ct_ = P["clamp_overlap"], P["clamp_t"]
        yb = tp + by2                                 # borda de trás da placa
        cl, cs = [], []
        for cx in clamp_x:
            c = Part.makeBox(12.0, 7.0, P["board_t"] + ct_, V(cx - 6.0, yb, z_board)).fuse(
                Part.makeBox(12.0, ov, ct_, V(cx - 6.0, yb - ov, z_board + P["board_t"])))
            cl.append(c.removeSplitter().cut(Part.makeCylinder(1.7, 10.0, V(cx, yb + 3.5, z_board))))
            sc = fasteners.din912(3.0, 6.0)
            sc.translate(V(cx, yb + 3.5, z_board + P["board_t"] + ct_))
            cs.append(sc)
        out.append(("Reg_Clamp_print", Part.makeCompound(cl), "print"))
        out.append(("Reg_Clamp_Scr_M3x6_DIN912", Part.makeCompound(cs), "steel"))
    return out


def parts(d=None):
    import mvp_params
    P = dict(mvp_params.P, **(d or {}))
    return mesa(P, mvp_params.derivadas(P))
