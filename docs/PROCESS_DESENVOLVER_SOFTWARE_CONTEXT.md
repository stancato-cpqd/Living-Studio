# Desenvolver Software — contexto específico das skills

Este documento é contextual e não é um modelo para novos processos. As regras
normativas são a fonte e os perfis da revisão exata de **CPQD-DESENVOLVER-SOFTWARE**.
A vigência é resolvida no catálogo; consultar `process-content/README.md` e os
changelogs para diferenças. O conteúdo a seguir resume orientações históricas
antes dispersas nas skills; não propaga automaticamente IDs para sucessoras.

- Na v0.12, Ideia (ART-001) é entrada externa consultada em D.1; triagem e
  manutenção de ideias estão fora do processo. Iniciativa (ART-002) é criada
  em D.1, consultada em D.2 e atualizada em D.4 conforme decisão. Não transferir
  a criação para F.1 nem inferir outras operações. Os totais de 48 artefatos e
  32 subatividades descrevem revisões específicas, não requisitos de plataforma.
- Nas revisões com grafo tipado a partir de 26.12.13, entendimento e decisão
  são essenciais com Discovery proporcional; Setup compartilhado é acionado
  por lacuna. QA define estratégia; execução de validação pode ser atribuída
  a profissional competente/autorizado, incluindo cliente em V.4 quando
  pertinente. GF autoriza a release de itens selecionados, distinta de
  validação de item e implantação. Épico fechado por entrega integral do
  software, não implantação. Preserve condições e evidências da fonte e não
  invente reexecução de Setup ou conclusão para preencher uma narrativa.
- IA-assisted e Jataí são pilares do processo; IDP não é terceiro habilitador
  nesse recorte. Jataí produto em evolução não evidencia reúso da plataforma.
  Não atribuir ferramenta própria de testes ou responsabilidade por release.
  Orientações da equipe são blocos formais referenciados e ganhos concretos
  (qualitativos) são relações distintas; não duplicar no mapa. BMAD Method é
  método opcional sob IA-assisted nas revisões que o declaram.
- FLSA, Jira, níveis FL, critérios, tipos de tickets, estados/aliases e
  mascotes são específicos das vinculações de cada revisão. O catálogo FLSA
  de 2026 é uma referência, não prova de configuração real de Jira.
  Consulte `flow-management/` e o perfil de replay local; o contrato /2
  e o motor não inferem estados intermediários.
- Segurança e SRE são identidades da biblioteca compartilhada, não papéis
  obrigatórios de novos processos. Preserve o mapa de papéis e as referências
  de cada revisão, sem renomear a definição para encaixá-la no elenco.

As instruções de interface, navegação, densidade, tooltips, condições e testes
residem nos renderizadores e na documentação técnica ativa
[`tools/process_studio/README.md`](../tools/process_studio/README.md),
[`design-system/`](../design-system/) e [CI](CI.md), não nas skills de autoria.

## Discovery a partir da revisão 26.12.20 (proposta no PR)

- A oportunidade chega como Iniciativa Jira já registrada no processo de origem.
  D.1 compreende o problema, atualiza a Iniciativa, cria Registros do Discovery
  (único e evolutivo) e Fluxos e Jornadas AS-IS quando relevantes.
- D.2 cria Solução e, quando necessários, Experimentos; hipóteses ficam nos tickets.
  D.3 executa/conclui experimentos e avalia viabilidade técnica/econômica,
  riscos e dependências na Solução e nos Registros. Protótipo é independente,
  criado em D.2 ou D.3 quando útil. Descartes e decisões humanas são rastreáveis.
- D.4 consolida a Iniciativa e a decisão. Se prosseguir, PRD obrigatório (mesmo
  reduzido), Product Brief quando relevante ao negócio/comercial e UXDD TO-BE
  quando houver impacto UX. Validar Solução somente após documentos aplicáveis;
  gerar Épico vinculado por integração autorizada ou procedimento corporativo.
  Não criar Épico direto da Iniciativa nem repetir Discovery já realizado em
  Desenvolver Produtos. Defeito comum segue correção/reteste do item.
- RS responde pelas quatro atividades; UX participa conforme impacto, AN e
  demais especialistas conforme necessidade. C* indica consulta contextual
  explicitada no perfil; não inferir I. BMAD é opcional, não autoridade nem
  novo artefato de processo. A experiência principal mostra criações normais
  e entradas e papéis essenciais. A seleção `essentialInputs` cobre todas as
  atividades: Oportunidade aparece em D.1, não se repete por mero contexto;
  Registros do Discovery reaparecem quando decisivos, por exemplo em D.4.
  Entradas e saídas têm badges preenchidos sem operações visíveis; tooltips
  contextuais e orientações preservam operações e condições, e critérios
  pertinentes preservam as decisões. Mantenha entradas indispensáveis de
  análise, setup, integração, QA e release mesmo se já utilizadas anteriormente.
- Preserve versões anteriores, jornadas vinculadas e configuração Jira real.

### Revisão integrada 26.12.21 (candidata, issue #202)

Sucessora da revisão de Discovery 26.12.20: audita as 28 atividades de Análise, Projeto, Solução, Implementação, Verificação e Release, preservando as quatro atividades de Discovery. A leitura essencial distingue criação formal (inclusive condicional) de reutilização/consulta/atualização/validação/publicação, sem duplicar o mesmo artefato na mesma atividade. A ficha contextual mantém as operações e condições, a responsabilidade formal e a fonte oficial. A decomposição de Épico e tarefas técnicas depende da necessidade, atribuição e autorização vigentes; não redefine permissões do Jira. Defeitos conservam a política de registro e tratamento existente. O perfil editorial não altera o fluxo normativo por inferência. Aceite visual e CI integral precedem a reintegração.

A revisão 26.12.21 depende da revisão 26.12.20 (#201). Validar ambas na ordem de dependência e conferir o diff e o CI novamente após integrar a revisão anterior. O workflow de PR é disparado contra a `main`; usar essa base para a execução integral sem autorizar a publicação.

### Analisar na candidata 26.12.22 (issue #202)
A.1 Contextualizar recebe Épico, PRD e UXDD aplicável; A.2 decompõe o Épico, A.3 detalha requisitos/regras e dados, A.4 analisa impactos funcionais, riscos e dependências. Não repetir entradas por mera herança, nem tratar item independente como fluxo alternativo. Não criar documentos evolutivos por entrega. A.5 deixa de existir; os critérios de aceite continuam essenciais no refinamento contínuo, com QA e DEV, e o DoR é conferido antes da implementação. A.X mantém apenas o contexto formal de rastreabilidade e responsabilidades compartilhadas, sem bloco de etapa em Analisar. A criação da rastreabilidade Requisitos-Testes fica em P.4. Não alterar configuração Jira nem as versões históricas; aceite visual antes de reintegrar.
