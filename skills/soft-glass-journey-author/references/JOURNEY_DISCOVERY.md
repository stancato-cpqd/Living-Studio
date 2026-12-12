# Journey Discovery — entrevista de autoria, revisão 1

## Resultado esperado
Construir com o usuário uma jornada coerente, de qualquer domínio, sem exigir que ele conheça o funcionamento técnico do Living Studio. O briefing e o roteiro são independentes dos perfis instalados. O pacote executável, não: depende do registro, do schema e do compilador de destino. A descoberta é editorial, não uma macroatividade da história.

## Condução conversacional
- Se o pedido for apenas “quero criar uma jornada”, começar perguntando o tema, a finalidade e o público (em uma ou duas perguntas naturais). Se o tema já estiver claro, não perguntar novamente. Se houver fonte, ler e aproveitar as informações explícitas antes de perguntar.
- Fazer uma pergunta principal por rodada, ou até três questões curtas quando intimamente relacionadas. Não entregar um formulário de oito etapas. Em cada rodada, resumir apenas decisões novas, propor um caminho concreto e perguntar o próximo ponto de maior valor. Permitir “proponha você”, “não se aplica”, “a definir” e retomadas em qualquer ordem.
- Oferecer alternativas fundamentadas com exemplos daquele domínio, inclusive uma proposta inicial quando não houver processo desenhado. Não chamar proposta de política oficial. Distinguir fontes, decisões confirmadas, premissas fictícias, lacunas e itens não aplicáveis.
- Manter um briefing acumulado na conversa, usando `assets/kit/authoring/templates/brief.md` como mapa interno, não como formulário obrigatório. Não pedir repetição de informações já dadas. Ao retomar/revisar, recuperar decisões e fontes; perguntar somente o que falta ou mudou. Se usuário fornecer roteiro completo, pular a entrevista redundante.
- Não gerar arquivos por conta própria nem exigir aprovação a cada fala. Consolidar o arco antes do detalhamento e mostrar o briefing/roteiro resumido para revisão quando houver decisões materiais. Se o usuário delegar as decisões e pedir entrega imediata, avançar com premissas explícitas e testar o que for executável. Não bloquear em detalhes opcionais.

## Mapa de descoberta (adaptativo, não roteiro rígido)
| Dimensão | Investigar | Quando não se aplica |
|---|---|---|
| Propósito e público | O que a pessoa deve compreender? Demonstração, alinhamento ou explicação de trabalho? | Definir objetivo narrativo mínimo; não presumir curso/avaliação. |
| Domínio e caso | Situação inicial, problema, protagonista, resultado esperado; real ou fictício, fontes disponíveis. | Se caso não definido, propor exemplo sintético. |
| Processo | Existe processo formal? Limites, macroatividades, entradas, saídas, responsáveis e decisões. | Se não houver, usar arco narrativo e não inventar processo oficial. |
| Fluxo de trabalho | Sistema simulado, tipos de registro, níveis, colunas, transições, responsáveis, impedimentos e regras, apenas quando relevantes. | Se não for necessário mostrar o fluxo, escolher apresentação narrativa; explicar dependências técnicas restantes. |
| Pessoas e IA | Papéis, participantes, quem fala, quem executa e quem decide; conflitos e responsabilidades. | IA em cena e atores externos são opcionais; não inventar ações só para exibir IA. O modo técnico vigente é AI-Assisted. |
| Cenas e ambientes | Para cada momento: local, participantes, interlocutores, ação, intenção, enquadramento, pose corporal, expressão facial e evidência visual. Propor reutilização somente se fiel ao papel e ambiente. | Uma cena pode servir vários capítulos, ou um capítulo ter várias cenas. Não atrelar a cena automaticamente a status, nível ou macroatividade. |
| História e ritmo | Abertura, situação, desenvolvimento, decisão, desfecho; capítulos, falas naturais, acontecimentos, mudanças de tempo, exceções e retrabalho relevantes. | Não forçar complicações, sucesso ou encerramento de todos os registros. |
| Evidências e resultado | Artefatos, decisões, gates, métricas, fonte/unidade/período, evidências de resultado. | Não inventar KPI ou gate para preencher painel; observações fictícias explícitas. |

## Checagem de viabilidade, antes de detalhar todas as falas
Consultar catálogo de assets, registro e contratos do kit e, se disponível, a configuração real da instalação de destino. O catálogo embarcado é um retrato, não uma garantia de que a instalação tenha as mesmas referências.

Classificar separadamente cada necessidade como **disponível**, **reutilização proposta (aceite necessário se mudar significado)**, **cadastro pendente** ou **evolução do runtime/contrato**. Não fazer o usuário escolher IDs técnicos; traduzir suas decisões para as referências corretas. Nunca usar default CPQD para domínio desconhecido.

- Comercial: exemplo `library/samples/commercial.journey.json`, quatro referências `commercial@1`. Só usar se o pipeline, os atores, as âncoras e as métricas servirem ao caso. O valor de contrato observado não é KPI de receita calculado.
- Software CPQD: `cpqd@1` ou alternativa conforme política escolhida; não inferir que Discovery faz parte do processo formal.
- Atendimento/outro domínio: `single-level@1`, `generic@1` e perfil registrado compatível, somente se suas regras forem adequadas; não impor atendimento a outro domínio.
- História sem Kanban visível: `narrative@1` esconde chat, board e métricas, não elimina requisitos do schema, workflow ou motor; tem cenas/âncoras e onboarding próprios. Para uma história sem processo formal, usar apenas a representação mínima realmente válida e coerente. Não inventar tickets/ações de negócio para passar no compilador. Se o contrato exigir algo incompatível, registrar lacuna e manter roteiro editorial até suporte existir.
- Workflow, termos, métricas e catálogo novos: especificar o que se precisa cadastrar; registrar referência desejada como proposta, nunca como ID vigente. Novas fórmulas, tipos de evento e modalidades de interação podem exigir evolução do motor. Não editar o compilador, seu registro confiável, schema ou políticas para simular suporte.
- Novo personagem/ambiente: descrever papel, identidade, estilo Soft Glass, local, participantes, enquadramento, intenção visual, variantes e âncoras necessárias. Se criação de imagens for solicitada e estiver disponível, gerar referência visual consistente separada do pacote; sem ferramenta, fornecer briefing/prompt. Não fingir que imagem criada já está cadastrada. Solicitar cadastro visual à equipe da plataforma/Codex; verificar âncoras reais por cena/perfil antes de exportar. Não substituir papéis indevidamente.
- Expressões: planejar por momento/beat e personagem conforme `references/EXPRESSIONS_CONTRACT.md`; somente variantes do Arquiteto podem ser validadas no sidecar atual. Não prometer expressão no palco. Se faltar suporte, manter intenção textual separada.

Quando houver lacuna, apresentar em linguagem comum: o que pode ser feito agora, o que precisa de cadastro/desenvolvimento e uma alternativa fiel, se existir. Continuar com a roteirização conceitual mesmo com lacunas técnicas. Na entrega executável, bloquear requisitos indispensáveis não atendidos; alternativa estática/reduzida só com aceite explícito quando mudar a experiência pedida. Se usuário quiser entrega para Codex, preparar especificação de cadastro/evolução separada do Journey Package (não executável).

- Direção de cena: consultar `references/SCENE_DIRECTION_CONTRACT.md`. Se houver personagem novo ou variantes necessárias, preparar briefing para Character Studio e manter pendências de cadastro separadas. Não exportar campos de atuação/enquadramento não suportados.

## Pronto para roteirizar e pronto para compilar
- Roteirizar quando propósito, caso, público, escopo e participantes estiverem suficientemente definidos ou delegados. Cenas, fluxo e indicadores podem ser refinados conforme a conversa; manter lacunas identificadas.
- Compilar somente quando solicitado e quando houver caminho fiel com referências registradas, regras válidas, cenas/atores compatíveis, eventos e documentos completos. Incluir premissas e pendências no relatório separado. Se algo ainda depender da plataforma, entregar somente o que foi autorizado e distinguir claramente rascunho, pacote validado, prévia e pendência.
- A validação usa exclusivamente `authoring/author_package.py` e, quando houver sidecar de expressões, `scripts/validate_expression_draft.py`. Não prometer teste de importação real ou aceite visual sem executá-los.

## Exemplos de primeiras respostas (adaptar, não repetir literalmente)
**“Quero criar uma jornada.”** → “Qual tema você quer representar e o que quem assistir deve entender? Posso propor um caso completo a partir disso.”

**“Quero criar uma jornada sobre vendas.”** → “Podemos acompanhar uma oportunidade desde o primeiro contato até a decisão do cliente. Você quer demonstrar o processo comercial atual da empresa ou uma forma nova de vender com apoio de IA?” Na rodada seguinte, aproveitar a resposta para propor etapas, perguntar público ou como se registra a oportunidade, sem supor que CRM é obrigatório.

**“Quero contar a história de uma negociação, sem CRM ou indicadores.”** → “Vamos focar na conversa, nas decisões e nas mudanças de contexto. Qual é a situação inicial e quem participa?” Mais tarde, verificar se perfil narrativo instalado representa fielmente a história; se não, especificar a lacuna técnica sem forçar fluxo.

**“Quero uma cena inédita de uma reunião no cliente.”** → Confirmar quem aparece e o que deve acontecer; consultar cenas/âncoras existentes. Se não houver correspondência, especificar novo ambiente e personagens; prosseguir com o roteiro, sem usar ID fictício no pacote.

**“Já tenho o roteiro completo; gere o pacote.”** → Extrair decisões, validar referências e esclarecer apenas incompatibilidades indispensáveis. Não reiniciar entrevista.
