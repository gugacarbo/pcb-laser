"""Conjunto do diodo 405 nm que substitui o bloco LD + lente CO de 780 nm da LSU Brother
LU7176001 (chamado por lsu_brother.brother_parts; ver docs/design.md 6.5.1).

Eixo do feixe paralelo a X (sentido -X, para o polígono), em y = poly_y + ld_off e na
altura do polígono, que fica só ~7 mm abaixo da tampa. Por isso o dissipador não pode
abraçar o módulo por cima: é uma SELA de alumínio que envolve o módulo por baixo e pelos
lados até sad_above acima do eixo, com um parafuso sem cabeça M3 (ponta de nylon) de lado,
que trava o módulo e deixa girá-lo no eixo. O leque que desce do espelho do fundo ao
espelho final passa por baixo, então o pedestal só desce ao piso na ponta +X (ld_ped_x0 até
a parede) e o carro e a sela avançam em balanço por cima do leque.

Ajustes:
  - colimação: girar a lente rosqueada do módulo;
  - rotação do feixe elíptico: soltar o sem-cabeça e girar o módulo;
  - mira (altura e inclinação do feixe na face do polígono): 3 M3 com molas entre o carro
    e o pedestal (2 atrás, 1 na frente);
  - mira em XY e posição: furos oblongos do pedestal no piso da LSU;
  - largura do feixe: fenda de chapa 0,5 mm, trocável, na frente da sela.

Frame da carcaça da LSU (antes da inclinação de 5°): X = varredura, y ao longo da tampa a
partir da boca da janela, z perpendicular à tampa com a boca em 0 e a tampa em z0. Quem
chama passa a cavidade interna e inclina as peças junto com a LSU.
Posição ESTIMADA -- conferir na peça.
"""
import math

import FreeCAD as App
import Part

V = App.Vector

# Parâmetros (entram no dict da LSU; podem ser sobrescritos em brother_parts(d=...)).
LD = dict(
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


def parts(d, inner, z0):
    """Peças do conjunto: [(nome, shape, cor, transparência)].

    d: parâmetros da LSU + LD (usa poly, ld_*, lid_clear, ld); inner: sólido da cavidade
    interna da carcaça (o pedestal segue o piso); z0: tampa -> boca da janela.
    """
    k = d["ld"]
    py, pz = d["poly"]
    ya, za = py + d["ld_off"], pz + z0
    x0 = d["ld_x"]                                            # frente da fenda
    R = k["mod_d"] / 2
    if za + k["sad_above"] + d["lid_clear"] > z0:
        raise ValueError("sela do diodo bate na tampa: reduza sad_above")
    lid_top = z0 - d["lid_clear"]                             # teto útil sob a tampa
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
