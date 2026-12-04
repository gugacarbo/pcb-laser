# Ciclo de trabalho do PCB Laser (FreeCAD sem interface). `make` mostra a ajuda.
#
# O ciclo rápido gera e checa em build/ e NÃO toca em cad/mvp.FCStd, na BOM nem em
# docs/checagem.md (arquivos oficiais, que devem ser gerados na GUI para ter cores).
# Saída resumida por padrão; V=1 mostra tudo.

FC      := cad/tools/fc.sh $(if $(V),,-q)
OUT     := $(CURDIR)/build
SRC     := cad/gen_mvp.py cad/mvp_params.py cad/bom.py $(wildcard cad/parts/*.py) $(wildcard cad/vendor/*)
MODELO  := $(OUT)/mvp.FCStd

.DEFAULT_GOAL := help
.PHONY: help modelo check check-tudo peca grupo grupos oficial limpar

help:
	@echo "make modelo        gera build/mvp.FCStd (só se algum .py mudou)      ~15-25 s"
	@echo "make check         modelo + checagens rápidas (sem paredes)          ~20 s"
	@echo "make check-tudo    modelo + todas as checagens (paredes com cache)   ~20 s-min"
	@echo "make peca P=mod [F=func] [A='args']   uma peça isolada de cad/parts   ~2-5 s"
	@echo "make grupo G=base [CTX=1]    só um grupo (base|mesa|lsu|fixacoes|mesa/carro...) em build/grupos/; CTX=1 = resto transparente, CTX=base,fixacoes = só esses"
	@echo "make grupos        todos os grupos"
	@echo "    na GUI: exec(open('.../cad/tools/cores.py').read()); abrir('base')   (abre colorido)"
	@echo "make oficial       regrava cad/mvp.FCStd + BOM + docs/checagem.md (SEM cores: prefira a GUI)"
	@echo "make limpar        apaga build/ e o cache de geometria (.cache/)"
	@echo "Opções: V=1 (saída completa), FC_NO_CACHE=1 (ignora o cache de geometria)"

modelo: $(MODELO)

$(MODELO): $(SRC)
	@PCB_OUT=$(OUT) $(FC) cad/tools/gerar.py

check: $(MODELO)
	@PCB_OUT=$(OUT) CHECKS_RAPIDO=1 $(FC) cad/checks.py
	@echo "    relatório completo: build/checagem.md"

check-tudo: $(MODELO)
	@PCB_OUT=$(OUT) $(FC) cad/checks.py
	@echo "    relatório completo: build/checagem.md"

peca:
	@test -n "$(P)" || { echo "uso: make peca P=focus_pointer [F=parts] [A='args']"; exit 2; }
	@PECA=$(P) FUNC=$(F) ARGS="$(A)" cad/tools/fc.sh cad/tools/peca.py

grupo: $(MODELO)
	@test -n "$(G)" || { echo "uso: make grupo G=base|mesa|lsu|fixacoes|mesa/<sub> [CTX=1|grupo,...]"; exit 2; }
	@PCB_OUT=$(OUT) GRUPO=$(G) CTX=$(CTX) cad/tools/fc.sh cad/tools/grupo.py

grupos: $(MODELO)
	@PCB_OUT=$(OUT) GRUPO=todos cad/tools/fc.sh -q cad/tools/grupo.py

oficial:
	@echo "ATENÇÃO: gerado sem interface, cad/mvp.FCStd fica sem cores (gere na GUI para tê-las)."
	@$(FC) cad/tools/gerar.py
	@$(FC) cad/checks.py

limpar:
	rm -rf $(OUT) .cache
