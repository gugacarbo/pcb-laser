"""FEM das cabeceiras da v2 (CalculiX via FreeCAD FEM).

Monta o documento "fem_ends" com uma análise por peça a partir do modelo "mvp" aberto
(rode gen_mvp.py antes). Depois resolva cada análise no FreeCAD (FEM > Resolver) ou com
o MCP run_fem_analysis.

    exec(open("/home/gustavo/apps/pcb-laser/cad/analise/fem_cabeceiras.py").read())

Casos (500 N = motor travado / batida no fim do curso; em uso normal são ~5-10 N):
    frente: 500 N no fundo do alojamento do 608, para a frente (-Y)
    trás:   500 N nos 4 rebaixos dos M3 do motor (empuxo indo para o motor)
Engaste: face de baixo das abas, sobre as longarinas. O pico de tensão no canto vivo
aba/corpo junto do engaste é singularidade do modelo; leia a tensão fora dele.
Resultado (dez/2026, frente 15 mm / trás 16 mm, aba 32,5, ombro recuado 6): frente 13,9 MPa
fora do engaste / 0,72 mm; trás 12,6 MPa / 0,67 mm (PETG, E = 2 GPa).
Trás com orelhas internas e micro chave deitada (janelas reabertas sob o ressalto, 87,7 cm³):
14,2 MPa fora do engaste / 0,56 mm.
"""
import FreeCAD as App
import ObjectsFem
from femmesh.gmshtools import GmshTools

PETG = {"Name": "PETG", "YoungsModulus": "2000 MPa", "PoissonRatio": "0.38", "Density": "1270 kg/m^3"}
FORCE_N = 500.0
MESH = dict(max=2.5, min=0.8)


def _faces(shp, pred):
    out = []
    for i, f in enumerate(shp.Faces):
        if f.Surface.__class__.__name__ != "Plane":
            continue
        u0, u1, v0, v1 = f.ParameterRange
        if pred(f.normalAt(u0, v0), f.CenterOfMass, f):
            out.append(f"Face{i + 1}")
    return out


def setup(fd, tag, shp, load_pred):
    geo = fd.addObject("Part::Feature", "Geo_" + tag)
    geo.Shape = shp
    an = ObjectsFem.makeAnalysis(fd, "An_" + tag)
    an.addObject(ObjectsFem.makeSolverCalculiXCcxTools(fd, "Ccx_" + tag))
    mat = ObjectsFem.makeMaterialSolid(fd, "Mat_" + tag)
    mat.Material = PETG
    an.addObject(mat)
    fx = ObjectsFem.makeConstraintFixed(fd, "Fix_" + tag)
    fx.References = [(geo, _faces(shp, lambda n, c, f: abs(n.z + 1) < 1e-6 and abs(c.z - 20) < 1e-6
                                  and abs(c.x) > 70))]
    an.addObject(fx)
    lf = _faces(shp, load_pred)
    fo = ObjectsFem.makeConstraintForce(fd, "Load_" + tag)
    fo.References = [(geo, lf)]
    fo.Force = FORCE_N * 1000.0          # mN
    fo.Direction = (geo, [lf[0]])
    fo.Reversed = True
    an.addObject(fo)
    m = ObjectsFem.makeMeshGmsh(fd, "Mesh_" + tag)
    m.Shape = geo
    m.CharacteristicLengthMax, m.CharacteristicLengthMin = MESH["max"], MESH["min"]
    m.ElementOrder, m.SecondOrderLinear = "2nd", True      # evita jacobiano negativo
    an.addObject(m)
    GmshTools(m).create_mesh()
    print(tag, "engaste", fx.References[0][1], "carga", lf, "nós", m.FemMesh.NodeCount)


def main():
    mvp = App.getDocument("mvp")
    sh = mvp.getObject("Params")
    params = {}
    for r in range(2, 200):
        if sh.getContents(f"A{r}") and sh.getContents(f"B{r}"):
            params[sh.get(f"A{r}")] = sh.get(f"B{r}")
    edf, flange = float(params["end_d_front"]), float(params["motor_flange"])
    fy = float(params["frame_y"])
    try:
        App.closeDocument("fem_ends")
    except Exception:
        pass
    fd = App.newDocument("fem_ends")
    setup(fd, "Front", mvp.getObject("End_Front_print").Shape.copy(),
          lambda n, c, f: abs(abs(n.y) - 1) < 1e-6 and abs(c.y - (edf - 7)) < 1e-6
          and abs(c.x) < 1 and abs(c.z - 22) < 1 and f.Area > 100)
    setup(fd, "Back", mvp.getObject("End_Back_print").Shape.copy(),
          lambda n, c, f: abs(abs(n.y) - 1) < 1e-6 and abs(c.y - (fy - flange)) < 1e-6 and 10 < abs(c.x) < 20)
    fd.recompute()
    return fd


main()
