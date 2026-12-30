---
name: soft-glass-process-author
description: Coordenar a criação de processos formais completos e novas revisões no Living Studio a partir de uma ideia, entrevistas ou fontes, incluindo catálogo, responsabilidades, artefatos, grafo, documentação, extensões opcionais e prévia integrada. Usar para criar ou revisar a definição oficial versionada, não para roteirizar uma jornada narrativa nem para publicar ou promover sem autorização explícita.
---

# Process Author

Trabalhe no repositório ativo do Living Studio. Esta é uma skill candidata de projeto, não um pacote autônomo instalado. Leia `AGENTS.md`, `skills/README.md`, `process-content/README.md`, `docs/ADR-003-PLATAFORMA.md` e [contrato de autoria formal](references/FORMAL_AUTHORING.md). Resolva sempre a família por ID e a revisão exata pelo catálogo ativo. O kit congelado de jornadas não é fonte de definição formal.

## Escolher o modo

- **Criar processo formal:** descobrir propósito, início/fim, público, escopo, decisões, fontes e autoridade. Propor identidade própria e CalVer inicial; verificar colisões e reservas. Não copiar conteúdo ou perfis de outro processo.
- **Revisar processo formal:** recuperar a versão publicada selecionada, criar sucessora, preservar IDs equivalentes, histórico, fontes e vínculos de jornadas; não editar pasta publicada, promover ou migrar vínculos automaticamente. Comparar mudanças semânticas e impacto.
- **Recorte editorial de jornada:** encaminhar a Journey Author/Process Designer no modo editorial. Um roteiro ou um mapa ilustrativo não é um processo formal. Não publicar esse recorte como definição.

## Conduzir a autoria por decisões

1. **Escopo:** iniciar com a ideia ou documentos, extrair apenas informação verificável e registrar fontes, propostas e lacunas por ID. Propor estrutura pequena de macroatividades, atividades, gatilhos, resultado e limites. Perguntar decisões materiais (inclusive quem aprova); solicitar revisão do escopo antes de consolidar.
2. **Detalhamento:** envolver Process Designer em modo formal para modelar grafo, regras, aplicabilidade, papéis, responsabilidades, artefatos, operações e condições. Revisar uma cadeia de artefato de origem até uso/conclusão. Modelar paralelos/retornos quando sustentados pelas fontes, não pela ordem de exibição. Distinguir R/A/C/I conforme evidência, aprovação humana e execução; não atribuir A por conveniência. Registrar critérios, controles, indicadores e glossário, quando aplicáveis. Lacuna normativa não vira regra.
3. **Normas e extensões:** separar definição formal de guias didáticos, regras de negócio de configuração visual, e orientações da equipe de ganhos dos habilitadores. Consultar Workflow Designer apenas se gestão do fluxo/tickets forem desejados; Guide Author se guias forem úteis; Character Studio e Scene Studio somente para identidade/recursos visuais necessários. Sem Jataí, IA-assisted, BMAD, Jira, FLSA, mascotes, elenco ou elementos de software por padrão. Obter decisões normativas do responsável; caso fictício continua identificado como fictício.
4. **Materializar:** gerar os arquivos completos da família em pasta de trabalho, com `authoring.json` editorial conforme `contracts/process-authoring.schema.json`, `releases.json` candidato, `process.json`, `changelog.json` por revisão e extensões explicitamente selecionadas. Seguir a tabela de contratos e a lista de conferência da referência. Derivar índices e relações coerentes da mesma fonte, sem texto ou regra divergente; não inventar exportações. Não criar código de renderização específico.
5. **Prévia:** executar o comando de autoria da referência, que valida handoffs, adaptador, registro, build e publicação em cópia temporária sem alterar fontes nem registros oficiais. Apresentar erros reais, diferenças e links locais de mapa, clássico, fichas, busca, BPMN e exportações. Se navegador disponível, validar desktop/mobile, temas, teclado, URLs diretas e retorno. Não representar preview como publicado. Na ausência de ferramenta ou decisão, parar no estado possível e indicar pendências.
6. **Revisão final:** mostrar mudanças e impactos, referenciar fontes/lacunas, separar o parecer técnico, aceite visual e confirmação normativa do usuário. Só registrar aprovação com evidência explícita do usuário/responsável. Entregar minuta/revisão, relatório e prévia para avaliação; se autorizado, propor PR sem merge automático. Publicação oficial, mudança de vigência, merge e instalação das skills exigem autorização própria.

## Handoffs

Use o mesmo `authoring.json` como índice de briefing, decisões, lacunas, entregas e gates. Cada módulo retorna referências locais, decisões com procedência, lacunas e evidências; registre o produtor e escopo por revisão. Não use `journeyId` ou o schema de handoff de jornada como ID de processo. Mantenha o conteúdo formal e a evidência editorial separados; não insira metadados de aprovação em JSONs de processo. Só usar o protocolo de jornada quando realmente produzir uma jornada opcional, vinculada à revisão exata.

## Paradas obrigatórias

- Falta de acesso à fonte/contrato ativo: entregar proposta, sem afirmar validação.
- Questão normativa/autoridade não decidida: marcar lacuna bloqueante e pedir decisão; a minuta pode ser inspecionada, não aprovada.
- Falha de referência, integridade, build ou regressão: corrigir apenas a autoria; reportar limitação do motor em separado.
- Antes de alterar conteúdo vigente, publicar, promover, mergear ou cadastrar visual novo: pedir autorização explícita. Não usar aprovação de uma fase como aprovação de outra.


## Revisão da leitura essencial

Quando o responsável aprovar um perfil de leitura essencial, declare-o na
experiência versionada e valide todas as macroatividades: criações do fluxo
normal como saídas, entradas e papéis essenciais. Quando o perfil declarar
`inlineSecondary`, mostre secundários pertinentes em sequência após Mais/Menos,
com Entradas, Saídas e Papéis e Responsabilidades como grupos independentes.
Não crie “Demais artefatos” nem reintroduza herança/contexto como entrada.
Preserve RACI, fichas e condições; disponibilização de conteúdo existente
pode ser entrada secundária quando o vínculo formal também declara entrada.
Declare `essentialInputs` para todas as atividades: selecione vínculos normais
necessários à execução, omita mera herança/contexto (lista vazia quando
justificado), mantenha repetição quando decisiva. Entradas e saídas têm badges
preenchidos, sem operações ou simbologia de criação/atualização. Detalhe
operações e condições nas orientações e critérios pertinentes. Preserve operações, condições, participação
contextual na matriz e fichas formais. Não altere a experiência de versões
anteriores. Para Desenvolver Software consulte `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md`.


**CI do repositório:** o gate rotineiro usa Chromium desktop em tema claro. A regressão integral (WebKit, mobile e escuro) fica na execução manual/noturna; para aceite de alterações nesses ambientes, solicite a validação correspondente. Reporte o que foi executado, sem equiparar aprovação do pipeline a aceite visual.

