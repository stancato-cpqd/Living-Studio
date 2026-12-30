# Skills do Living Studio

As oito skills de projeto suportam **dois fluxos de autoria independentes**.
São candidatas versionadas no repositório, não instaladas ou homologadas pelo
simples fato de existirem. Use os arquivos `SKILL.md` no checkout ativo.

## Começar pelo objetivo

- **Novo processo ou nova versão formal:** “Leia
  `skills/soft-glass-process-author/SKILL.md` e me ajude a criar/revisar o
  processo [tema]”. Pode iniciar só com ideia, fonte ou processo existente.
  Process Author conduz escopo → detalhamento → decisões normativas →
  materialização → prévia → revisão; só envolve os especialistas necessários.
- **Nova jornada ou revisão narrativa:** “Leia
  `skills/soft-glass-journey-author/SKILL.md` e me ajude a criar uma jornada
  sobre [tema]”. Journey Author coordena briefing → recorte editorial →
  workflow de simulação opcional → história → identidades/cenas → integração.
  Jornada livre pode não ter processo formal nem quadro visível.

| Skill | Responsabilidade | Contrato/entrega |
|---|---|---|
| [Process Author](soft-glass-process-author/SKILL.md) | Coordenar processo formal e revisão | Família/versionamento, handoff formal, prévia isolada, histórico |
| [Process Designer](soft-glass-process-designer/SKILL.md) | Modelar definição formal ou recorte editorial, em modos distintos | Grafo, regras, papéis, artefatos/ações; mapa editorial somente para jornada |
| [Workflow Designer](soft-glass-workflow-designer/SKILL.md) | Gestão do Fluxo formal opcional ou quadro de simulação | Catálogo/replay da revisão ou workflow-plan editorial |
| [Guide Author](soft-glass-guide-author/SKILL.md) | Autor de guias opcionais | Catálogo e Markdown versionados, sem criar regra normativa |
| [Journey Author](soft-glass-journey-author/SKILL.md) | Coordenar narrativa e compilação | Briefing, handoffs, pacote e validação |
| [Story Director](soft-glass-story-director/SKILL.md) | Arco, capítulos, beats, falas e intenções de eventos | Outline e handoff editorial |
| [Character Studio](soft-glass-character-studio/SKILL.md) | Identidades canônicas e recursos candidatos | Ficha visual, referências, evidência de consistência |
| [Scene Studio](soft-glass-scene-studio/SKILL.md) | Ambientes/recursos visuais e cenas completas | Assets/planos candidatos, QA de composição |

## Contratos e responsabilidades

- **Formal:** [contrato de autoria](soft-glass-process-author/references/FORMAL_AUTHORING.md)
  e [schema editorial de handoff](../contracts/process-authoring.schema.json).
  Use a família e revisão exatas, o adaptador, registro, catálogo e extensões
  ativos; fontes e decisões são distintas de propostas e lacunas. O processo
  não é roteiro, ticket, personagem, configuração de ferramenta ou histórico de
  execução.
- **Jornada:** [protocolo 0.2](../docs/SKILLS_CONTRACT.md),
  [schema de handoff](../docs/HANDOFF_SCHEMA.json),
  [manifesto de compatibilidade](../docs/CONTRACTS_MANIFEST.json) e
  [vínculo formal /2](../contracts/PROCESS_DRIVEN_JOURNEYS.md).
  A narrativa não reescreve processo nem comprova execução apenas por
  representar uma etapa. Para jornada vinculada, use revisão exata, não
  substitua pela vigente. Eventos, artefatos instanciados e cursor são do replay.
- **Compartilhado:** biblioteca `assets/v2/`, mapa visual opcional da família,
  design system e capacidades existentes. Papel formal, personagem e
  participante são identidades independentes. Use o manifesto de destino;
  não inferir identidade pelo nome.

Os snapshots embarcados do kit v2.5.5 preservam autoria autônoma de jornadas
legadas; não são fonte de publicação ou definição formal no repositório ativo.
A publicação seleciona compilador e contrato em `engine/`, `contracts/v1/`
e a biblioteca confiável. Não altere arquivos congelados ou hashes para
acomodar conteúdo.

## Prévia e aprovação

1. **Proposta/minuta:** procedência, escopo, decisões, lacunas e handoffs
   separados da definição executável.
2. **Validação técnica:** processo usa
   `python -m tools.process_studio.authoring --family <pasta> --output <pasta-nova>`
   para validar e gerar uma prévia integrada isolada. Jornada usa compilação
   canônica do destino, links e replay. Um schema válido não prova execução.
3. **Aceite visual e normativo:** revisão humana, registro separado, testes em
   dispositivos/temas e acessibilidade. Nunca converter teste em aprovação.
4. **Publicação:** requer autorização explícita; não editar snapshots,
   promover versão, cadastrar recursos ou mergear automaticamente.

A autoria não altera o renderer para encaixar um conteúdo. Consulte o
[Process Studio](../tools/process_studio/README.md),
[design system](../design-system/), [CI](../docs/CI.md),
[checklist](../docs/SKILLS_CHECKLIST.md) e [fonte de processo](../process-content/README.md)
para regras técnicas e QA. Convenções e decisões específicas de Desenvolver
Software estão no [contexto próprio](../docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md),
não são requisitos de novos processos.


## CI do repositório

O gate rotineiro usa Chromium desktop em tema claro; mobile, escuro, WebKit e regressão integral permanecem no perfil manual/noturno. Para autoria e aceite visual, use os dispositivos/temas pertinentes e registre as verificações reais de acordo com [CI](../docs/CI.md); não confunda publicação automática com aceite.
