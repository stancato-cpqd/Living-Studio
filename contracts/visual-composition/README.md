# Composição visual em camadas — histórico candidato 0.1 (issue #28)

**SUPERADO em 12/12/2026:** a decisão ativa é [cenas completas pré-renderizadas](../../docs/PRERENDERED_SCENES.md). Não implementar este motor nem usar este contrato para novas autorias. Preservado apenas para rastreabilidade. A auditoria da baseline foi aprovada no run 49007497069.

Estado: proposta de contrato para piloto, **não importável**, não suportada pelo player. Não é versão nova do Journey Package. A integração executável e sua versão serão definidas após piloto. O contrato 1.0, assets/v1, goldens e compilador fixado permanecem intactos.

## Auditoria da referência

Fonte: main 3d8b0dcf3f5493bf2dfa81a371e59e382d096519; compiler 5c8c8b14563a28debb5a5d414252a1e588889fe4. O engine verifica os bytes de assets/v1 e contracts/v1 contra o snapshot. O runtime build.py resolve o manifesto base e extensões confiáveis de apresentação (presentation_assets.py), incorpora DATA.scenes e DATA.cast (avatar/body) como data URIs no HTML, e DATA.beatDimensions e DATA.presentation.anchors definem a cena e as âncoras. O build do site extrai a capa diretamente de DATA.scenes. Imagens da skill não são fonte de publicação.

Inspeção direta dos seis WebP base (blobs Git abaixo) confirmou que **todos são cenas integradas, com elenco e objetos, não fundos vazios**:

| Cena | Git blob | Observação |
|---|---|---|
| discovery | 1c35f993ebaa5a0e5c4d324845633026c4b3d9d1 | reunião à mesa, três pessoas e IA flutuante, post-its |
| architecture | 7724d2fff0bf19166103f01c32afe09602b93aea | arquiteto gesticulando, analista, IA, tela e laptop |
| implementation | d6613294a57db6aad61882d4d60fa69c49ed81a4 | dois desenvolvedores sentados, IA, monitores |
| testing | c871f139fa6d187a78221543f14e2e271c4a339e | QA, IA, checklist, laptop |
| deployment | 5ffebad3cbfe49e17b093446d7bff1b72e9a7241 | QA, DevOps, IA e tela de implantação |
| results | 72592042789e83b18178289c045a3a5ff9970acb | reunião, cliente, arquiteto, IA e painel |

Identidade: 3D estilizado, expressões legíveis, olhos grandes e proporções caricaturais consistentes, materiais suaves, luz ambiente lilás/azul e luz quente nos rostos, plantas, crachás e figurino próprios. O avatar do arquiteto também foi inspecionado (bec3e93500accbe134a246215c580479bda4b839): cabelo cacheado escuro, óculos, barba e paletó azul. A imagem de palco é a referência principal; o avatar é complementar. O manifesto 0.6 declara 11 personagens; IA flutuante sem pernas, escala própria 0.43; existem arquivos adicionais do arquiteto, mas não são automaticamente variantes válidas.

Pacotes atuais: antifraude-ownership-demo (30 beats; seis cenas declaradas), planejamento-pessoas-importado (16 beats; discovery e architecture declaradas). Overrides podem mudar a cena efetiva; conferir DATA, não deduzir do capítulo. O site publicado não pôde ser acessado nesta sessão. **A equivalência com os bytes efetivamente servidos ainda é gate aberto.** Não confundir inspeção de blobs com inspeção do site. Usar o auditor abaixo para resolver esta lacuna antes de gerar novos assets.

## Contrato proposto

Schema candidato em [composition.schema.json](composition.schema.json), envelope independente com catalog e beats. A versão de composição e a versão do catálogo são explícitas e independentes do contrato de jornada; sem fallback para v1. Cada beat usa sceneId, framing, elenco por slot e variantId; postura, pose, expressão e orientação pertencem à variante real e são escolhidas por seu ID, não por cruzamento livre. Uma ferramenta editorial pode filtrar variantes por atributos. Estado de aprovação e registro no destino são externos; arquivo existente não significa aprovado.

Catálogo: ID imutável por revisão, proveniência por SHA-256 dos bytes da cena publicada, asset IDs e hashes, não caminhos ou URLs vindos da jornada. Para o piloto, cada enquadramento tem um fundo vazio próprio e slots calibrados sobre a imagem; a composição pode incluir primeiro plano para oclusão (mesa, cadeira), sem pessoas. Coordenadas normalizadas no palco (origem superior esquerda), retângulo x/y/w/h, escala derivada de fit contain e preservação da proporção; depth cresce em direção ao observador; anchors em coordenadas locais ao raster, convertidas para palco após fit. A variante declara enquadramento e posturas válidos por slot. A IA pode usar floating. Não refletir horizontalmente nem cortar silenciosamente; orientação só se catálogo oferecer. Uma cena sem participantes é válida quando o limite mínimo é zero.

Validação semântica obrigatória antes de execução (schema sozinho não prova): IDs únicos em cada namespace; beatId existe e é único; referências resolvem na versão exata; scene/framing existe; slots únicos, personagem não duplicado, max/min respeitados; variant pertence ao personagem e corresponde a slot/framing/postura/orientação; speaker da jornada tem âncora válida no palco ou política explicitamente definida para narrador fora de cena; retângulos cabem no canvas, layers ordenadas e sem colisão de profundidade ambígua; assets verificados por hash, transparência e tamanho; nenhuma URL/path arbitrária; rejeitar referências inválidas, sem escolha automática silenciosa. Catálogo confiável instalado no destino, não aceito como registro de produção de fonte não confiável. O envelope de piloto inclui catálogo para permitir validação isolada.

Player futuro: HTML determinístico pré-compilado, relógio virtual e estado integral por beat; entrada/seek/replay reconstituem exatamente o mesmo quadro. Transição somente quando composição muda, crossfade discreto, zero duração em reduced motion. Foco e balões derivados de âncoras; não alterar diálogo, Jira, eventos, cronologia, tema ou onboarding. Plano médio aberto preferencial editorial, não default automático. Rejeitar ausência de variante em modo novo; jornadas 1.0 seguem caminho legado intacto.

## Gate de piloto

Primeira proposta (não aprovada): architecture, arquiteto e IA, usando a cena publicada como referência e não substituindo o elenco legado; demonstrar sentado/em pé do humano, reação e planos médio aberto e corpo inteiro (close opcional se suportado), IA flutuante. Avaliar apoio no piso/cadeira, mesa como oclusão, escala, sombras, perspectiva e direção do olhar; comparar desktop/mobile e balões. Não gerar em massa nem alterar skills/compilador antes de confirmar referência publicada; depois seguir #20/#21/#22/#23 e piloto #25–#29. Aprovar imagem antes de cadastrar assets.

## Reproduzir auditoria

Após compilar o site (ver workflow journey-pages), executar:

```sh
python tools/visual_baseline_audit.py /tmp/journey-site --compare-live --output /tmp/living-visual-audit
```

O script extrai os bytes realmente resolvidos em DATA.scenes e DATA.cast, lista cenas efetivas por beat e âncoras, compara hashes com HTML servido no Pages quando solicitado e salva imagens e relatório JSON. Abrir os WebP/PNG extraídos do live para inspeção e comparar com as cenas do player; não usar thumbs de skill. Falha de rede ou divergência bloqueia a aprovação da referência. O script não altera site, não publica e não substitui inspeção visual no navegador.
