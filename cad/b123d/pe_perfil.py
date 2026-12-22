"""Pé deslizante para o rasgo inferior do perfil 2020 B-type (build123d; porta de cad/parts/pe_perfil.py)."""
import math


from _comum import box, cyl, extrude, poly_face, rounded_box


def pe(folga=0.2, comprimento=20.0, altura=8.0):
    """Sola em z=-altura..0; lingueta em T no rasgo, eixo longitudinal Y.

    folga é a distância nominal por lado; a inserção ocorre pela ponta do perfil.
    """
    if not 0 < folga < 0.8 or comprimento <= 4 or altura <= 4.7:
        raise ValueError('dimensões ou folga inválidas')
    meia_gola = 3.1 - folga
    meia_cabeca = 5.5 - folga
    pontos = [(-meia_gola, 0), (meia_gola, 0),
              (meia_gola, 1.8 + folga), (meia_cabeca, 1.8 + folga),
              (meia_cabeca, 3.0 - folga), (2.8 - folga, 6.1 - folga * 2),
              (-2.8 + folga, 6.1 - folga * 2), (-meia_cabeca, 3.0 - folga),
              (-meia_cabeca, 1.8 + folga), (-meia_gola, 1.8 + folga)]
    lingueta = extrude(poly_face([(x, 0, z) for x, z in pontos]), (0, comprimento, 0))
    base = rounded_box(-10, 10, 0, comprimento, -altura, 0, 2, axis="Z")
    corpo = base.fuse(lingueta).clean()
    furo = cyl(1.7, altura + 6.1, (0, comprimento / 2, -altura))
    rebaixo = cyl(3.75, 4.7, (0, comprimento / 2, -altura))
    z_topo = 6.1 - folga * 2
    raio = 5.7 / math.sqrt(3)
    hexagono = [(raio * math.cos(math.radians(30 + 60 * i)),
                 comprimento / 2 + raio * math.sin(math.radians(30 + 60 * i)),
                 z_topo - 2.5) for i in range(6)]
    porca = extrude(poly_face(hexagono), (0, 0, 2.5))
    # Abre as laterais estreitas no topo; a parte inferior sextavada impede a rotação.
    abertura = box(20, 2 * raio, 1.1,
                   (-10, comprimento / 2 - raio, z_topo - 1.1))
    return corpo.cut(furo.fuse(rebaixo).fuse(porca).fuse(abertura)).clean()


def borracha(comprimento=20.0, altura=8.0):
    """Borracha adesiva de 2 mm, com acesso central ao parafuso."""
    if comprimento <= 4:
        raise ValueError('comprimento inválido')
    pad = rounded_box(-10, 10, 0, comprimento, -altura - 2, -altura, 2, axis="Z")
    return pad.cut(cyl(4, 2, (0, comprimento / 2, -altura - 2))).clean()


def parts(d=None):
    return [('Foot_Profile_print', pe(**(d or {})), 'print')]
