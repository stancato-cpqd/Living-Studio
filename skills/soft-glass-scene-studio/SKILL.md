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

## Personagens da biblioteca compartilhada
- Use referências reais de avatar e corpo inteiro de `assets/v2/asset-manifest.json` na raiz do repositório. Quando o roteiro referencia papel formal, valide a identidade escolhida contra o mapa versionado `process-content/<versão>/role-map.json`. Segurança e SRE já têm duas referências cada; não recrie identidades, nem gere poses antecipadamente. Para nova cena, anexe os corpos canônicos ao gerador, mantendo continuidade visual.

## Jornadas orientadas pelo processo
Receba da Story Director a atividade formal e os participantes por beat para orientar a composição, sem obrigar um cenário por atividade nem duplicar a definição do processo no manifesto visual. Preserve o replay e as imagens aprovadas em revisões apenas de vinculação.

## Visualização contextual do processo na jornada
O painel do processo e o mapa são interfaces independentes do visual da cena; não desenhe badges, mapas ou descrições formais nos assets. Preserve enquadramento e replay, inclusive quando a jornada retorna à mesma atividade. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Rastreabilidade de artefatos na jornada
O histórico dos artefatos é gerado pelo player a partir dos eventos e do cursor aplicado. Não incorpore vida do artefato, estado do Jira ou aprovação como texto fixo em imagens; mantenha cenas e replay compatíveis e reconheça o momento do commit. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Versão formal do processo

Consulte process-content/releases.json. Preserve processId e processVersion no handoff formal e no vínculo da jornada. Resolva fontes na pasta da versão. Registre lacunas sem usar a vigente como substituta de um vínculo existente. Respeite a identidade visual da versão recebida no handoff. Valide a cena na jornada correspondente após a montagem.

### Processos com grafo de execução versionado
Consulte o contrato `PROCESS_DRIVEN_JOURNEYS.md` e a fonte da revisão exata. Separe sequência, retorno, habilitação, acionamento e consolidação; agregações de apresentação não são atividades nem beats. Preserve jornadas legadas sem recatalogar papéis. Para Desenvolver Software 26.12.13, entendimento e decisão são essenciais com Discovery proporcional; Setup compartilhado é acionado apenas por lacuna; QA define a estratégia e execução de validação pode ser atribuída a profissional competente/autorizado (cliente em V.4 quando pertinente); GF autoriza a release de itens selecionados, distinta de validação de item e implantação. Épico fechado por entrega integral do software, não implantação. Não invente tickets, evidências, novas releases, conclusão ou reexecução de Setup para preencher uma narrativa.

## Guias e técnicas do processo
Preserve a versão formal exata. Consulte o catálogo `guides.json` quando existente; a aplicabilidade vem dos IDs `guias` nas atividades. Guias são material didático opcional, não novos passos, responsabilidades, eventos ou provas de execução. Encaminhe autoria/revisão à skill Guide Author. Em sidecars de jornada /2, `guideIds` opcionais só podem referenciar guias da atividade e versão selecionadas; não os adicione às jornadas históricas automaticamente. Verifique navegação, links, temas e mobile em mudanças que afetem apresentação.
