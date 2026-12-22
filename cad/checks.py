"""Checagens automáticas do modelo v2 (cad/mvp.FCStd).

Rode depois de cada geração. Funciona de dois jeitos:

  * no FreeCAD aberto (console Python ou MCP), com o documento "mvp" aberto ou não:
        __file__ = "<repo>/cad/checks.py"; exec(open(__file__).read())
  * sem interface (não trava a GUI), pelo terminal:
        cad/checar.sh            # só checa o cad/mvp.FCStd salvo
        cad/checar.sh --gerar    # roda o gen_mvp.py antes (regrava mvp.FCStd e a BOM)

O que confere:
  1. Peças: todo sólido válido e não vazio; peças impressas cabem na mesa da impressora.
  2. Colisões: interferência entre peças fixas, e entre a mesa móvel e as fixas em várias
     posições do curso (CursoMin → CursoMax).
  3. Folgas: menor distância entre a mesa móvel e as peças fixas ao longo do curso, e
     folgas de projeto (LSU sobre a chapa, colunas x carcaça, calços).
  4. Óptica: topo da placa no plano focal, linha de varredura cobre a largura útil e o curso
     leva a placa inteira por baixo da linha.
  5. Paredes: em toda peça impressa (*_print), espessura local da parede medida por raios
     que saem da superfície para dentro (analise/wall_thickness.py). Pega parede fina e furo,
     rebaixo ou porca perto da borda. Reprova < WALL_FAIL, avisa < WALL_WARN; exceções
     de propósito em WALL_OK. Só recalcula as peças cuja forma mudou (cache em
     .cache/paredes.json); CHECKS_PAREDES_TUDO=1 refaz todas, CHECKS_RAPIDO=1 pula.
  6. Filamento: total e por peça (da estimativa da BOM).

Termina com "RESULTADO: OK" ou "RESULTADO: FALHOU (n)". Avisos (⚠) não reprovam. Grava o
mesmo, com tabelas (paredes por peça, filamento), em docs/checagem.md.
Não salva o documento.
"""
import itertools
import math
import os
import sys

import FreeCAD as App
import Part

def _pcb_raiz():
    """Raiz do repo: $PCB_ROOT; senão sobe de __file__ (na GUI, defina-o antes do exec) ou da pasta atual."""
    for d in (os.environ.get("PCB_ROOT"),
              os.path.dirname(os.path.abspath(globals()["__file__"])) if "__file__" in globals() else None,
              os.getcwd()):
        while d:
            if os.path.isfile(os.path.join(d, "AGENTS.md")) and os.path.isdir(os.path.join(d, "cad")):
                return d
            d = None if os.path.dirname(d) == d else os.path.dirname(d)
    raise RuntimeError("raiz do pcb-laser não encontrada: defina PCB_ROOT ou __file__ antes do exec")


CAD_DIR = os.path.join(_pcb_raiz(), "cad")
DOC_NAME = "mvp"
_OUT = os.environ.get("PCB_OUT")          # pasta do ciclo do agente/make (ver gen_mvp.py)
DOC_PATH = os.path.join(_OUT or CAD_DIR, "mvp.FCStd")

# --- limites ---------------------------------------------------------------------------
VOL_TOL = 0.01            # mm³ de interferência tolerada (ruído do booleano)
GAP_MIN = 1.0             # folga mínima mesa móvel <-> fixas (mm); abaixo disso reprova
GAP_WARN = 1.99           # abaixo disso só avisa (end_clear do projeto = 2 mm nas pontas)
GAP_LIST = 3.0            # folgas abaixo disso aparecem no relatório (informativo)
SWEEP_STEPS = 9           # posições do curso testadas (inclui as duas pontas)
BED = (220.0, 220.0, 250.0)   # volume útil da impressora (mm)
FOCUS_TOL = 0.05          # topo da placa x plano focal (mm)
WALL_FAIL = 0.8           # parede de peça impressa abaixo disso reprova (bico 0,4: < 2 perímetros)
WALL_WARN = 1.2           # abaixo disso avisa (3 perímetros)
# paredes finas de propósito: nome -> (mínimo aceito em mm, motivo)
WALL_OK = {
    # quina superior do fundo da caixa da LSU: o raio sai pela face do rim e mede 1,0 mm;
    # a parede real é de 3 mm em toda a volta (cavidade por offset de -3 mm do perfil)
    "LSU_Case_print": (1.0, "quina do rim: raio sai pela face do rim; parede real de 3 mm por offset"),
}
CACHE_DIR = os.path.join(os.path.dirname(CAD_DIR), ".cache")   # caches na raiz do repo
WALL_CACHE = os.path.join(CACHE_DIR, "paredes.json")
os.makedirs(CACHE_DIR, exist_ok=True)
WALL_MARKS = os.path.join(_OUT or CACHE_DIR, "paredes_marcas.json")   # parede mínima de cada peça: lido pelo analise/marcar_paredes.py
REPORT_MD = os.path.join(_OUT or os.path.join(os.path.dirname(CAD_DIR), "docs"), "checagem.md")   # relatório refeito a cada rodada   # resultados por forma: só recalcula o que mudou

# objetos fora das checagens geométricas (feixes, linhas, peças que se cruzam por desenho)
SKIP_PREFIX = ("Beam_", "Scan_Line", "LSU_Lid", "LeadScrew_Tr8_thread", "Fix_")
# da LSU só entram a carcaça, a chapa, os calços e as colunas (o miolo é interno)
LSU_KEEP = ("LSU_Case_print", "LSU_BaseOptica_print", "LSU_MirrorMount_", "LSU_LensClamp_", "LSU_LensShim_", "LSU_RotorMount_", "LSU_LaserMount_", "LSU_Cradle", "LSU_Shims", "LSU_Standoffs_")

# pares que se tocam ou se cruzam de propósito (eixo no furo, rolamento no varão...)
CONTACT_OK = [
    # suporte ajustável do espelho do fundo: insertos no plástico e parafusos neles
    ("LSU_MirrorMount_Insert_M3x4_adj", "LSU_MirrorMount_Carrier_print"),
    ("LSU_MirrorMount_Insert_M3x4_pull", "LSU_BaseOptica_print"),
    ("LSU_MirrorMount_Adj_M3x12", "LSU_MirrorMount_Insert_M3x4_adj"),
    ("LSU_MirrorMount_Scr_M3x20", "LSU_MirrorMount_Insert_M3x4_pull"),
    # garras das lentes: insertos na base e parafusos neles
    ("LSU_RotorMount_Insert_M3x4", "LSU_BaseOptica_print"),
    ("LSU_RotorMount_Insert_M3x4", "LSU_RotorMount_Plate_print"),
    ("LSU_RotorMount_Scr_M3x", "LSU_RotorMount_Insert_M3x4"),
    ("LSU_LaserMount_Insert_M3x4", "LSU_BaseOptica_print"),
    ("LSU_LaserMount_Insert_M3x4", "LSU_LaserMount_Carriage_print"),
    ("LSU_LaserMount_Scr_M3x16", "LSU_LaserMount_Insert_M3x4"),
    ("LSU_LensClamp_Insert_M3x4", "LSU_BaseOptica_print"),
    ("LSU_LensClamp_Scr_M3x16", "LSU_LensClamp_Insert_M3x4"),
    ("LeadScrew_Tr8_core", "Coupler_5x8"),
    ("NEMA17_Y_Shaft", "Coupler_5x8"),
    ("LeadScrew_Tr8_core", "Bearing_608"),
    ("LeadScrew_Tr8_core", "Nut_T8"),
    ("LeadScrew_Tr8", "Collar_8_"),                # anéis de trava no fuso
    ("Reg_Clamp_Scr", "Table"),                    # rosca M3 na mesa
    ("Rod_8mm_", "LM8LUU_"),
    ("LM8LUU_Block_L_print", "Endstop_Switch"),   # o bloco aciona a micro chave no fim do curso
    ("Motor_Scr_M3x", "NEMA17_Y"),                 # rosca M3 no flange do motor
    ("BeamMon_Scr_M3x8", "LSU_Cradle"),           # rosca M3 na chapa
    ("BeamMon_Scr_M2x6", "BeamMon_Block_print"),   # M2 rosqueado no plástico
    ("FocusPtr_Scr_M3x6", "LSU_Cradle"),          # rosca M3 na chapa
    ("FocusPtr_Insert_M3", "FocusPtr_Block_print"),  # inserto de calor entra no plástico
    ("FocusPtr_Pivot_M3x18", "FocusPtr_Insert_M3"),  # pino do balancim rosqueado no inserto
    ("FocusPtr_Adj_M3x12", "FocusPtr_Insert_M3"),    # parafuso de ajuste rosqueado no inserto
    ("FocusPtr_Wires", "FocusPtr_Laser650"),         # fios soldados na traseira dos módulos
    ("FocusPtr_Wires", "FocusPtr_Cable"),            # os fios entram no cabo
]

# folgas de projeto: (a, b, mínimo, máximo ou None, descrição)
DESIGN_GAPS = [
    ("LSU_Case_print", "LSU_Cradle", 1.5, None, "LSU acima da chapa do berço"),
    ("LSU_Case_print", "LSU_Standoffs_L_print", 1.0, None, "coluna esquerda x carcaça"),
    ("LSU_Case_print", "LSU_Standoffs_R_print", 1.0, None, "coluna direita x carcaça"),
    ("LSU_Case_print", "Post_", 1.0, None, "pilares x carcaça"),
    ("LSU_Case_print", "FocusPtr_Block_print", 1.5, None, "medidor de foco x fundo da caixa"),
    ("LSU_Case_print", "FocusPtr_Laser650", 1.5, None, "módulos 650 nm x fundo da caixa"),
    ("LSU_Case_print", "FocusPtr_Rocker_print", 1.5, None, "balancim do medidor x fundo da caixa"),
]


class Report:
    """Imprime no terminal e guarda tudo para o relatório em Markdown (REPORT_MD)."""

    def __init__(self):
        self.fails, self.warns = [], []
        self.secs = []                                   # [título, [(tipo, texto)], [tabelas]]

    def sec(self, title):
        print(f"\n== {title} ==")
        self.secs.append([title, [], []])

    def _add(self, kind, msg):
        if self.secs:
            self.secs[-1][1].append((kind, msg))

    def ok(self, msg):
        print(f"  ok  {msg}")
        self._add("ok", msg)

    def warn(self, msg):
        self.warns.append((self.secs[-1][0] if self.secs else "", msg))
        print(f"  ⚠   {msg}")
        self._add("warn", msg)

    def fail(self, msg):
        self.fails.append((self.secs[-1][0] if self.secs else "", msg))
        print(f"  ✗   {msg}")
        self._add("fail", msg)

    def note(self, msg):
        """Só no terminal (o relatório mostra o mesmo numa tabela)."""
        print(f"      {msg}")

    def table(self, header, rows, title=""):
        """Só no relatório."""
        if self.secs:
            self.secs[-1][2].append((title, header, rows))

    def write_md(self, path, doc):
        import datetime
        icon = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
        res = (f"**FALHOU**: {len(self.fails)} erro(s), {len(self.warns)} aviso(s)" if self.fails
               else f"**OK**: {len(self.warns)} aviso(s)")
        L = ["# Relatório das checagens do modelo", "",
             f"Gerado por `cad/checks.py` em {datetime.datetime.now():%Y-%m-%d %H:%M}, a partir de "
             f"`{os.path.relpath(doc.FileName or DOC_PATH, os.path.dirname(CAD_DIR))}`. "
             "Não edite: ele é refeito a cada `cad/checar.sh`.", "", f"Resultado: {res}", ""]
        if self.fails or self.warns:
            L += ["## Problemas", ""]
            L += [f"- ❌ **{t}**: {m}" for t, m in self.fails]
            L += [f"- ⚠️ **{t}**: {m}" for t, m in self.warns]
            L.append("")
        for title, items, tables in self.secs:
            L += [f"## {title}", ""]
            L += [f"- {icon[k]} {m}" for k, m in items]
            for ttl, header, rows in tables:
                L += ["", f"**{ttl}**" if ttl else "", ""] if ttl else [""]
                L += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                L += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
            L.append("")
        with open(path, "w") as f:
            f.write("\n".join(L).rstrip() + "\n")


def _pair_ok(a, b):
    for p, q in CONTACT_OK:
        if (a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)):
            return True
    return False


def _geo_objs(doc):
    out = []
    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or o.Name.startswith(SKIP_PREFIX):
            continue
        if o.Name.startswith("LSU_") and not o.Name.startswith(LSU_KEEP):
            continue
        out.append(o)
    return out


def _params(doc):
    sh = doc.getObject("Params")
    p = {}
    for r in range(2, 300):
        a = sh.getContents(f"A{r}")
        if not a:
            continue
        try:
            p[sh.get(f"A{r}")] = float(sh.get(f"B{r}"))
        except Exception:
            pass
    return p


def _movel(mv):
    """Nomes das peças dentro da Mesa_Movel, incluindo as dos subgrupos."""
    out, pilha = set(), list(mv.Group)
    while pilha:
        o = pilha.pop()
        if o.TypeId == "Part::Feature":
            out.add(o.Name)
        elif hasattr(o, "Group"):
            pilha += list(o.Group)
    return out


def _placed(o, mv, moving, dy):
    s = o.Shape.copy()
    if o.Name in moving:
        pl = App.Placement(mv.Placement)
        pl.Base = App.Vector(0, dy, 0)
        s.Placement = pl.multiply(s.Placement)
    return s


def check_parts(doc, R):
    R.sec("Peças")
    bad = []
    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or o.Name.startswith(("Beam_", "Scan_Line")):
            continue
        s = o.Shape
        if s.isNull() or not s.isValid():
            bad.append(o.Name)
    if bad:
        R.fail(f"forma inválida ou vazia: {', '.join(bad)}")
    else:
        R.ok("todas as formas válidas")
    prints = [o for o in doc.Objects if o.TypeId == "Part::Feature" and o.Name.endswith("_print")]
    bed = sorted(BED)
    for o in prints:
        sols = o.Shape.Solids
        if not sols:
            R.fail(f"{o.Name}: peça impressa sem sólido")
            continue
        for i, s in enumerate(sols):
            bb = s.BoundBox
            dims = sorted((bb.XLength, bb.YLength, bb.ZLength))
            if any(d > b for d, b in zip(dims, bed)):
                R.fail(f"{o.Name}[{i}] {bb.XLength:.0f}×{bb.YLength:.0f}×{bb.ZLength:.0f} não cabe na impressora {BED}")
    R.ok(f"{len(prints)} peças impressas, {sum(len(o.Shape.Solids) for o in prints)} sólidos, cabem em {BED[0]:.0f}×{BED[1]:.0f}×{BED[2]:.0f}")


def check_collisions(doc, R):
    R.sec("Colisões")
    mv = doc.getObject("Mesa_Movel")
    moving = _movel(mv)
    objs = _geo_objs(doc)
    fixed = [o for o in objs if o.Name not in moving]
    mov = [o for o in objs if o.Name in moving]

    hits = []
    for a, b in itertools.combinations(fixed, 2):
        if _pair_ok(a.Name, b.Name) or not a.Shape.BoundBox.intersect(b.Shape.BoundBox):
            continue
        v = a.Shape.common(b.Shape).Volume
        if v > VOL_TOL:
            hits.append((a.Name, b.Name, v))
    for a, b, v in hits:
        R.fail(f"fixas: {a} x {b} = {v:.2f} mm³")
    if not hits:
        R.ok(f"{len(fixed)} peças fixas sem interferência")

    lo, hi = float(mv.CursoMin), float(mv.CursoMax)
    steps = [lo + (hi - lo) * i / (SWEEP_STEPS - 1) for i in range(SWEEP_STEPS)]
    static = [(o.Name, o.Shape) for o in fixed]
    gaps = {}                              # (mov, fixa) -> (menor folga, posição)
    nhits = 0
    for dy in steps:
        for m in mov:
            sm = _placed(m, mv, moving, dy)
            bm = sm.BoundBox
            bm_big = App.BoundBox(bm)
            bm_big.enlarge(GAP_LIST)
            for n, sf in static:
                if _pair_ok(m.Name, n) or not bm_big.intersect(sf.BoundBox):
                    continue
                if bm.intersect(sf.BoundBox):
                    v = sm.common(sf).Volume
                    if v > VOL_TOL:
                        nhits += 1
                        R.fail(f"móvel em dy={dy:+.0f}: {m.Name} x {n} = {v:.2f} mm³")
                        continue
                d = sm.distToShape(sf)[0]
                if d < GAP_LIST and d < gaps.get((m.Name, n), (1e9, 0))[0]:
                    gaps[(m.Name, n)] = (d, dy)
    if not nhits:
        R.ok(f"mesa móvel sem interferência em {SWEEP_STEPS} posições ({lo:+.0f} → {hi:+.0f})")
    return gaps


def check_gaps(doc, R, gaps):
    R.sec("Folgas")
    for (m, n), (d, dy) in sorted(gaps.items(), key=lambda kv: kv[1][0]):
        msg = f"{m} x {n}: {d:.2f} mm (dy={dy:+.0f})"
        if d < GAP_MIN:
            R.fail(msg + f" < {GAP_MIN}")
        elif d < GAP_WARN:
            R.warn(msg)
        else:
            R.ok(msg)
    if not gaps:
        R.ok(f"mesa móvel a ≥ {GAP_LIST} mm de tudo ao longo do curso (exceto contatos de projeto)")
    for a, b, dmin, dmax, desc in DESIGN_GAPS:
        oa = doc.getObject(a)
        obs = [o for o in doc.Objects if o.TypeId == "Part::Feature" and o.Name.startswith(b)]
        if oa is None or not obs:
            R.warn(f"{desc}: objeto ausente ({a} / {b})")
            continue
        d = min(oa.Shape.distToShape(o.Shape)[0] for o in obs)
        msg = f"{desc}: {d:.2f} mm"
        if d < dmin or (dmax is not None and d > dmax):
            R.fail(msg + f" (esperado ≥ {dmin}" + (f" e ≤ {dmax})" if dmax else ")"))
        else:
            R.ok(msg)
    sh, hs = doc.getObject("LSU_Shims"), doc.getObject("LSU_Case_print")
    if sh and hs:
        n = len(sh.Shape.Solids)
        touching = sum(1 for s in sh.Shape.Solids if s.distToShape(hs.Shape)[0] < 0.05)
        if touching == n:
            R.ok(f"{n} calços encostados nas orelhas")
        else:
            R.fail(f"só {touching} de {n} calços encostam nas orelhas")


LD_NEIGHBORS = ("LSU_Case_print", "LSU_Lid", "LSU_Polygon", "LSU_PolygonMotor", "LSU_MotorPCB",
                "LSU_Lens1", "LSU_Lens2", "LSU_BackMirror", "LSU_FinalMirror", "LSU_FlatCable_", "LSU_BaseOptica", "LSU_RotorMount_", "LSU_LaserMount_", "LSU_LensClamp_",
                "LSU_Cradle", "LSU_Standoffs_", "LSU_Shims")
# interferências de projeto: inserto de calor e autoatarraxante entram no plástico
LD_ALLOW = (("LSU_LD405F_Insert_M3", "LSU_LD405_Pedestal_print"),
            ("LSU_LD405F_Scr_M2x6", "LSU_LD405_Pedestal_print"),
            ("LSU_LD405F_Scr_M2x6", "LSU_LD405_DriverPlatform_print"))
LD_NUT_CLEAR = 0.5           # porca sob o piso -> chapa do berço


LD_OPT_CLEAR = 3.0


def _n_solids(o):
    return max(1, len(o.Shape.Solids))


def check_ld405(doc, R):
    """Conjunto do diodo 405 (peças, ferragens e elétrica): sem interferência entre si nem
    com a carcaça, a tampa, a óptica e o berço; folgas até a tampa, os leques e a chapa do
    berço; feixe livre até o polígono."""
    R.sec("Diodo 405 nm (dentro da LSU)")
    ld = [o for o in doc.Objects if o.TypeId == "Part::Feature"
          and (o.Name.startswith("LSU_LD405") or o.Name == "LSU_Laser405")]
    if not ld:
        R.warn("conjunto do diodo 405 ausente")
        return
    nb = [o for o in doc.Objects if o.TypeId == "Part::Feature" and o.Name.startswith(LD_NEIGHBORS)]
    hits = []
    allow = lambda a, b: any((a.Name.startswith(p) and b.Name.startswith(q)) or   # noqa: E731
                             (b.Name.startswith(p) and a.Name.startswith(q)) for p, q in LD_ALLOW)
    for a, b in itertools.combinations(ld, 2):
        if a.Shape.BoundBox.intersect(b.Shape.BoundBox) and not allow(a, b):
            v = a.Shape.common(b.Shape).Volume
            if v > VOL_TOL:
                hits.append(f"{a.Name} x {b.Name} = {v:.2f} mm³")
    for a in ld:
        for b in nb:
            if a.Shape.BoundBox.intersect(b.Shape.BoundBox):
                v = a.Shape.common(b.Shape).Volume
                if v > VOL_TOL:
                    hits.append(f"{a.Name} x {b.Name} = {v:.2f} mm³")
    for h in hits:
        R.fail(h)
    if not hits:
        n = sum(_n_solids(o) for o in ld)
        R.ok(f"{len(ld)} objetos ({n} sólidos) sem interferência entre si nem com carcaça, tampa, óptica e berço")
    lid = doc.getObject("LSU_Lid_print")
    if lid:
        dmin, nm = min((o.Shape.distToShape(lid.Shape)[0], o.Name) for o in ld)
        (R.ok if dmin >= 0.5 else R.fail)(f"folga até a tampa: {dmin:.2f} mm ({nm})")
    nut, cr = doc.getObject("LSU_LD405F_Nut_M3_DIN439"), doc.getObject("LSU_Cradle")
    if nut and cr:
        dn = nut.Shape.distToShape(cr.Shape)[0]
        (R.ok if dn >= LD_NUT_CLEAR else R.fail)(f"porcas sob o piso x chapa do berço: {dn:.2f} mm")
    # leques e espelho final passam por baixo do diodo: o pedestal tem de ficar fora deles
    opt = [doc.getObject(n) for n in ("Beam_Fan_1", "Beam_Fan_2", "LSU_FinalMirror")]
    dmin, pair = min((a.Shape.distToShape(b.Shape)[0], f"{a.Name} x {b.Name}")
                     for a in ld if not a.Name.startswith("LSU_LD405F_Nut") for b in opt if b)
    (R.ok if dmin >= LD_OPT_CLEAR else R.fail)(f"folga até leques/espelho final: {dmin:.2f} mm ({pair})")
    beam = doc.getObject("Beam_LD")
    if beam:
        blk = [o.Name for o in nb + [x for x in ld if x.Name.endswith("_Slit")] if not o.Name.startswith("LSU_Polygon")
               and o.Shape.BoundBox.intersect(beam.Shape.BoundBox) and o.Shape.common(beam.Shape).Volume > VOL_TOL]
        (R.fail if blk else R.ok)("feixe até o polígono " + (f"bloqueado por {', '.join(blk)}" if blk else "livre"))


def check_optics(doc, R, p):
    R.sec("Óptica e curso")
    mv = doc.getObject("Mesa_Movel")
    board = doc.getObject("PCB_Board")
    if board:
        moving = _movel(mv)
        board = type("B", (), {"Shape": _placed(board, mv, moving, 0.0)})()
    zf = p.get("z_focus")
    if board and zf is not None:
        top = board.Shape.BoundBox.ZMax
        d = top - zf
        (R.ok if abs(d) <= FOCUS_TOL else R.fail)(f"topo da placa z={top:.2f}, plano focal z={zf:.2f} (Δ {d:+.2f})")
    fan, case = doc.getObject("Beam_Fan"), doc.getObject("LSU_Case_print")
    if fan and case:                                  # espelho final -> placa: sai pela janela do piso
        v = fan.Shape.common(case.Shape).Volume
        (R.ok if v < 1e-3 else R.fail)(f"feixe de saída passa pela janela da carcaça (interseção {v:.3f} mm³)")
    scan = doc.getObject("Scan_Line")
    if scan and board:
        sb, bb = scan.Shape.BoundBox, board.Shape.BoundBox
        if sb.XMin <= bb.XMin + 1e-6 and sb.XMax >= bb.XMax - 1e-6:
            R.ok(f"varredura {sb.XLength:.0f} mm cobre a placa ({bb.XLength:.0f} mm)")
        else:
            R.fail(f"varredura x {sb.XMin:.1f}..{sb.XMax:.1f} não cobre a placa x {bb.XMin:.1f}..{bb.XMax:.1f}")
        ys = (sb.YMin + sb.YMax) / 2
        lo, hi = float(mv.CursoMin), float(mv.CursoMax)
        # um ponto y da placa (mesa em dy=0) passa pela linha se ys - hi <= y <= ys - lo
        if bb.YMin >= ys - hi - 1e-6 and bb.YMax <= ys - lo + 1e-6:
            R.ok(f"curso leva a placa inteira pela linha (sobra {bb.YMin - (ys - hi):.1f} / "
                 f"{(ys - lo) - bb.YMax:.1f} mm nas pontas)")
        else:
            R.fail(f"a linha y={ys:.1f} não varre a placa inteira (placa y {bb.YMin:.1f}..{bb.YMax:.1f}, "
                   f"alcance {ys - hi:.1f}..{ys - lo:.1f})")


def check_beam_mon(doc, R, p):
    """Monitor fixo: não sombreia a placa, recebe o feixe pelo rasgo e fica acima da mesa."""
    blk = doc.getObject("BeamMon_Block_print")
    if not blk:
        return
    R.sec("Monitor de potência fixo (BPW34 sob o berço)")
    parts = [o for o in doc.Objects if o.Name.startswith("BeamMon_") and o.TypeId == "Part::Feature"]
    fan, ray, plate = (doc.getObject(n) for n in ("Beam_Fan", "Beam_Monitor", "LSU_Cradle"))
    dmin = min(fan.Shape.distToShape(o.Shape)[0] for o in parts)
    (R.ok if dmin >= 1.0 else R.fail)(f"folga até o leque da placa (|X| ≤ 75 no foco): {dmin:.2f} mm (mín. 1,0)")
    for o in (blk, plate):
        v = ray.Shape.common(o.Shape).Volume
        (R.ok if v < 1e-3 else R.fail)(f"feixe até o sensor livre de {o.Name} (interseção {v:.3f} mm³)")
    top = p["z_table"] + p["table_t"]
    zlo = min(o.Shape.BoundBox.ZMin for o in parts if o.Shape.BoundBox.XMin < p["table_x"] / 2)
    gap = zlo - top
    (R.ok if gap >= 2.0 else R.fail)(f"folga até o topo da mesa (que passa por baixo): {gap:.2f} mm (mín. 2,0)")
    fv = [v.Point for v in ray.Shape.Vertexes]
    zf, zs = max(q.z for q in fv), min(q.z for q in fv)
    xs = sorted({round(q.x, 3) for q in fv if abs(q.z - zs) < 1e-6})
    xm = sorted({round(q.x, 3) for q in fv if abs(q.z - zf) < 1e-6})
    # posição no plano focal: prolonga o raio espelho -> sensor até z_focus
    zfo = p["z_focus"]
    xfoc = [xa + (xb - xa) * (zfo - zf) / (zs - zf) for xa, xb in zip(xm, xs)]
    R.ok(f"sensor em x = {xs[0]:.1f}..{xs[-1]:.1f} na face (z = {zs:.1f}, "
         f"{zs - zfo:+.1f} mm do foco); no plano focal equivale a X = {xfoc[0]:.1f}..{xfoc[1]:.1f}")
    (R.ok if xfoc[0] > p["scan_len"] / 2 + 3 and xfoc[1] < 105.0 else R.warn)(
        f"dentro da sobra da varredura ({p['scan_len'] / 2:.0f} < X < ~108 da LSU)")


def check_focus_ptr(doc, R, p):
    """Medidor de foco: feixes livres até a placa, convergindo no plano focal, sem sombra no berço."""
    blk, ray = doc.getObject("FocusPtr_Block_print"), doc.getObject("Beam_FocusPtr")
    if not blk:
        return
    R.sec("Medidor de foco (2 ponteiros 650 nm)")
    plate, board = doc.getObject("LSU_Cradle"), doc.getObject("PCB_Board")
    v = ray.Shape.common(blk.Shape).Volume + ray.Shape.common(plate.Shape).Volume
    (R.ok if v < 1e-3 else R.fail)(f"feixes livres do bloco e da chapa (interseção {v:.3f} mm³)")
    # o ponto é o disco de 0,05 mm com a base no alvo (os feixes são cilindros inclinados: a borda
    # da base deles desce r·sen(ang) abaixo do alvo, por isso não serve o vértice mais baixo)
    spot = min(ray.Shape.Solids, key=lambda so: so.Volume).CenterOfMass       # disco no ponto de convergência
    zlo = spot.z - 0.025
    dz = zlo - p["z_focus"]
    (R.ok if abs(dz) < 0.1 else R.fail)(f"pontos convergem a z = {zlo:.2f} (plano focal {p['z_focus']:.2f}, Δ {dz:+.2f})")
    ys = [q.Point.y for q in ray.Shape.Vertexes]
    yt = sum(ys) / len(ys)
    top = board.Shape.BoundBox
    lo, hi = max(yt - top.YMax, -75.0), min(yt - top.YMin, 85.0)
    R.ok(f"ponto em y = {yt:.1f}: a placa fica sob ele com a mesa em dy = {lo:+.0f} … {hi:+.0f} (curso -75 … +85)")
    zb = blk.Shape.BoundBox.ZMin - (p["z_table"] + p["table_t"])
    (R.ok if zb >= 2.0 else R.fail)(f"folga do bloco até o topo da mesa: {zb:.2f} mm (mín. 2,0)")
    _check_focus_adjust(doc, R, p, blk, ray, plate)


FP_KEY_LEN = 150.0        # chave Allen 2,5 longa: comprimento livre pedido a partir da cabeça


def _cross_xz(a0, a1, b0, b1):
    """Interseção, no plano XZ, das retas a0-a1 e b0-b1 (devolve x, z)."""
    dax, daz = a1.x - a0.x, a1.z - a0.z
    dbx, dbz = b1.x - b0.x, b1.z - b0.z
    den = dax * dbz - daz * dbx
    t = ((b0.x - a0.x) * dbz - (b0.z - a0.z) * dbx) / den
    return a0.x + t * dax, a0.z + t * daz


def _ray_ends(sol):
    ends = [f.CenterOfMass for f in sol.Faces if f.Surface.__class__.__name__ == "Plane"]
    return sorted(ends, key=lambda q: q.z)                       # [alvo, boca]


def _check_focus_adjust(doc, R, p, blk, ray, plate):
    """Balancim do módulo da direita: giro livre, sensibilidade, acesso da chave e visada."""
    rk, pin = doc.getObject("FocusPtr_Rocker_print"), doc.getObject("FocusPtr_Pivot_M3x18_DIN912")
    adj = doc.getObject("FocusPtr_Adj_M3x12_DIN912")
    if not (rk and pin and adj):
        R.fail("medidor de foco sem balancim, pino ou parafuso de ajuste")
        return
    if CAD_DIR not in sys.path:
        sys.path.insert(0, CAD_DIR)
    from ponte import modulo
    FP = modulo("focus_pointer").FP
    FP_RANGE, FP_PITCH = FP["rk_range"], FP["pitch"]      # giro livre pedido (±°) e passo do M3 de ajuste
    pb, ab = pin.Shape.BoundBox, adj.Shape.BoundBox
    piv = App.Vector(pb.Center.x, pb.Center.y, pb.Center.z)
    # giro livre: o balancim girado não pode tocar no bloco
    worst = 0.0
    for a in (-FP_RANGE, FP_RANGE):
        s = rk.Shape.copy()
        s.rotate(piv, App.Vector(0, 1, 0), a)
        worst = max(worst, s.common(blk.Shape).Volume)
    (R.ok if worst < 1e-3 else R.fail)(f"balancim gira ±{FP_RANGE:.0f}° sem tocar no bloco (interseção {worst:.3f} mm³)")
    # sensibilidade: o M3 empurra o braço na horizontal, braço de alavanca = pino -> eixo do parafuso
    lever = piv.z - ab.Center.z
    sols = sorted(ray.Shape.Solids, key=lambda so: so.Volume)[-2:]
    left, right = sorted(sols, key=lambda so: so.CenterOfMass.x)
    l0, l1 = _ray_ends(left)
    r0, r1 = _ray_ends(right)
    _, z0 = _cross_xz(l0, l1, r0, r1)

    def dz(deg):
        rot = App.Rotation(App.Vector(0, 1, 0), deg)
        q0, q1 = piv + rot.multVec(r0 - piv), piv + rot.multVec(r1 - piv)
        return _cross_xz(l0, l1, q0, q1)[1] - z0

    turn = math.degrees(FP_PITCH / lever)
    R.ok(f"ajuste: alavanca {lever:.1f} mm; 1 volta do M3 = {turn:.2f}° = {dz(turn):+.2f} mm na altura do "
         f"cruzamento (apertar {'sobe' if dz(turn) > 0 else 'desce'}); faixa ±{FP_RANGE:.0f}° = "
         f"{dz(-FP_RANGE):+.1f} … {dz(FP_RANGE):+.1f} mm")
    # acesso: chave Allen pela direita, no vão entre a chapa e a placa
    a0 = App.Vector(ab.XMax + 0.5, ab.Center.y, ab.Center.z)
    key = Part.makeCylinder(1.5, FP_KEY_LEN, a0, App.Vector(1, 0, 0))
    hit = [o.Name for o in _geo_objs(doc) if not o.Name.startswith("FocusPtr_")
           and o.Shape.BoundBox.intersect(key.BoundBox) and o.Shape.common(key).Volume > 1e-3]
    (R.ok if not hit else R.fail)(f"chave Ø3 x {FP_KEY_LEN:.0f} pela direita até o parafuso de ajuste (z = {a0.z:.1f}): "
                                  + ("livre" if not hit else "bate em " + ", ".join(hit)))
    # visada: do ponto até a frente da máquina, passando 1 mm sob a borda da frente da chapa
    pc = plate.Shape.BoundBox
    tgt = App.Vector(l0.x, l0.y, p["z_focus"] + 0.3)
    k = (pc.ZMin - 1.0 - tgt.z) / (pc.YMin - tgt.y)
    eye = App.Vector(tgt.x, 0.0, tgt.z + k * (0.0 - tgt.y))
    los = Part.makeCylinder(0.3, (tgt - eye).Length - 1.0, eye, tgt - eye)
    hit = [o.Name for o in _geo_objs(doc) if o.Shape.BoundBox.intersect(los.BoundBox)
           and o.Shape.common(los).Volume > 1e-4]
    (R.ok if not hit else R.warn)(f"visada pela frente (olho em y = 0, z = {eye.z:.1f}) até o ponto: "
                                  + ("livre" if not hit else "bate em " + ", ".join(hit)))


def check_walls(doc, R):
    """Parede fina e furo perto da borda nas peças impressas (raios de dentro da superfície,
    ver wall_thickness.py)."""
    R.sec(f"Paredes das peças impressas (reprova < {WALL_FAIL} mm, avisa < {WALL_WARN} mm)")
    if CAD_DIR not in sys.path:
        sys.path.insert(0, CAD_DIR)
    import time
    from analise import wall_thickness as wt
    old = {} if os.environ.get("CHECKS_PAREDES_TUDO") == "1" else wt.load_cache(WALL_CACHE)
    new, n_calc, n_hit, t0, rows, marks = {}, 0, 0, time.time(), [], []
    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or not o.Name.endswith("_print"):
            continue
        lim = WALL_OK.get(o.Name)
        worst, hit = None, True
        for s in o.Shape.Solids:
            r, k, h = wt.thin_walls_cached(s, old, limit=WALL_WARN)
            new[k] = r
            hit = hit and h
            if r["min"] is not None and (worst is None or r["min"] < worst["min"]):
                worst = r
        n_hit, n_calc = n_hit + hit, n_calc + (not hit)
        src = "cache" if hit else "recalculada"
        if worst is None:
            R.note(f"ok  {o.Name}: nenhuma parede abaixo de 3 mm")
            rows.append((f"`{o.Name}`", "> 3", "", "0", "✅ ok", src))
            continue
        x, y, z = worst["at"]
        where = f"({x:.1f}, {y:.1f}, {z:.1f})"
        msg = (f"{o.Name}: parede mínima {worst['min']:.2f} mm em {where},"
               f" {worst['thin_area']:.0f} mm² de superfície abaixo de {WALL_WARN} mm")
        if lim is not None and worst["min"] >= lim[0]:
            R.ok(f"{msg} (aceito: {lim[1]})")
            st = f"✅ aceito ({lim[1]})"
        elif worst["min"] < WALL_FAIL:
            R.fail(msg)
            st = "❌ reprova"
        elif worst["min"] < WALL_WARN:
            R.warn(msg)
            st = "⚠️ aviso"
        else:
            R.note(f"ok  {o.Name}: parede mínima {worst['min']:.2f} mm")
            st = "✅ ok"
        marks.append(dict(name=o.Name, min=worst["min"], at=worst["at"], to=worst["to"],
                          status=st.split()[1] if st.startswith(("❌", "⚠️")) else "ok"))
        rows.append((f"`{o.Name}`", f"{worst['min']:.2f}", where,
                     f"{worst['thin_area']:.0f}", st, src))
    wt.save_cache(WALL_CACHE, new)                       # só as formas atuais (o cache não cresce)
    wt.save_cache(WALL_MARKS, dict(doc=doc.FileName, warn=WALL_WARN, fail=WALL_FAIL, marks=marks))   # p/ marcar_paredes.py
    R.ok(f"{len(rows)} peças: {n_calc} recalculada(s), {n_hit} sem mudança (cache), {time.time() - t0:.0f} s")
    R.table(("Peça", "Parede mínima (mm)", "Onde (x, y, z)", f"Área < {WALL_WARN} mm (mm²)", "Situação", "Origem"),
            rows, "Espessura mínima por peça")


def check_filament(doc, R):
    R.sec("Filamento (estimativa da BOM)")
    rows = []
    for o in doc.Objects:
        g = getattr(o, "BOM_Grams", 0.0) or 0.0
        if g > 0:
            rows.append((g, o.Name))
    if not rows:
        R.warn("sem estimativa (rode o gen_mvp.py, que chama bom.update)")
        return
    for g, n in sorted(rows, reverse=True):
        R.note(f"{g:6.0f} g  {n}")
    R.ok(f"total ≈ {sum(g for g, _ in rows):.0f} g")
    R.table(("Peça", "g"), [(f"`{n}`", f"{g:.0f}") for g, n in sorted(rows, reverse=True)])


def get_doc(regen=False):
    if regen:
        g = {"__file__": os.path.join(CAD_DIR, "gen_mvp.py")}
        exec(open(os.path.join(CAD_DIR, "gen_mvp.py")).read(), g)
    try:
        return App.getDocument(DOC_NAME)
    except Exception:
        return App.openDocument(DOC_PATH)


def run(regen=False):
    doc = get_doc(regen)
    mv = doc.getObject("Mesa_Movel")
    home = App.Placement(mv.Placement)
    R = Report()
    print(f"Checagem de {doc.FileName or doc.Name}")
    try:
        p = _params(doc)
        check_parts(doc, R)
        gaps = check_collisions(doc, R)
        check_gaps(doc, R, gaps)
        check_ld405(doc, R)
        check_optics(doc, R, p)
        check_beam_mon(doc, R, p)
        check_focus_ptr(doc, R, p)
        if os.environ.get("CHECKS_RAPIDO") != "1":
            check_walls(doc, R)
        check_filament(doc, R)
    finally:
        mv.Placement = home
    R.write_md(REPORT_MD, doc)
    print(f"\nRelatório: {REPORT_MD}")
    if R.fails:
        print(f"RESULTADO: FALHOU ({len(R.fails)} erro(s), {len(R.warns)} aviso(s))")
    else:
        print(f"RESULTADO: OK ({len(R.warns)} aviso(s))")
    return R


_R = run(regen=os.environ.get("CHECKS_GERAR") == "1")
