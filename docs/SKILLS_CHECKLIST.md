# Living Studio — checklist das skills

Atualizado em 2026-12-12. Escopo: pacotes candidatos de projeto, ainda não instalados. `[x]` significa verificação executada nesta revisão; não equivale a aprovação do conjunto para uso final.

## Contrato e coerência

- [x] Definir contrato editorial compartilhado v0.2, separado de `soft-glass.journey/1`.
- [x] Definir `HANDOFF_SCHEMA.json` com produtor, artefato, entradas, decisões com procedência, lacunas e evidência de validação.
- [x] Embutir cópias idênticas do contrato, schema, manifesto, dois adendos e oito contratos selecionados do kit nos dois ZIPs existentes.
- [x] Verificar hash dos arquivos compartilhados e de todos os oito contratos do kit em ambos os ZIPs.
- [x] Rejeitar handoff com baseline errado, referência insegura e estado `validated` sem teste/evidência.
- [x] Adaptar as quatro candidatas ao protocolo 0.2 e testar a passagem dos handoffs nos exemplos de atendimento e software; uso em conversa real ainda pendente.
- [ ] Conferir todos os contratos com a instalação real do player antes de declarar compatibilidade operacional.

## Skills existentes

- [x] Journey Author r2 lê contrato comum e valida handoffs recebidos antes de integrá-los.
- [x] Character Studio r2 separa proposta só textual de pacote com imagens; a proposta editorial não recebe `character.json` nem alegação de validação de imagens.
- [x] O validador da Character Studio rejeita `approved` no manifesto de rascunho. Aceite humano e registro na plataforma continuam estados externos com evidência própria.
- [x] Declarar Pillow e jsonschema como dependências da Character Studio.
- [x] Testar pacote de imagem candidato válido e rejeição de `approved`; testar handoff válido/inválido nos dois pacotes.
- [x] Recriar ZIPs, conferir CRC e registrar fonte em snapshot Git do projeto.
- [ ] Testar Character Studio em criação visual real, comparação de identidade e aceite humano.
- [ ] Executar compilação e importação real pela Journey Author com dependências do kit no ambiente de destino; não confundir validação do handoff com G09 concluído.

## Skills novas e jornada do zero

- [x] Criar candidata Process Designer: caso, processo opcional, etapas e premissas identificadas; contrato/handoff e dois exemplos validados estruturalmente. Uso conversacional e aceite seguem pendentes.
- [x] Criar candidata Workflow Designer: opção sem quadro e perfil de atendimento validado no schema e reducer; replay de cenário e cadastro no destino pendentes.
- [x] Criar candidata Story Director: outlines de atendimento e software com capítulos, beats, cursores e eventos do catálogo; conversão/compilação ainda pendentes.
- [x] Criar candidata Scene Studio: planos de ambiente, enquadramento, composição, participantes, âncoras e assets propostos; dois casos passaram validação cruzada com beats. Piloto e QA visual pendentes.
- [ ] Executar caso de atendimento iniciado apenas com uma ideia, incluindo opção sem quadro visível.
- [ ] Repetir com caso de software e detectar pressupostos específicos de CPQD fora do contexto.
- [x] Conferir nos exemplos a passagem `process → workflow opcional → story → scene`, com IDs, lacunas, decisões e baseline preservados. O briefing em conversa, Character Studio e integração final ainda precisam de teste conjunto.
- [ ] Instalar as seis skills somente depois dos testes conjuntos e da revisão do usuário.

## Repositório de projeto

- [x] Preservar r1 e registrar o código fonte das duas skills r2 em snapshot Git local do projeto.
- [x] Receber a URL `stancato-cpqd/Living-Studio` e confirmar acesso ao repositório privado.
- [x] Inventariar os cinco arquivos da pasta Drive `Living Studio` e comparar SHA-256 dos downloads com as cópias de trabalho; todos coincidiram. Preparar localmente o kit e a skill histórica expandidos, as skills r2 e documentos em árvore de 853 arquivos; `verify_frozen.py` passou para 237 arquivos.
- [x] Confirmar acesso e publicar a árvore preparada como arquivos individuais; ZIP interno expandido, com hash original documentado.
- [x] Mesclar a importação inicial; passar a versionar alterações futuras em branch/PR.

## Evidência e limites

Os testes locais confirmaram hashes, sintaxe Python, validação positiva/negativa dos handoffs e do pacote de imagens. A Process Designer candidata também passou na verificação de contrato compartilhado e em dois mapas estruturais (atendimento ilustrativo e software sem processo). Uma proposta textual não é submetida ao validador de imagens. O compilador completo e a importação ainda não foram testados; não há comprovação da experiência visual dinâmica. Expressões e poses no palco continuam dependentes de implementação no player. Os arquivos do Drive foram verificados e publicados em forma expandida no GitHub.

### Habilitadores estratégicos
- Validar catálogo e extensão da versão; preservar os blocos IA-assisted e gerar vínculos inversos a partir das atividades.
- Validar as duas perspectivas, glossário, documentação e temas; manter ícones outline acessíveis.
- Validar `enablerIds` opcionais no sidecar /2; distinguir aplicabilidade e uso demonstrado, Jataí produto e plataforma de reúso. Não inventar ações nem ganhos medidos.


## Onboarding compartilhado da plataforma

O tour é uma camada de apresentação, não uma atividade, evento ou beat. Use o motor ativo em `design-system/onboarding.js` e `design-system/onboarding.css`, com adaptadores independentes em `tools/journey_player/journey-onboarding.js` e `tools/process_studio/process-onboarding.js`. Preserve o snapshot do compilador e a chave de conclusão existente das jornadas; o processo possui chave própria. O botão Ajuda usa o mesmo ícone e posição na barra global, imediatamente antes de Configurações, em ambos os módulos; não o duplique na barra contextual da jornada. Ao evoluir menus, painéis ou seletores, revise as etapas, alvos e estados de prévia, mantendo ajuda para repetir, dispensa, foco restaurado, navegação por teclado, temas e mobile. O tour não deve criar eventos, alterar o cursor, mudar o JSON formal nem deixar histórico de navegação de demonstração. Use `skipTour` para QA não dedicado; execute também o teste específico do onboarding e as regressões de jornadas.

- Conferir ID e versão formal no handoff, vínculos, elenco e orientações. Testar promoção e retorno, histórico e links reversos. Separar compatibilidade técnica de revisão editorial.

### Relevância editorial por atividade e macroatividade

Consulte/atualize `process-content/relevance/<versão>.json` para a revisão exata do processo. Classifique cada vínculo de papel e artefato como principal ou secundário pelo propósito local, não apenas por RACI ou frequência. Priorize atores diretamente envolvidos e insumos/resultados definidores; preserve todos os demais no grupo “Outros” com contador e expansão local acessível. Nenhuma lista não vazia pode ficar sem principal. Não altere fontes formais publicadas, nem replique a classificação em beats ou sidecars de jornadas; relevância visual não muda responsabilidade, aplicabilidade ou rastreabilidade. Preserve a ordem em cada grupo, busca com expansão automática de ocorrências, leitura formal e galerias completas. Valide cobertura, ambos os temas, desktop/mobile, teclado e todas as jornadas.

- Em regressões do mapa, manter cobertura de todas as versões, jornadas, atividades e grupos aplicáveis, temas e tamanhos já testados. Usar foco sem rolagem e apenas uma atividade aberta por vez em testes de relevância; registrar progresso e diagnóstico de bloqueio. A CI separa compilação, verificação de publicação e cada suíte com timeout; só publica após sucesso integral.

- [ ] Na revisão histórica do painel de macroatividade, verificar a ordem objetivo → aplicabilidade → critérios de conclusão → habilitadores → atividades → papéis → artefatos → orientações; não mostrar atalhos redundantes. Nas atividades, agrupar habilitadores aplicáveis sem duplicar conteúdo nem inventar critérios locais; validar âncoras, temas e larguras, em todas as revisões e jornadas.

### Guias e técnicas
- Validar guides.json e referências de cada revisão, renderização Markdown segura, assets locais e busca.
- Verificar FLSA gerado do grafo/BPMN vigente, referências contextuais e inversas, Markdown/ZIP, temas e dispositivos.
- Preservar versões e jornadas anteriores; validar guideIds opcionais no sidecar /2 e evitar criar eventos ou obrigações.

- No índice do mapa, Habilitadores e Guias e técnicas compartilham lista compacta com divisor e superfície neutra, sem cards ou gradientes; mantenha o guia em página própria. Não reintroduza o atalho Como o processo flui: o guia FLSA (quando disponível) e a documentação preservam a leitura de fluxo, regras e relações formais derivadas do JSON. Valide nos dois temas e desktop/mobile.

### Perfis de papéis e contexto de origem

Nos perfis de papéis da galeria interativa, use uma hierarquia recolhível em três níveis: macroatividade (ícone e título), atividade (recuo, subtítulo e divulgação própria), responsabilidades contextualizadas por artefato. Os links para saltar ao mapa ficam distintos dos controles de expansão e têm nomes acessíveis. Na abertura a partir de macroatividade ou atividade, transmita ambos os IDs aplicáveis, expanda somente a macroatividade e a atividade de origem quando houver, dê foco ao cabeçalho, posicione a rolagem dentro do diálogo e sinalize o contexto atual com texto e destaque sutil. A partir da galeria, comece com macroatividades recolhidas; ao fechar, restaure foco e rolagem da origem, exceto quando o usuário navegar explicitamente para outro destino. Preserve todas as responsabilidades, links, versões, papéis secundários e fallback formal. Valide os vínculos de todos os papéis, a navegação contextual real, os dois temas, desktop/mobile e jornadas em Chromium e WebKit; não altere JSON formal ou replay.

### Relevância, aplicabilidade e fluxo alternativo

Todo artefato com ação Criar prevista deve ser principal na atividade e na macroatividade, mesmo quando a criação for condicional. Use schemaVersion 2 no perfil de relevância para novas revisões; perfis históricos v1 continuam legíveis. Priorize também insumos essenciais e resultados centrais atualizados, validados ou publicados. Condicional não significa secundário nem dispensa controle obrigatório. Diferencie criação se inexistente, atualização se impactado, consulta/reúso quando suficiente e validação quando houver avaliação efetiva; evite operação implícita. Preserve a condição específica em por_operacao, com responsabilidade e contexto. Classifique explicitamente cada ocorrência/operação no perfil versionado process-content/operation-flows/<versão>.json (normal ou alternativo); valide cobertura total. Condição, opcionalidade, reúso e relevância não definem fluxo alternativo. Reserve contorno tracejado + ícone de ramificação na cor da operação para desvios reais (Discovery simplificado, acionamento de Setup, correção/reteste). Operações normais mantêm o badge original, mesmo condicionais; clique/toque/teclado consulta condição e contexto da fonte, com foco restaurado. Se uma ação ocorrer em ambos os fluxos, exiba os dois badges e condições separadas. Use a mesma simbologia na atividade, inventário de macroatividade, ficha e operações previstas na jornada, nunca em eventos observados. Valide criação principal, cobertura e ambos os temas, desktop/mobile e jornadas sem reescrever referências versionadas.

### Aviso de versão histórica
- [ ] Validar entrada externa/direta, dispensa sem timeout, navegação interna, seleção de versão deliberada, preservação da rota/fragmento e fallback para o índice; ambos os temas e dispositivos, sem alterar vínculos de jornadas.

### Validação de CI
- [ ] Conferir o perfil e os grupos selecionados conforme [CI.md](CI.md), smoke de todas as jornadas/versões, resultados dos grupos e gate de publicação. Regressão completa em mudanças críticas e noturnas.

### Leitura orientada à execução (#134)
- [ ] Nas revisões com exceções operacionais, verificar objetivo → atividades → aplicabilidade e critérios recolhidos → recursos recolhidos. Nas atividades, verificar descrição, aplicabilidade, executores, revisão/decisão distinta e até três resultados previstos, sem alterar o perfil editorial. Expandir Informações complementares para todos os demais vínculos, condições, orientações, habilitadores, guias e exceções; testar busca, âncoras, teclado, toque, tema claro/escuro e regressões das jornadas. Obter aceite visual antes de publicar.
