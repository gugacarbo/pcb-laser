# Lista de compras — sistema óptico do laser 405 nm

Itens para a adaptação do diodo 405 nm na LSU Brother (ver [design.md §6.5.1](design.md)).
As peças mecânicas, a fixação e a elétrica estão na BOM ([`bom_v2.md`](bom_v2.md)).

Links e preços pesquisados em **02/12/2026**. As tabelas de cima usam o AliExpress Brasil (mais
barato; preços sem o imposto de importação, que o próprio AliExpress estima em cada anúncio).
As alternativas no Mercado Livre, Shopee, Usinainfo e Amazon BR estão em
[Opções no Brasil](#opções-no-brasil). Anúncios mudam e somem: confira o item antes de comprar.

## Já disponível

- [x] LSU Brother MFC-8890DW (LU7176001)
- [x] Diodo 405 nm TO-18 Ø5,6 mm, 150 mW (operado a ~80–100 mW)

## Comprar — essencial

| ✓ | Item | Qtd | Link | Preço | Conferir |
|---|---|---:|---|---:|---|
| [ ] | Carcaça Ø12 × 30 mm para diodo 5,6 mm, com dissipador | 2 | [AliExpress 1005002881881581](https://pt.aliexpress.com/item/1005002881881581.html) | R$ 27,29 | é a mais vendida; a lente que vem junto provavelmente é de acrílico |
| [ ] | Célula de lente de **vidro**, rosca M9 × 0,5 | 2 | [AliExpress 1005003737084867](https://pt.aliexpress.com/item/1005003737084867.html) | R$ 13,99 | pelas fotos, confirmar que é só a célula (o anúncio cita 19,5 × 27 mm) |
| [ ] | Diodo 405 nm 150 mW TO-18 5,6 mm (reserva) — SLD3236VF | 1–2 | [AliExpress 1005009398979610](https://pt.aliexpress.com/item/1005009398979610.html) | R$ 84,59 | modelo e encapsulamento TO-18 Ø5,6 |
| [ ] | Chapa de latão 0,5 mm (fenda) | 1 | [AliExpress 1005009925052352](https://pt.aliexpress.com/item/1005009925052352.html) | a partir de R$ 6,99 | espessura 0,5 mm; lâmina de barbear serve como alternativa |
| [ ] | Pasta térmica | 1 | loja local | — | qualquer uma de CPU |

Alternativa de carcaça: [AliExpress 1005009588246039](https://pt.aliexpress.com/item/1005009588246039.html)
(R$ 44,99). O anúncio não informa o material da lente.

## Segurança

| ✓ | Item | Qtd | Link | Preço | Conferir |
|---|---|---:|---|---:|---|
| [ ] | Óculos OD4+ em 190–540 nm **e** OD6+ em 800–1700 nm (LSG-1) | 1 | [AliExpress 32787177943](https://pt.aliexpress.com/item/32787177943.html) | R$ 134,39 | protege do 405 nm e do IR 780 nm da LSU original |
| | Alternativa no Brasil: FreeMascot OD8+ 190–550 / 800–1100 nm | | [Amazon BR B0CJ293FCP](https://www.amazon.com.br/dp/B0CJ293FCP) | R$ 284,30 | estoque nacional; ver seção "Opções no Brasil" |
| | Alternativa só 405 nm: óculos azul OD4+ 400–450 nm | | [AliExpress 4000171543902](https://pt.aliexpress.com/item/4000171543902.html) | R$ 69,99 | não cobre o IR |

A etiqueta dos óculos tem que dizer **OD4+ numa faixa que inclua 405 nm**.

Cartão detector de IR 780 nm: **não comprar**. Os cartões custam cerca de R$ 230
([exemplo](https://pt.aliexpress.com/item/1005009279308411.html)). A câmera frontal de muitos
celulares enxerga 780 nm; teste antes com um controle remoto.

## Medição e alinhamento

| ✓ | Item | Qtd | Link | Preço | Conferir |
|---|---|---:|---|---:|---|
| [ ] | Fotodiodo BPW34 (lote de 5) | 1 | [AliExpress 1005009724753354](https://pt.aliexpress.com/item/1005009724753354.html) | R$ 15,36 | encapsulamento DIP-2; usado no monitor de potência fixo (design 6.5.2, já na BOM) |
| [ ] | Papel ou cartão fluorescente (papel branco comum com alvejante óptico) | 1 | papelaria | — | mostra o ponto do 405 nm |

O medidor de potência para 405 nm não compensa:
[TMP-2](https://pt.aliexpress.com/item/1005012844486998.html), cerca de R$ 666 mais ~R$ 440 de
imposto.

## Talvez — decidir depois de abrir a LSU

| ✓ | Item | Link | Preço | Quando |
|---|---|---|---:|---|
| [ ] | Lente cilíndrica plano-convexa, vidro K9 | [AliExpress 1005013473234549](https://pt.aliexpress.com/item/1005013473234549.html) | — | se a óptica original não corrigir o astigmatismo do diodo |
| [ ] | Lente cilíndrica Ø3/4 mm, vidro K9 | [AliExpress 1005012381204796](https://pt.aliexpress.com/item/1005012381204796.html) | R$ 59,59 | idem, se faltar espaço |
| [ ] | Prisma anamórfico | — | — | não achei opção barata; só se o feixe elíptico atrapalhar |
| [ ] | Filtro do sensor BD (início de linha) | — | — | se o sensor original não responder bem a 405 nm |

## Opções no Brasil

Pesquisa de 02/12/2026, com login no Mercado Livre: preços e prazos **conferidos** na página do
anúncio. "Nacional" quer dizer envio de dentro do Brasil. Os itens do ML marcados "China" são
compra internacional pelo Remessa Conforme: o ICMS (~R$ 25) é pago junto, não há imposto de
importação nessa faixa de preço e a entrega prevista era a partir de 10/12. Saem mais rápidos e
sem surpresa na entrega, mas mais caros que no AliExpress.

### Óptica (só há anúncios vindos da China)

| Item | Loja | Link | Preço | Situação |
|---|---|---|---:|---|
| Carcaça Ø12 × 30 TO-18 com lente, 5 peças | ML (China) | [MLB2073164948](https://www.mercadolivre.com.br/5pcs-to-18-metal-laser-diode-housing-with-lens-12x30mm/p/MLB2073164948) | R$ 122 + ICMS R$ 25 | conferido; a lente que vem junto provavelmente não é de vidro |
| Lente de vidro 405-G-2 M9 × 9 mm (colimadora) | ML (China) | [MLB2099756546](https://www.mercadolivre.com.br/405-g-2-m9x9mm-laser-lens-glass-collimating-lens-rtujhdf/p/MLB2099756546) | R$ 117 + ICMS R$ 24 | conferido; é a lente G-2 de vidro para 405 nm, a mesma do modelo; a descrição não diz a quantidade |
| Diodo 405 nm 100 mW CW, LD 5,6 mm | ML (China) | [MLB2080558907](https://www.mercadolivre.com.br/405nm-100mw-ld-56mm-cw-violetblue-laser-diode/p/MLB2080558907) | R$ 122 + ICMS R$ 25 | conferido; 100 mW basta para o uso (~80–100 mW) |
| Módulo 405 nm 100 mW focável (diodo + carcaça + lente) | ML (China) | [MLB2024949493](https://www.mercadolivre.com.br/modulo-de-diodo-laser-azul-violeta-405nm-100mw-focalizavel-p/p/MLB2024949493) | R$ 54 | só pela busca; módulo inteiro, de onde dá para tirar o diodo de reserva e a carcaça; o material da lente não é informado |

### Medição, fenda e segurança (com envio nacional)

| Item | Loja | Link | Preço | Situação |
|---|---|---|---:|---|
| Fotodiodo BPW34 | Usinainfo | [código 08482](https://www.usinainfo.com.br/fotodiodo/fotodiodo-bpw34-original-5367.html) | R$ 11,48 (pix) | conferido; melhor opção |
| Fotodiodo BPW34 Vishay, kit com 2 | ML (nacional) | [MLBU3687698380](https://www.mercadolivre.com.br/kit-com-02-pecas-foto-diodo-bpw34-vishay/up/MLBU3687698380) | R$ 29 | conferido na busca; há kits de 4 (R$ 40) e 5 (R$ 52) |
| Chapa de latão 0,5 × 50 × 500 mm | ML (nacional) | [busca "chapa latão 0,5mm"](https://lista.mercadolivre.com.br/chapa-latao-0,5mm) | R$ 39 | conferido na busca; é o menor tamanho e já basta |
| Chapa de latão 0,5 × 200 × 300 mm | ML (nacional) | [MLBU600195160](https://www.mercadolivre.com.br/chapa-de-latao-05mm-x-20cm-x-30cm/up/MLBU600195160) | R$ 78 | conferido na busca |
| Óculos OD8+ 190–550 / 800–1100 nm (FreeMascot) | Amazon BR | [B0CJ293FCP](https://www.amazon.com.br/dp/B0CJ293FCP) | R$ 284,30 + R$ 12,90 | conferido; em estoque, chega antes do Natal |
| Óculos FreeMascot 405/445/450 nm | ML (China) | [MLB2094847376](https://www.mercadolivre.com.br/freemascot-laser-safety-glasses-for-405nm-445nm-450nm/p/MLB2094847376) | R$ 429 | conferido na busca; mais caro que na Amazon |
| Óculos OD6+ 190–490 nm | ML (China) | [MLB2062880903](https://www.mercadolivre.com.br/gafas-de-seguridad-laser-190-nm-490nm-od-6-gafas-para-el-y/p/MLB2062880903) | R$ 286 | conferido na busca; não protege do IR |
| Óculos MCWlaser 190–450 / 800–2000 nm | Amazon BR | [B08CMK37ZM](https://www.amazon.com.br/dp/B08CMK37ZM) | R$ 682,10 | conferido; o preço subiu muito e vem do exterior |
| Pasta térmica | qualquer loja | — | — | item comum; compre junto com outro pedido nacional |
| Papel branco com alvejante óptico (alvo fluorescente) | papelaria | — | — | qualquer sulfite comum brilha sob 405 nm |

**Cuidado com óculos de "luz pulsada", "IPL" ou "laserterapia"** (R$ 59–229, envio
nacional, aparecem primeiro na busca do ML). São feitos para estética, não informam OD em
405 nm e **não servem**.

### Shopee

A busca do Shopee rende pouco para estes itens: quase tudo é ponteira 532 nm, módulo vermelho
ou produto sem relação. Itens úteis (conferidos com login em 02/12/2026):

| Item | Envio | Link | Preço | Situação |
|---|---|---|---:|---|
| Diodo laser violeta 405 nm 100 mW + placa 12 V (LaserDj) | Lages/SC | [Shopee 296043899.3359544836](https://shopee.com.br/product-i.296043899.3359544836) | R$ 94,05 (pix) + frete R$ 10,83 | conferido; **único 405 nm com envio nacional**. É peça de reposição de iluminação de palco: o diodo vem em módulo com driver 12 V, nota 4,0 e reclamações de peça com defeito. Serve como diodo de reserva se você tirar do módulo |
| Fotodiodo BPW34 Vishay, kit com 2 | São Paulo | [Shopee 1225978268.23999230874](https://shopee.com.br/product-i.1225978268.23999230874) | R$ 31,00 | conferido na busca; mesmo kit do ML |

Sem resultado útil no Shopee: carcaça 12 × 30, lente colimadora de vidro, óculos para 405 nm e
chapa de latão.

**Não encontrado no ML:** lente cilíndrica para laser de diodo (a busca só traz lentes de CO₂ e
de fibra). Para ela, o AliExpress continua sendo o caminho.

### Carrinho sugerido no Brasil

- **ML (China, imposto incluso, ~10 dias):** lente de vidro 405-G-2 M9 (R$ 141 com ICMS) e
  carcaças 12 × 30, 5 peças (R$ 147). Total ≈ R$ 288. Se a lente vier só 1 unidade, a segunda
  sai mais barata no AliExpress.
- **Usinainfo:** BPW34 (R$ 11,48 + frete); junte com outras peças da eletrônica.
- **ML (nacional):** latão 0,5 × 50 × 500 mm (R$ 39).
- **Amazon BR:** óculos FreeMascot OD8+ (R$ 297 com frete).
- **Diodo de reserva:** mais barato no AliExpress (SLD3236VF, R$ 84,59) ou no ML (100 mW, R$ 147 com ICMS).

Total do carrinho no Brasil, com o diodo do ML: 288 + 11,48 + 39 + 297 + 147 ≈ **R$ 783** (fretes
da Usinainfo e do latão à parte). Sai mais que o dobro da opção AliExpress, em troca de prazo
menor e imposto já pago.

## Total estimado no AliExpress (essencial + segurança + BPW34)

2 × 27,29 + 2 × 13,99 + 84,59 + 6,99 + 134,39 + 15,36 ≈ **R$ 324**, mais o imposto de importação.

## Apêndice — outros links encontrados

Anúncios que apareceram na pesquisa de 02/12/2026 mas não entraram nas tabelas acima, seja por
serem mais caros, menos claros ou não conferidos. Ficam aqui para comparação caso os principais
sumam. Resultados sem relação (lentes de CO₂, de fibra ou de solda, ponteiras de 532 nm e
lanternas UV) foram descartados.

### Carcaça e lente

| Item | Loja | Link | Preço | Observação |
|---|---|---|---:|---|
| Carcaça de metal TO-18 para 405/450 nm, 10 peças | ML (China) | [MLB2079005748](https://www.mercadolivre.com.br/10pcs-diode-housing-metal-case-for-to-18ld-405nm-450nm/p/MLB2079005748) | R$ 108 | vista só na busca; a medida não aparece no título |
| Adaptador de 12 mm para diodo laser | ML (China) | [MLBU5237188004](https://www.mercadolivre.com.br/adaptador-catomater-12mm-diodo-laser-suporte-montagem/up/MLBU5237188004) | R$ 40 | vista só na busca |
| Lente de vidro colimadora de 5 mm para 405 nm | ML (China) | [MLB-7010246206](https://produto.mercadolivre.com.br/MLB-7010246206-lente-de-vidro-colimante-de-5-mm-para-laser-azul-de-405-nm-_JM) | R$ 53 | vista só na busca; lente solta, sem a célula M9 |
| Lente colimadora revestida para diodo laser | ML (China) | [MLB-8062016886](https://produto.mercadolivre.com.br/MLB-8062016886-lente-colimadora-revestida-para-diodo-laser-bcftjhrfxvc-_JM) | R$ 67 | vista só na busca; não informa comprimento de onda |
| Lente de foco colimadora para 405–980 nm | AliExpress | [1005001419267809](https://pt.aliexpress.com/item/1005001419267809.html) | R$ 84,59 | nota 3,7 |
| Carcaça 18 × 25 mm com lente 200–2000 nm para TO-18 | Amazon BR | [B07GWM1VHS](https://www.amazon.com.br/dp/B07GWM1VHS) | R$ 95,78 | Ø18; não cabe na sela de Ø12 |
| Carcaça 18 × 45 mm com lente de vidro de 650 nm | Amazon BR | [B0788MBXK9](https://www.amazon.com.br/dp/B0788MBXK9) | R$ 128,31 | Ø18, lente para 650 nm |
| Carcaça 5,6 mm com lente G-2 M9 × 0,5, fundo sólido | eBay | [323080860477](https://www.ebay.com/itm/323080860477) | — | referência do tipo certo de peça; envio dos EUA |
| Carcaça 5,6 mm com vidro M9, Ø12 | Laserland | [produto](https://laserland.com/product/5-6mm-laser-diode-module-housing-hardware-component-with-m9-glass-diameter12mm/) | — | referência; loja estrangeira |

### Diodo 405 nm

| Item | Loja | Link | Preço | Observação |
|---|---|---|---:|---|
| SLD3237VF 405 nm 150 mW | AliExpress | [1005012137762981](https://pt.aliexpress.com/item/1005012137762981.html) | R$ 124,59 | alternativa ao SLD3236VF |
| SLD3236VF 405 nm 150 mW (outros vendedores) | AliExpress | [1005013214656582](https://pt.aliexpress.com/item/1005013214656582.html), [1005013712643190](https://pt.aliexpress.com/item/1005013712643190.html), [1005013663396891](https://pt.aliexpress.com/item/1005013663396891.html) | R$ 134–147 | mais caros que o da tabela |
| GH0401FA2K 405 nm 150 mW, monomodo | AliExpress | [1005012445401109](https://pt.aliexpress.com/item/1005012445401109.html) | R$ 340,99 | Sharp; caro |
| "405 nm 150 mW" genérico | AliExpress | [1005006372215900](https://pt.aliexpress.com/item/1005006372215900.html) | R$ 11,14 | preço suspeito; só para teste |
| Módulo 405 nm 100 mW focável (outros) | ML (China) | [MLB2084566789](https://www.mercadolivre.com.br/modulo-de-diodo-laser-405nm-100mw-focalizavel-azul-violeta-p/p/MLB2084566789), [MLB2061041769](https://www.mercadolivre.com.br/blue-violet-laser-diode-module-405nm-100mw-focusable-for-diy/p/MLB2061041769), [MLB2077745278](https://www.mercadolivre.com.br/405nm-laser-diode-module-100mw-focusable-blue-violet-for-diy/p/MLB2077745278) | R$ 59–114 | vistos só na busca |
| Módulo de linha 405 nm 100 mW (head parts) | ML (China) | [MLB2026056048](https://www.mercadolivre.com.br/line-laser-diode-100mw-blue-violet-head-parts-405nm-for/p/MLB2026056048) | R$ 49 | gera linha, não ponto; pode servir como fonte de diodo |
| Módulo 405 nm 200 mW 14,5 × 45 mm | Amazon BR | [B07D12MCCT](https://www.amazon.com.br/dp/B07D12MCCT) | R$ 543,34 | caro |

### Óculos

| Item | Loja | Link | Preço | Observação |
|---|---|---|---:|---|
| Óculos 405/450/520/532 nm OD4 (T1-F) | AliExpress | [1005004960798674](https://pt.aliexpress.com/item/1005004960798674.html) | R$ 177,59 | não cobre o IR |
| LASER TREE 190–550 e 800–1100 nm OD4+ | AliExpress | [1005012376489019](https://pt.aliexpress.com/item/1005012376489019.html) | R$ 234,54 | cobre o IR; mais caro que o LSG-1 |
| Óculos Revopoint OD5 405/445 nm | ML (China) | [MLB2046538809](https://www.mercadolivre.com.br/oculos-de-seguranca-laser-azul-od-5-para-405nm-445nm/p/MLB2046538809) | R$ 376 | visto só na busca |
| JILERWEAR 190–540 nm | Amazon BR | [B0D4XSGWXR](https://www.amazon.com.br/JILERWEAR-prote%C3%A7%C3%A3o-profissional-grava%C3%A7%C3%A3o-remo%C3%A7%C3%A3o/dp/B0D4XSGWXR) | — | preço não conferido |
| 180–540 nm para 405–532 nm | Amazon BR | [B0BCH15YH6](https://www.amazon.com.br/Comprimento-180nm-540nm-seguran%C3%A7a-Protection-Engraving/dp/B0BCH15YH6) | — | preço não conferido |
| MCWlaser OD6+ 190–540 nm | Amazon BR | [B08CQMX8J6](https://www.amazon.com.br/prote%C3%A7%C3%A3o-MCWlaser-190-540nm-t%C3%ADpicos-absor%C3%A7%C3%A3o/dp/B08CQMX8J6) | — | preço não conferido; não cobre o IR |
| 2 óculos 405/445/450 nm | Amazon BR | [B09DG9QX6F](https://www.amazon.com.br/405nm-445nm-450nm-%C3%93culos-prote%C3%A7%C3%A3o/dp/B09DG9QX6F) | — | preço não conferido |
| Laserlands OD6 Q-switch 355–1064 nm | Amazon BR | [B00U6TJAWY](https://www.amazon.com.br/Laserlands-%C3%93culos-prote%C3%A7%C3%A3o-Q-switch-seguran%C3%A7a/dp/B00U6TJAWY) | — | preço não conferido |
| IPL 400–650 nm | Amazon BR | [B08YJJLL13](https://www.amazon.com.br/%C3%93culos-seguran%C3%A7a-laser-nm-650-vermelho/dp/B08YJJLL13) | — | **não usar**: é óculos de luz pulsada |

### Medição, latão e lente cilíndrica

| Item | Loja | Link | Preço | Observação |
|---|---|---|---:|---|
| BPW34/BPW34S, 5 peças | AliExpress | [1005008109548530](https://pt.aliexpress.com/item/1005008109548530.html) | R$ 6,99 | pode vir SMD (BPW34S); prefira o DIP-2 |
| BPW34 Vishay, kits de 4 e 5 | ML (nacional) | [kit 4](https://www.mercadolivre.com.br/kit-com-04-pecas-foto-diodo-bpw34-vishay/up/MLBU3414087705), [kit 5](https://www.mercadolivre.com.br/kit-com-05-pecas-foto-diodo-bpw34-vishay/up/MLBU3567377415) | R$ 40 / R$ 52 | mesmo vendedor do kit de 2 |
| Medidor de potência piroelétrico até 200 mW | AliExpress | [1005010680350850](https://pt.aliexpress.com/item/1005010680350850.html) | — | não conferido; mesma categoria do TMP-2 |
| Cartão detector de IR 780–1500 nm (outro) | AliExpress | [1005012528138013](https://pt.aliexpress.com/item/1005012528138013.html) | R$ 226,81 | não comprar (use a câmera do celular) |
| Chapa de latão 0,5 × 200 × 500 mm | ML (nacional) | [MLBU761706295](https://www.mercadolivre.com.br/chapa-de-latao-05mm-meio-milimetro-x-20cm-x-50cm/up/MLBU761706295) | R$ 135 | maior que o necessário |
| Chapa de latão 0,5 × 200 × 290 mm | ML (nacional) | [MLBU1090350415](https://www.mercadolivre.com.br/chapa-de-latao-05mm-x-20cm-x-29cm/up/MLBU1090350415) | R$ 78 | igual à de 20 × 30 |
| Fita de latão H62, 0,05–2 mm, 1 m | AliExpress | [1005005312730004](https://pt.aliexpress.com/item/1005005312730004.html) | — | escolher a espessura de 0,5 mm |
| Mercado Metais (loja no ML) | ML | [página da loja](https://www.mercadolivre.com.br/pagina/mercadometais) | — | vende latão de 0,5 mm em vários tamanhos |
| Lente cilíndrica de vidro para gerar linha (110°) | AliExpress | [1005011748169731](https://pt.aliexpress.com/item/1005011748169731.html) | — | abre o feixe em leque; não é o que se quer para corrigir astigmatismo |
| Lente cilíndrica plano-convexa 8 × 10 mm, f = 39,55 mm | AliExpress | [1005009710378635](https://pt.aliexpress.com/item/1005009710378635.html) | R$ 185,59 | cara |
| Lente cilíndrica plano-côncava 10/20/32 mm, vidro K9 | AliExpress | [1005013460345380](https://pt.aliexpress.com/item/1005013460345380.html) | — | côncava; só se o projeto óptico pedir |
