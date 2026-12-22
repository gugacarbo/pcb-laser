---
name: biblioteca-pecas
description: Usa e amplia a biblioteca de peças de fornecedor do PCB Laser (STEP em cad/vendor/, catálogo cad/vendor/catalogo.toml, módulo cad/parts/biblioteca.py). Use ao pôr na montagem uma peça comprada pronta (chave, motor, conector, rolamento, placa), ao procurar se ela já existe, ao cadastrar um STEP novo ou ao receber arquivos do SolidWorks (.SLDPRT/.SLDASM) para usar no FreeCAD.
---

# Biblioteca de peças de fornecedor

Peças compradas prontas entram no modelo como STEP catalogado, não remodeladas. Peças que o projeto fabrica (impressas, chapas) continuam em Python em `cad/parts/`.

## 1. Procurar antes de cadastrar

```bash
make lib                      # lista o catálogo
make lib Q="fim de curso"     # busca em id, descrição, categoria e tags
make lib ID=limit_switch_l1   # caixa, furos/pinos e pontos no referencial de montagem
```

## 2. Arquivo do SolidWorks? Converta para STEP

O FreeCAD não lê `.SLDPRT`/`.SLDASM` (formato fechado); não tente abrir nem extrair. `make lib-add` recusa esses arquivos. Peça ao usuário um STEP por um destes caminhos, nesta ordem:

1. **STEP do próprio fornecedor ou do mesmo pacote de download**: muitas vezes vem junto (ex.: GrabCAD traz `.SLDPRT` e `.STEP`). Procure com `find <pasta> -iname '*.st*p'`.
2. **SolidWorks** (o do usuário ou numa VM): *Salvar como → STEP AP214*; para muitos arquivos, uma macro em lote.
3. **Onshape** (conta gratuita): importar o SLDPRT e exportar como STEP.

Não use conversores on-line sem o usuário aprovar: o arquivo sai da máquina dele.

## 3. Cadastrar um STEP

```bash
make lib-add F=/caminho/peca.step ID=nome_em_minusculas
```

Isso copia o arquivo para `cad/vendor/<id>.step`, cria a entrada em `cad/vendor/catalogo.toml` e mostra caixa e cilindros **no referencial do STEP**. Depois, edite a entrada:

- `descricao` (texto que vai à BOM), `categoria`, `tags`, `fonte` (de onde veio).
- `origem`: ponto do STEP que deve virar (0, 0, 0). Escolha algo que você usa para posicionar: centro dos furos de fixação, face de apoio, eixo do motor.
- `girar`: lista de `[eixo_x, eixo_y, eixo_z, graus]`, aplicada em ordem depois da origem. Deixe a peça numa pose natural de montagem e descreva-a em `referencial` (ex.: "base em z = 0, eixo para +Z").
- `[<id>.pontos]`: pontos nomeados **já no referencial de montagem** (furos, eixo, ponto de acionamento). Tire os valores do `make lib ID=<id>`; furos aparecem como `furo Øx centro (...)`.

Confira com `make lib ID=<id>` até a caixa e os pontos fazerem sentido. Medidas da peça real que divergirem do STEP vão para o comentário da entrada.

## 4. Usar na montagem

```python
from ponte import modulo
biblioteca = modulo("biblioteca")                # em cad/b123d/, use `import biblioteca`
s = biblioteca.peca("limit_switch_l1")          # cópia no referencial de montagem
furo = biblioteca.ponto("limit_switch_l1", "furo_esq")
s.translate(destino - furo)                      # posiciona pelo ponto nomeado
```

- `peca()` devolve sempre uma cópia e guarda BREP em `.cache/biblioteca/` (chave = conteúdo do STEP + origem/girar + versão do FreeCAD); `FC_NO_CACHE=1` ignora o cache.
- Siga as convenções de [docs/context/CAD.md](../../../docs/context/CAD.md): a função que posiciona fica no módulo da peça hospedeira (ex.: `cabeceira.micro_chave`), cotas compartilhadas em `mvp_params.derivadas()`, objeto adicionado em `gen_mvp.py`.
- Cores por região (o STEP costuma ser um sólido só): veja `cabeceira.micro_chave`, que corta o corpo em faixas e devolve `DiffuseColor` por face.
- BOM: o objeto precisa de uma regra em `cad/bom.py` (regex no nome do objeto). Use a `descricao` do catálogo como texto.
- Peça nova perto de outras: registre contatos intencionais em `CONTACT_OK` (`cad/checks.py`).

## 5. Validar

```bash
make lib ID=<id>
make check        # roda cad/tests/biblioteca.py: arquivos, campos, formas, cache e pontos
python3 scripts/docs-check
```

`cad/tests/biblioteca.py` reprova entrada sem `descricao`, `categoria` ou `referencial`, arquivo ausente ou não STEP, e ponto fora da caixa da peça.
