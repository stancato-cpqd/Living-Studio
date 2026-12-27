---
name: soft-glass-scene-studio
description: Descobrir, criar e evoluir ambientes canônicos vazios e gerar cenas completas pré-renderizadas para Living Studio. Usar para cenários em branco, biblioteca visual, evolução de ambientes ou cenas com personagens. Conduzir entrevista progressiva, propor reutilização e alternativas, preservar continuidade por capítulo e entregar imagens candidatas versionadas, sem composição em camadas.
---
# Soft Glass Scene Studio

Revisão 1.4 — cenas completas pré-renderizadas; contrato de colaboração 0.2. O candidato em camadas 0.1 é histórico, não utilizar para novas autorias.

## Modos de operação

Environment Discovery e Environment Evolution produzem referências compartilhadas de ambientes. Scene Generation usa as instruções de roteiro e handoff ao compor cenas de uma jornada.
- Environment Discovery: ler `references/ENVIRONMENT_DISCOVERY.md`, consultar biblioteca e conduzir entrevista antes de gerar um ambiente vazio. Não exigir roteiro.
- Environment Evolution: recuperar ambiente aprovado, esclarecer mudanças e invariantes, seguir a mesma referência e criar nova revisão sem sobrescrever.
- Scene Generation: seguir fluxo de cenas completas abaixo. Escolher ambiente principal por capítulo, variar poses e câmera sem trocar a arquitetura; registrar deslocamentos narrativos como exceções.

## Padrão de câmera
- Aplicar os defaults obrigatórios de ENVIRONMENT_DISCOVERY.md sem repetir perguntas: 16:9, médio-aberto, altura dos olhos, perspectiva natural e espaço suficiente para atuação. Na cena completa, variar posição, ângulo e escala da câmera durante a geração, preservando a geometria, mobiliário e luz do ambiente do capítulo. Não simular zoom pelo player.
- Na revisão do plano, peça ou sugira opções concretas quando a direção visual ainda estiver aberta: perto para expressão, mais longe para mostrar interação no espaço, de frente ou de lado, personagem sentado, em pé ou em movimento. Escolha câmera e marcação dos personagens para cada composição conforme a ação. Marque quando repetir deliberadamente uma câmera. A referência do ambiente orienta a continuidade espacial e a referência do personagem orienta sua identidade. Use a posição, a postura e a ação escolhidas no plano para dirigir a imagem.

## Entradas e entregas (Scene Generation)

- Receber roteiro e handoff da Story Director, fichas de personagens/variantes da Character Studio quando houver, briefing, processo e decisão de workflow. Validar handoffs recebidos com `python scripts/validate_shared.py --handoff <arquivo>`; conferir os arquivos referidos, não apenas o JSON.
- Ler `references/shared/SKILLS_CONTRACT.md`, manifesto, `HANDOFF_SCHEMA.json`, `SCENE_DIRECTION_CONTRACT.md` e `EXPRESSIONS_CONTRACT.md`; executar `python scripts/validate_shared.py --check`. Comparar kit/registro do destino com o snapshot antes de indicar disponibilidade.
- Entregar `scene-plan.json` conforme `references/SCENE_PLAN_SCHEMA.json` e handoff separado. Executar `python scripts/validate_scene.py <plano> <handoff> <roteiro>` para conferir beats, cenas, participantes e pendências; o roteiro precisa ser o outline real da Story Director.

## Fluxo ativo — imagens completas
1. Ler references/PRERENDERED_SCENES.md. Verificar referências publicadas com python scripts/check_composition.py --references (somente hashes) e visualizar a cena de referência em assets/published/. Receber arquivos canônicos reais da Character Studio e anexá-los à geração.
2. Agrupar beats por mudança visual relevante; escolher elenco, ambiente, postura, emoção, reações e enquadramento. Preservar mobiliário e iluminação. Não exigir imagem por fala.
   - Para uma jornada configurada, receba da Journey Author as entradas calculadas do pacote da jornada e do plano visual. Use as falas, os eventos, o elenco e as referências de cada composição. Inclua quem aparece em cena antes da primeira fala, como um agente chamado por outro personagem. Confira o elenco na imagem final contra o plano, incluindo a identidade de quem fala, de quem executa uma ação visível e de quem escuta.
   - Ao revisar cada geração, compare também a distância e o ângulo da câmera, a posição de cada personagem no ambiente e a postura. Gere de novo a composição que repetiu uma pose ou um plano por influência da referência.
3. Gerar cada cena completa como imagem horizontal 16:9 individual, sem UI, texto narrativo ou pranchas. Anexar referências canônicas e, quando disponível, cena anterior aprovada. Se não houver ferramenta capaz de receber referência, entregar plano/prompts e declarar limitação.
4. Comparar sequência e identidade, corrigir inconsistências, obter aceite humano. Medir âncoras de fala no raster final; verificar desktop/mobile. Entregar imagens imutáveis, hashes, dimensões, IDs/revisões, intenção, referências, mapa beat -> imagem, QA e handoff. Não inventar arquivos nem aprovações.
   - Quando a jornada usa balões sem âncora, conferir nomes e avatares na faixa de diálogo e testar a sequência no player.
5. Journey Author valida as associações editoriais; registro e compatibilidade no destino são separados. Não modificar Journey Package 1.0, runtime ou goldens; não chamar IA no build.

## Beats de narração (1.2)
- Narração não exige participante ou âncora de falante. Preserve os personagens reais visíveis e as ações dos eventos; reserve faixa inferior sem rostos/rótulos. Reutilize a imagem anterior se a composição servir. Não desenhe narrador, texto, balão ou legenda no raster. Valide a faixa no desktop e mobile.

## Uso compartilhado e processo formal

Sob Process Author, atuar apenas quando houver demanda de identidade visual, ilustração ou recurso de mapa, sem obrigar produção de cenas. Usar design system e recursos canônicos; entregar assets candidatos, IDs, alternativas textuais e evidência visual para aceite. Não redesenhar interface, grafo, responsabilidades ou atividade para acomodar um asset; não cadastrar ou promover automaticamente. Registrar handoff formal por processo/revisão.

Para jornada, receber de Story Director a atividade formal e participantes por beat; associe papéis e personagens apenas quando declarados na revisão. Não desenhar badges, estados de tickets, resultados, mapas ou descrição formal dentro do asset. O player deriva contexto e rastreabilidade a partir da definição e dos eventos, não da imagem. Não obrigar uma cena por atividade; preservar imagens e replay aprovados ao revisar somente vínculos.

Na autoria dentro do repositório, consulte primeiro o catálogo ativo (`tools.process_studio.catalog.ProcessCatalog`), a revisão exata e os contratos em `contracts/`, a biblioteca `assets/v2/` e o design system ativo. As referências embarcadas do kit v2.5.5 e os comandos de pacote autônomo preservam o fluxo de jornada legado; não os use como fonte normativa de processo. Não copiar regras, IDs ou associações de outra família. Para detalhes de implementação/QA consulte `tools/process_studio/README.md`, `design-system/` e `docs/CI.md`; para regras contextuais de Desenvolver Software, consulte exclusivamente `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md` e a fonte versionada.
