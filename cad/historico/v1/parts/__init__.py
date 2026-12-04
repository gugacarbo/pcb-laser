"""Biblioteca de componentes do PCB Laser para FreeCAD (geometria de catálogo).

Módulos:
    profiles       perfil 2020 B-type rasgo 6
    linear_motion  trilho MGN12, carro MGN12H, fuso T8, porca, acoplador, KP08
    motors         NEMA17
    fasteners      cantoneira 2020, porca T M5, parafuso ISO 7380 M5, junta em L

Ao editar no console do FreeCAD, remova os módulos do cache antes de reimportar:
    for k in [k for k in sys.modules if k == "parts" or k.startswith("parts.")]:
        del sys.modules[k]
"""
from . import _util, profiles, linear_motion, motors, fasteners  # noqa: F401
