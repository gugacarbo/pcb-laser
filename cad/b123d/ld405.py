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

Porta build123d de cad/parts/ld405.py. A antiga `parts` (montagem não dobrada) não é
chamada em lugar nenhum e não foi portada; a montagem usa `parts_direct`.
"""
import math

from build123d import Edge, Location, Plane, Solid, Wire
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopoDS import TopoDS

from _comum import V, X, Y, Z, box, compound, cone, cyl, placed, poly_face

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
def _rotacao(de, para):
    """Rotation(de, para) do FreeCAD: a menor rotação que leva `de` em `para` (gp_Trsf)."""
    u, v = V(de).normalized(), V(para).normalized()
    eixo = u.cross(v)
    t = gp_Trsf()
    if eixo.length < 1e-12:
        if u.dot(v) > 0:
            return t
        eixo = u.cross(X)                             # antiparalelos: 180° em torno de um perpendicular
        if eixo.length < 1e-12:
            eixo = u.cross(Y)
        ang = math.pi
    else:
        ang = math.atan2(eixo.length, u.dot(v))
    eixo = eixo.normalized()
    t.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(eixo.X, eixo.Y, eixo.Z)), ang)
    return t


def _place(sh, base, axis):
    """Forma feita com a haste em -Z a partir da origem -> haste ao longo de `axis`,
    face de apoio da cabeça em `base`."""
    mover = gp_Trsf()
    mover.SetTranslation(gp_Pnt(0, 0, 0), gp_Pnt(*tuple(V(base))))
    return _tr(sh, Location(mover.Multiplied(_rotacao((0, 0, -1), axis))))


def _tr(sh, m):
    """Cópia de `sh` transformada pelo `Location` m (aplicado por cima da posição atual)."""
    return sh.moved(m)


def _hexprism(af, h, z0=0.0):
    r = af / math.sqrt(3)
    pts = [V(r * math.cos(math.radians(60 * i + 30)), r * math.sin(math.radians(60 * i + 30)), z0)
           for i in range(7)]
    return Solid.extrude(poly_face(pts[:-1]), V(0, 0, h))


def _cyl(r, h, p=V(0, 0, 0), dr=Z):
    return cyl(r, h, p, dr)


def din912(L, d=3.0, dk=5.5, k=3.0, s=2.5):
    """Allen cabeça cilíndrica (DIN 912 / ISO 4762)."""
    head = _cyl(dk / 2, k).cut(_hexprism(s, k * 0.6, k * 0.4))
    return head.fuse(_cyl(d / 2, L, V(0, 0, -L))).clean()


def din7984(L, d=3.0, dk=5.5, k=2.0, s=2.0):
    """Allen cabeça baixa (DIN 7984)."""
    return din912(L, d, dk, k, s)


def din7985(L, d=2.0, dk=4.0, k=1.6):
    """Cabeça panela Phillips (DIN 7985 / ISO 7045)."""
    head = _cyl(dk / 2, k)
    for a in (X, Y):
        w = V(dk, 0.5, 0) if a == X else V(0.5, dk, 0)
        head = head.cut(box(w.X, w.Y, 0.8, V(-w.X / 2, -w.Y / 2, k - 0.8)))
    return head.fuse(_cyl(d / 2, L, V(0, 0, -L))).clean()


def st_pan(L, d=2.2, dk=4.2, k=1.6):
    """Autoatarraxante cabeça panela (DIN 7981 ST2,2), ponta cônica."""
    head = _cyl(dk / 2, k)
    shank = _cyl(d / 2, L - 1.0, V(0, 0, -(L - 1.0)))
    tip = cone(d / 2, 0.3, 1.0, V(0, 0, -(L - 1.0)), V(0, 0, -1))
    return head.fuse(shank, tip).clean()


def grub_nylon(L=4.0, d=3.0, s=1.5, tip=0.8):
    """Sem-cabeça (ISO 4026) com ponta de nylon; apoio = topo, ponta em -L."""
    body = _cyl(d / 2, L - tip, V(0, 0, -(L - tip))).cut(_hexprism(s, 1.5, -1.5))
    return body.fuse(_cyl(d / 2 - 0.4, tip, V(0, 0, -L))).clean()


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
        h = Edge.make_helix((L - wire) / n, L - wire, R)
        e = h.edges()[0]
        c = Wire.make_circle(wire / 2, Plane(origin=e @ 0, z_dir=e % 0))
        s = Solid.sweep(c, h, make_solid=True, is_frenet=True)
        s = s.translate(V(0, 0, wire / 2))
        if s.is_valid and s.volume > 0:
            return s
    except Exception:
        pass
    return _cyl(od / 2, L).cut(_cyl(od / 2 - wire, L))   # reserva: tubo


def route(pts, r):
    """Fio/cabo: cilindros entre os pontos + esferas nas dobras."""
    segs = []
    pts = [V(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        v = b - a
        if v.length > 1e-6:
            segs.append(cyl(r, v.length, a, v))
    segs += [Solid.make_sphere(r, Plane(origin=p)) for p in pts[1:-1]]
    return segs[0].fuse(*segs[1:]).clean() if len(segs) > 1 else segs[0]


def _box(x0, x1, y0, y1, z0, z1):
    return box(x1 - x0, y1 - y0, z1 - z0, (x0, y0, z0))


def _span(sh, x, y, zlo=-40.0, zhi=80.0):
    """Trechos de `sh` numa vertical em (x, y): [(z0, z1), ...] de baixo para cima."""
    linha = Edge.make_line(V(x, y, zlo), V(x, y, zhi))
    exp = TopExp_Explorer(BRepAlgoAPI_Common(linha.wrapped, sh.wrapped).Shape(), TopAbs_EDGE)
    trechos = []
    while exp.More():
        e = TopoDS.Edge(exp.Current())
        za, zb = (BRep_Tool.Pnt_s(f(e, True)).Z() for f in (TopExp.FirstVertex_s, TopExp.LastVertex_s))
        trechos.append((min(za, zb), max(za, zb)))
        exp.Next()
    return sorted(trechos)


# ------------------------------------------------------------------ conjunto
def beam(d, z0):
    """(origem, alvo) do feixe: da fenda até o ponto onde bate na face do polígono
    (face entre os vértices 0° e 60°, deslocada ld_off do centro)."""
    py, pz = d["poly"]
    r = d["poly_r"]
    y_a, z_a = py + d["ld_off"], pz + z0
    a0, a1 = V(r, 0, 0), V(r * 0.5, r * math.sqrt(3) / 2, 0)
    t_hit = d["ld_off"] / a1.Y
    x_hit = a0.X + (a1.X - a0.X) * t_hit
    from rotor_laser import _modulo_x
    return V(_modulo_x(d)[0], y_a, z_a), V(x_hit, y_a, z_a)


def parts_direct(d, z0):
    """Módulo do laser apontado direto para o polígono (feixe em -X): fenda, módulo Ø12, célula, lente e
    diodo. O carro, a chapa e a ferragem ficam em rotor_laser.py, que também dá as posições em X."""
    from rotor_laser import _modulo_x
    k = d["ld"]
    ya, za = d["poly"][0] + d["ld_off"], d["poly"][1] + z0
    xs, x0, x1 = _modulo_x(d)
    p = lambda x: V(x, ya, za)                         # noqa: E731
    out = []
    # fenda: chapa de 15 x 12 no rasgo do carro
    fenda = _box(xs, xs + k["slit_t"], ya - 7.5, ya + 7.5, za - 6.0, za + 6.0)
    out.append(("LSU_LD405_Slit", fenda.cut(_box(xs - 1.0, xs + 2.0, ya - k["slit_w"] / 2, ya + k["slit_w"] / 2,
                                                 za - k["slit_h"] / 2, za + k["slit_h"] / 2)), "steel", 0))
    mod = _cyl(k["mod_d"] / 2, k["mod_l"], p(x0), X)
    mod = mod.cut(_cyl(k["cell_d"] / 2, k["cell_l"] - k["cell_out"] + 2.0, p(x0), X)).cut(_cyl(2.0, k["mod_l"], p(x0), X))
    mod = mod.cut(_cyl(k["cap_d"] / 2 + 0.2, k["cap_h"] + k["flange_t"] + 0.4, p(x1 - k["cap_h"] - k["flange_t"] - 0.4), X))
    mod = mod.cut(_cyl(k["can_d"] / 2, k["flange_t"], p(x1 - k["flange_t"]), X))
    out.append(("LSU_LD405_Module", mod.clean(), "brass", 0))
    xc = x0 - k["cell_out"]
    xl = xc + k["cell_l"] - k["lens_t"] - 1.0
    cell = _cyl(k["cell_d"] / 2, k["cell_l"], p(xc), X).cut(_cyl(2.25, k["cell_l"], p(xc), X))
    cell = cell.cut(_cyl(k["lens_d"] / 2, k["lens_t"] + 1.0, p(xl), X))
    for s in (-1, 1):                                  # rasgos da chave de colimação
        cell = cell.cut(_box(xc, xc + 1.0, ya + s * 3.6 - 0.5, ya + s * 3.6 + 0.5, za - 4.5, za + 4.5))
    out.append(("LSU_LD405_LensCell", cell.clean(), "brass", 0))
    out.append(("LSU_LD405_Lens", _cyl(k["lens_d"] / 2, k["lens_t"], p(xl), X), "glass", 40))
    ld = _cyl(k["can_d"] / 2, k["flange_t"], p(x1 - k["flange_t"]), X)
    ld = ld.fuse(_cyl(k["cap_d"] / 2, k["cap_h"], p(x1 - k["flange_t"] - k["cap_h"]), X))
    for i, a in enumerate((90.0, 210.0, 330.0)):
        q = V(x1, ya + k["pin_pcd"] / 2 * math.cos(math.radians(a)), za + k["pin_pcd"] / 2 * math.sin(math.radians(a)))
        ld = ld.fuse(_cyl(k["pin_d"] / 2, 2.0 if i == 0 else k["pin_l"], q, X))
    out.append(("LSU_Laser405", ld.clean(), "steel", 0))
    return out
