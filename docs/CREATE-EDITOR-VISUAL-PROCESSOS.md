# Create — editor visual de processos (proposta de experiência e primeiro incremento)

**Status:** proposta para validação de produto; não implementada nem homologada.
**Referências:** [#127](https://github.com/stancato-cpqd/Living-Studio/issues/127), [#181](https://github.com/stancato-cpqd/Living-Studio/issues/181), [#189](https://github.com/stancato-cpqd/Living-Studio/issues/189), [#192](https://github.com/stancato-cpqd/Living-Studio/issues/192). Depende de alinhamento com ADR 004 e seus incrementos de frontend, não integra o piloto de leitura da #181.

## Objetivo do produto

Permitir criar processos novos e evoluir processos existentes em uma interface visual, sem editar JSON manualmente, sem depender de IA e sem modificar o core. Create é uma experiência do Living Studio, não outro produto. Seu resultado é uma minuta de uma definição formal, utilizável posteriormente por Explore, Experience e Learn, sujeita a validação e aprovação.

Não confundir o editor com o mapa ilustrado de consulta, um editor BPMN genérico, um simulador de jornada ou um editor de código. O mapa é uma representação do modelo, não sua fonte normativa. O editor de jornadas terá escopo próprio.

## Proposta de interface

Desktop: área de trabalho com estrutura e catálogos à esquerda, canvas central, inspetor contextual à direita. Navegação por teclado e modo de lista/formulário equivalente; painel lateral adaptado a telas estreitas, sem exigir drag para editar. Reaproveitar identidade e tokens do design system ativo; não alterar as telas públicas para viabilizar esta proposta.

```text
Living Studio / Create       [Processo ▾] [Revisão base] [Minuta]   [Prévia] [Validar]
┌──────────────────┬─────────────────────────────────┬──────────────────────┐
│ Estrutura        │  Fluxo / Estrutura               │ Atividade selecionada│
│ ▾ Macro A        │                                 │ Nome e descrição     │
│   A.1            │     [A.1] ───► [A.2]             │ Entradas e resultados│
│   A.2            │         │                       │ Papéis / RACI        │
│ ▸ Macro B        │         ▼                       │ Condições            │
│ + Macroatividade │       [B.1]                      │ Orientações          │
│                  │                                 │ Habilitadores / guias│
│ Catálogos        │  + Atividade   zoom / ajustar   │                      │
│ Papéis           │                                 │ Dependências         │
│ Artefatos        │                                 │                      │
│ Habilitadores    │                                 │                      │
│ Guias / Glossário│                                 │                      │
└──────────────────┴─────────────────────────────────┴──────────────────────┘
 Diagnóstico da minuta: erros, avisos e alterações pendentes          [Desfazer] [Refazer]
```

- Selecionar uma macroatividade para focar as atividades filhas; selecionar atividade, papel ou artefato para abrir sua ficha editável contextual.
- Criar, mover na hierarquia, reordenar, renomear e excluir com análise de referências. A posição do nó no canvas é apresentação; arrastar não muda a ordem ou regra de execução sem uma operação semântica explícita.
- Exibir setas somente a partir de relações identificadas; conexões de execução requerem intenção explícita, tipo/direção e condição quando aplicável. Ordem editorial, hierarquia, dependência de artefato e fluxo de execução nunca são equivalentes. Desenhar fluxo apenas quando o modelo representa esse vínculo.
- Alternar estrutura/fluxo e catálogos; edição por ficha, sem duplicação de informações. Busca e filtro por ID, nome e tipo. O canvas não precisa renderizar toda a densidade de um processo grande simultaneamente.
- Exibir mudanças em relação à revisão base e diagnósticos com navegação para o campo. Prévia deve usar os renderizadores de leitura existentes; não criar uma segunda implementação normativa.
- Tela pequena: estrutura e formulário em sequência; canvas pode ser consultado, mas todas as operações essenciais têm alternativa acessível.

## Cobertura desejada (roadmap, não MVP)

| Área | Comportamento de autoria |
| --- | --- |
| Processo | Identidade, propósito, escopo, versão independente, metadados, macroatividades, atividades e ordem de leitura |
| Fluxo | Transições explicitamente modeladas, condições, alternativas, paralelismo e validação contextual; não inferir fluxo do layout |
| Responsabilidades | Catálogo de papéis e vínculos contextuais, matriz RACI derivada dos registros normativos quando aplicável; não confundir papel, usuário e personagem |
| Artefatos | Catálogo, operações, entradas, resultados, relações e classificação visual; artefato não equivale a ticket |
| Orientações e habilitadores | Separar ações normativas do processo e ganhos do habilitador; referência ao bloco de orientação ao invés de duplicar texto; ganhos não são deveres |
| Conhecimento | Guias, glossário, critérios, políticas e indicadores de acordo com contratos ativos |
| Gestão do fluxo | Extensão opcional de catálogo, tickets, quadros, estados e regras; não impor Jira/FLSA a outros processos |
| Apresentação | Perfil visual, layout, arte e mascotes opcionais, sem mudar o motor ou regras do processo |

Criar uma família não herda convenções de Desenvolver Software. Novos IDs permanecem estáveis após renomear, com namespace por família; exclusão não pode quebrar referências. Para revisão antiga, preservação integral da fonte e criação de minuta sucessora explícita; nunca editar retrospectivamente revisão publicada ou alterar vínculos exatos de jornadas para a nova revisão.

## Arquitetura

- Frontend React + TypeScript conforme a direção aprovada na #181 (seleção de biblioteca de canvas, bundler e gestão de estado só após alinhamento com o frontend real). Avaliar suporte de grafo, acessibilidade, licenciamento, tamanho e manutenção antes de dependência adicional.
- Domínio de autoria separado de leitura, renderização e persistência: operações estruturadas, com identificação e pré-condições, histórico desfazer/refazer, objetos de recuperação e preservação dos campos não editados.
- O contrato de consumo de leitura (quando disponível) é projeção, não formato de escrita. Não editar HTML, BPMN exportado, JSON simplificado do mapa ou grafo 3D para reconstruir a fonte. Adaptar a fonte formal versionada e as extensões reais por contrato de autoria; manter ativos desconhecidos, metadados e campos não alterados. Nenhuma duplicação de regras normativas no frontend.
- Reusar o [adaptador](../tools/process_studio/adapter.py), os catálogos e registros, a prévia de autoria isolada e os validadores da plataforma. O [handoff de autoria](../contracts/process-authoring.schema.json) descreve evidências/decisões editoriais; não é, por si só, o formato normativo do processo nem um serviço de gravação.
- Para persistência local inicial, importação/exportação explícita de minuta de teste em ambiente isolado; sem acesso automático ao Git, sem dados privados persistidos no navegador compartilhado e sem converter a minuta em conteúdo publicável. Materialização do pacote candidato requer preservar extensões, caminhos, versão, histórico e assets; arquivos ausentes ou não suportados devem bloquear exportação normativa, não ser descartados silenciosamente.
- Interface de repositório de rascunhos substituível: local/protótipo primeiro; API autenticada e persistência compartilhada depois, com controle de concorrência por revisão/hash. Autoria humana e Process Author poderão usar o mesmo fluxo de validação, sem impor nenhuma IA ao usuário.
- Identidade corporativa via OIDC/Keycloak candidato; autorização por processo e operação no serviço confiável. Papéis conceituais: autor de conteúdo, revisor/aprovador, gestor de publicação e mantenedor do core. Nenhuma credencial no bundle, nenhum acesso de escrita ao core por autor, negar por padrão. UI não é barreira de segurança. Bloquear publicação colaborativa até gates e testes negativos da #192/#33.

## Incrementos propostos para aprovação

| Incremento | Entrega verificável | Limites |
| --- | --- | --- |
| CE-00 | Validar interação, layout e modelo de edição; fixture de outra família do Process Author | Esta proposta; sem mudança do site publicado |
| CE-01 | Protótipo isolado React/TS: carregar fixture, árvore de macroatividades e atividades, seleção no canvas, inspetor, editar nome/descrição e desfazer/refazer; criar nova macro/atividade em minuta experimental; exibir alterações e exportar/importar a minuta experimental sem perdas | Sem publicação, sem edição de fonte oficial, sem fluxo inventado, sem backend/login; exportação explicitamente experimental, não pacote válido por si só |
| CE-02 | Operações de hierarquia e relações explícitas; edição de papéis, artefatos e referências, condições; diagnóstico navegável, deletar somente com resolução segura de referências | Validar o mapeamento normativo com contratos ativos antes de ampliar operações |
| CE-03 | Autorizar formato de pacote candidato, materialização e validação Python, prévia integrada no mapa/clássico, diff de revisão, catálogos adicionais e perfis opcionais | Não alterar histórico/vigência; fixture multiprocesso e round-trip das fontes oficiais como testes, sem publicar alterações |
| CE-04 | API de rascunhos, identidade e autorização, revisão/aprovação/promoção, trilha de auditoria, recuperação e conflitos | Depende do desenho e aceite de #192/#33; habilitar colaboradores apenas após evidências |
| CE-05 | Evoluir recursos de autoria de apresentação e jornadas; assistência por IA opcional | Escopos e critérios próprios; integração futura com Sabiá sob contrato |

O primeiro experimento deve testar tanto criar uma estrutura inicial como revisar uma fixture existente. Expor somente campos suportados e deixar explícitas as lacunas. Não prometer que exportar o estado do protótipo equivale a publicar um JSON formal. A escolha de usar canvas para modelagem estrutural e inspetor para conteúdo detalhado, e o recorte CE-01, requerem validação de produto.

## Evidências para aceite do primeiro código (CE-01)

- Fixture fictícia (preferir a de oficina de bicicletas já usada pela #189) carregada sem regras específicas de Desenvolver Software; segunda minuta independente sem herança indevida.
- Seleção sincronizada entre árvore, canvas e ficha; alteração de nome/descrição refletida em ambas; IDs estáveis; criação, desfazer/refazer e estado de alterações funcionais; exportação/importação experimental com round-trip verificável e falha segura em arquivo não suportado.
- Sem escrita em fonte publicada, registro de vigência, core ou arquivos de jornadas; nenhuma credencial ou alegação de segurança inexistente. Não adicionar entrada pública Create até homologação.
- Testes unitários das operações e preservação, teste de interação desktop e mobile, navegação por teclado e foco, tema claro/escuro; verificação de tipos e build reproduzível quando o frontend entrar. CI conforme [política vigente](CI.md); executar regressão pertinente e registrar resultados reais.
- PR incremental separado, sem merge, com referência à #127; não encerrar issue até todos seus critérios. Coordenar interfaces com PRs do ADR 004 sem duplicar ferramentas nem alterar o escopo do piloto #181.

## Decisões abertas para produto

1. Confirmar o modelo combinado: canvas de fluxo/estrutura navegável e editável + fichas detalhadas, não reaproveitar diretamente o mapa de consulta como superfície de edição.
2. Priorizar a criação de novos processos, a revisão dos existentes ou ambas no primeiro uso real; CE-01 testa ambas com fixture sem comprometer a entrega final.
3. Validar o fluxo de revisão, permissões e publicação com gestores antes de habilitar escrita compartilhada.
4. Confirmar a extensão posteriormente para editor de jornadas, sem misturar sua semântica com autoria formal.
