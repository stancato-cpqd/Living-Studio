# Revisão semântica de operações por atividade — v0.12

18/12/2026 — [Issue #98](https://github.com/stancato-cpqd/Living-Studio/issues/98). Revisão editorial solicitada pelo responsável do processo. Catálogo: 48 artefatos, 32 subatividades e dois contextos adicionais; 342 interações antes e 340 depois. A classificação considera ação substantiva da atividade, distinguindo fluxo informacional e operação. Ideia é originada e mantida fora do processo; F.1 registra apenas a fronteira de triagem. Iniciativa é saída criada em D.1. Devolutivas de novas demandas saem para triagem externa, não são criação de Ideia no processo.

U = consultar/utilizar, C = criar, A = atualizar, V = validar, P = publicar. Ações combinadas permanecem quando distintas de fato (p.ex. experimentos, prontidão de setup, reteste) ou alternativas com condições (documentos e configurações reutilizados). Não se removeu a obrigação de controles reais nem se alterou autoridade de decisão, IDs de atividades/artefatos ou contratos de jornadas. A origem pode ser material externo preexistente ou atividade paralela; leitura anterior à criação não é automaticamente um erro em produtos existentes.

## Alterações de classificação

| Artefato | Atividade | Antes | Depois | Justificativa/contexto após revisão |
|---|---|---|---|---|
| ART-001 — Ideia | V.4 | C/U | — | Operação fora do escopo da atividade. |
| ART-002 — Iniciativa | D.1 | A/U/V | C | Criar a Iniciativa com o problema/oportunidade, usuários, contexto e resultados esperados, vinculando a ideia de origem quando houver. |
| ART-002 — Iniciativa | D.4 | A/U | A | Atualizar vínculo e resultado da solução quando houver mudança. |
| ART-002 — Iniciativa | F.1 | C/A/V | — | Operação fora do escopo da atividade. |
| ART-003 — Solução | D.2 | C/A | C | Registrar proposta candidata de solução. |
| ART-003 — Solução | D.3 | A/U | A | Relacionar evidências e viabilidade à solução. |
| ART-004 — PRD | D.1 | C/A | C | Iniciar PRD preliminar quando necessário, sem antecipar a solução. |
| ART-004 — PRD | A.1 | U/V | U | Consultar objetivos, escopo e divergências do PRD. |
| ART-005 — Hipótese | D.2 | C/A | C | Formular e registrar hipóteses testáveis. |
| ART-005 — Hipótese | D.3 | A/U/V | A/V | Avaliar evidências da hipótese e registrar conclusão ou incerteza. |
| ART-007 — Entrega de Valor | D.4 | C/A | C | Criar a entrega de valor vinculada à solução somente quando a decisão for prosseguir. |
| ART-007 — Entrega de Valor | A.1 | A/U | U | Consultar a entrega de valor para contextualizar o escopo. |
| ART-008 — Item de Desenvolvimento | A.2 | C/A | C | Criar itens de desenvolvimento a partir da decomposição colaborativa da entrega, sob condução do AN com RS e UX quando pertinentes. |
| ART-008 — Item de Desenvolvimento | P.3 | A/U + A | A + A | Refinar design específico no item.; Registrar necessidade de Setup Técnico e referenciar configurações ART-021 a ART-026 pertinentes, quando identificada. |
| ART-008 — Item de Desenvolvimento | I.1 | A/U | A | Registrar implementação e contexto no item. |
| ART-009 — Requisitos e Regras de Negócio | A.3 | C/A/V | C/A | Detalhar requisitos: criar registros novos ou atualizar requisitos existentes conforme impacto. |
| ART-009 — Requisitos e Regras de Negócio | A.4 | A/U | A | Refinar impactos e restrições nos requisitos. |
| ART-009 — Requisitos e Regras de Negócio | P.3 | U/A | A | Atualizar requisitos com AN quando decisões técnicas revelarem impactos; RS decide escopo conforme autoridade. |
| ART-009 — Requisitos e Regras de Negócio | A.X | U/A/V | A/V | Refinar e verificar suficiência dos requisitos para DoR compartilhado. |
| ART-010 — Critérios de Aceite | A.5 | C/A/V | C | Definir e registrar critérios de aceite verificáveis. |
| ART-011 — Fluxos e Jornadas | D.2 | C/A | A | Evoluir fluxos e jornadas para explorar alternativas. |
| ART-011 — Fluxos e Jornadas | A.3 | C/A/U | C/A | Criar fluxos novos ou atualizar fluxos existentes conforme impacto. |
| ART-011 — Fluxos e Jornadas | P.2 | C/A/V | C/A | Projetar a interação criando novos fluxos ou evoluindo os existentes. |
| ART-011 — Fluxos e Jornadas | A.X | U/V | V | Verificar suficiência do detalhamento de interfaces, experiência ou dados. |
| ART-012 — Protótipo | D.2 | C/A | C | Criar protótipo para explorar alternativas de experiência. |
| ART-012 — Protótipo | A.X | U/V | V | Verificar suficiência do detalhamento da experiência. |
| ART-013 — Dicionário de Dados | A.4 | A | U | Consultar o dicionário para avaliar impacto e sensibilidade. |
| ART-013 — Dicionário de Dados | P.3 | A/U/V | A | Alinhar dicionário de dados ao modelo e aos contratos. |
| ART-013 — Dicionário de Dados | I.1 | A/U | A | Atualizar detalhes de dados impactados. |
| ART-014 — Análise de Impacto | A.4 | C/A/V | C | Registrar a análise de impactos funcionais e dependências. |
| ART-014 — Análise de Impacto | P.1 | A/U | A | Aprofundar impactos técnicos na análise existente. |
| ART-014 — Análise de Impacto | P.3 | A/U | A | Atualizar análise de impactos de componentes e migração. |
| ART-014 — Análise de Impacto | A.X | U/A/V | A/V | Refinar impactos e verificar suficiência para DoR quando aplicável. |
| ART-015 — Registro de Riscos e Dependências | D.2 | C/A | C | Registrar riscos e premissas iniciais. |
| ART-015 — Registro de Riscos e Dependências | D.3 | A/U | A | Atualizar riscos a partir das incertezas avaliadas. |
| ART-015 — Registro de Riscos e Dependências | A.4 | C/A/V | A | Atualizar o registro com impactos, riscos e dependências identificados. |
| ART-015 — Registro de Riscos e Dependências | P.1 | A/U | A | Detalhar riscos técnicos no registro existente. |
| ART-015 — Registro de Riscos e Dependências | P.3 | U/A | A | Atualizar riscos/dependências quando impactados; tratamento pelo papel competente. |
| ART-015 — Registro de Riscos e Dependências | V.5 | A/U | A | Registrar riscos residuais. |
| ART-016 — Design Doc | P.1 | C/A/V | C/A | Definir arquitetura e decisões no Design Doc: criar se inexistente ou atualizar o existente. |
| ART-016 — Design Doc | P.2 | U/A | A | Registrar alinhamento de experiência e impactos técnicos. |
| ART-016 — Design Doc | P.3 | C/A/V + A | A + A | Detalhar design global ou específico no Design Doc.; Registrar necessidade de Setup Técnico e referenciar configurações ART-021 a ART-026 pertinentes, quando identificada. |
| ART-016 — Design Doc | P.4 | U/A | A | Incorporar necessidades de testabilidade ao Design Doc. |
| ART-016 — Design Doc | I.1 | U/A | A | Atualizar design impactado no PR ou revisão vinculada. |
| ART-016 — Design Doc | I.3 | U/V | V | Revisar coerência das alterações com o Design Doc. |
| ART-016 — Design Doc | V.3 | U/V | U | Consultar Design Doc para verificar aderência técnica e sistêmica da implementação. |
| ART-016 — Design Doc | A.X | U/A/V | A/V | Alinhar refinamento e verificar suficiência para DoR. |
| ART-017 — ADR — Architecture Decision Record | P.1 | C/A/V | C | Registrar decisão arquitetural significativa e alternativas em novo ADR. |
| ART-017 — ADR — Architecture Decision Record | P.3 | C/A/V | C | Registrar nova decisão técnica relevante, sem reescrever histórico de decisões. |
| ART-017 — ADR — Architecture Decision Record | I.1 | C/A | C | Registrar nova decisão ou decisão substituta quando necessário. |
| ART-017 — ADR — Architecture Decision Record | I.3 | U/V | V | Verificar aderência da implementação à decisão. |
| ART-018 — Diagramas de Arquitetura | P.1 | C/A/V | C/A | Criar ou atualizar diagramas para representar arquitetura e relações. |
| ART-018 — Diagramas de Arquitetura | I.1 | U/A | A | Atualizar representação impactada. |
| ART-019 — Contrato de API | P.3 | C/A/V | C/A | Criar contrato novo ou atualizar contrato existente. |
| ART-019 — Contrato de API | I.1 | U/A | A | Atualizar contrato impactado. |
| ART-019 — Contrato de API | A.X | U/V | V | Verificar suficiência do contrato para DoR. |
| ART-020 — Modelo de Dados | P.3 | C/A/V | C/A | Criar ou atualizar modelo de dados, restrições e migração. |
| ART-020 — Modelo de Dados | I.1 | U/A | A | Atualizar modelo impactado. |
| ART-020 — Modelo de Dados | A.X | U/V | V | Verificar suficiência do modelo de dados para DoR. |
| ART-021 — Estrutura Inicial e Dependências | I.1 | U/A | A | Atualizar dependências conforme mudança. |
| ART-023 — Configuração de CI/CD | V.2 | U/A | A | Integrar testes de validação autorizados à esteira. |
| ART-026 — Documentação de Setup | I.1 | U/A | A | Atualizar instruções impactadas. |
| ART-027 — Código-fonte | I.2 | A/U | A | Corrigir falhas encontradas durante os testes de construção. |
| ART-028 — Pull Request | I.4 | U/A/V | A | Registrar integração autorizada e identificar revisão no PR. |
| ART-029 — Resultados de Pipeline | R.4 | U/V | V | Conferir versão e gates nos resultados de pipeline. |
| ART-032 — Artefato de Build | R.2 | U/V | V | Conferir a identidade do pacote candidato e preferir promoção do mesmo artefato. |
| ART-032 — Artefato de Build | R.3 | U/V | V | Validar identidade do conjunto candidato. |
| ART-033 — Estratégia de Testes | P.1 | U/A | U | Consultar estratégia existente, atributos e necessidades de testabilidade. |
| ART-033 — Estratégia de Testes | P.2 | U/A | A | Atualizar necessidades de cobertura de experiência quando impactadas. |
| ART-033 — Estratégia de Testes | P.3 | U/A | A | Atualizar estratégia conforme necessidades de design técnico. |
| ART-033 — Estratégia de Testes | P.4 | C/A/V + A | C/A + A | Definir ou evoluir estratégia, cobertura e esforço de testes.; Registrar necessidade de Setup Técnico e referenciar configurações ART-021 a ART-026 pertinentes, quando identificada. |
| ART-033 — Estratégia de Testes | V.5 | U/V + A | V + A | Revisar adequação da estratégia diante de resultados.; Evoluir estratégia quando resultados ou lacunas indicarem necessidade. |
| ART-033 — Estratégia de Testes | R.3 | U/V + A | U + A | Orientar validação final pela estratégia vigente.; Retroalimentar estratégia quando verificações finais apontarem lacunas. |
| ART-033 — Estratégia de Testes | A.X | U/A/V | A/V | Refinar estratégia e verificar coerência global/específica. |
| ART-034 — Cenários de Teste | P.4 | C/A/V | C/A | Criar cenários novos ou evoluir cenários existentes. |
| ART-034 — Cenários de Teste | V.1 | U/A | U | Consultar cenários para derivar casos de teste. |
| ART-035 — Casos de Teste | V.1 | C/A/V | C/A | Criar casos novos ou atualizar casos existentes. |
| ART-035 — Casos de Teste | V.2 | U/A | A | Ajustar casos de teste para automação quando necessário. |
| ART-036 — Testes Automatizados | I.2 | C/A/V | C/A | Criar ou atualizar testes de construção; sua execução verifica a implementação. |
| ART-036 — Testes Automatizados | V.2 | C/A/V | C/A | QA cria ou mantém automação de validação conforme estratégia; DEV contribui com testabilidade e manutenção. |
| ART-037 — Massas e Condições Específicas de Teste | V.1 | C/A/V | C/A | Preparar massas, mocks e condições novos ou atualizar os existentes. |
| ART-037 — Massas e Condições Específicas de Teste | V.2 | U/A | A | Ajustar dados para integração às automações. |
| ART-038 — Rastreabilidade Requisitos-Testes | V.5 | U/V | V | Verificar cobertura e lacunas na rastreabilidade. |
| ART-039 — Evidências e Resultado da Validação do Item | V.5 | U/A/V | A/V | Consolidar os resultados reais e verificar suficiência das evidências para encaminhar correção ou reteste. |
| ART-039 — Evidências e Resultado da Validação do Item | R.3 | U/V | U | Reutilizar verificações válidas e identificar lacunas para validação da release. |
| ART-040 — Defeito | I.2 | C/A | C | Registrar defeitos identificados conforme fluxo; a correção ocorre na implementação. |
| ART-040 — Defeito | I.3 | C/A | C | Registrar novos achados caracterizados como defeitos. |
| ART-040 — Defeito | V.5 | A/U | A | Consolidar situação dos defeitos e encaminhar retorno. |
| ART-041 — Aceite do Cliente | V.4 | C/A/V | C | Registrar aceite ou devolutiva do representante autorizado quando requerido; QA/RS apoiam. |
| ART-041 — Aceite do Cliente | R.3 | C/A/V | C | Registrar aceite global quando requerido. |
| ART-042 — Release | R.1 | C/A | C | Criar registro da release com composição e versão pretendida. |
| ART-042 — Release | R.2 | A/U/V | A | Consolidar candidata com origem e identidade. |
| ART-042 — Release | R.3 | U/V | V | Validar o conjunto e a versão candidata. |
| ART-043 — Release Notes | R.1 | C/A | C | Criar notas de release a partir das mudanças. |
| ART-043 — Release Notes | R.2 | A/U | A | Associar notas à candidata. |
| ART-044 — Manifesto de Build/Release | R.3 | U/V | V | Conferir identidade da candidata validada. |
| ART-044 — Manifesto de Build/Release | R.4 | U/V | V | Conferir correspondência do conjunto. |
| ART-045 — SBOM — Software Bill of Materials | R.4 | U/V | V | Conferir aplicabilidade e correspondência do SBOM. |
| ART-046 — Instruções de Implantação e Migração | I.1 | C/A | A | Atualizar instruções de implantação e scripts vinculados quando impactados. |
| ART-047 — Evidências de Validação Final da Release | R.3 | C/A/V | C/A | Registrar evidências reais de validação final ou atualizar o registro com verificações complementares quando houver. |
| ART-047 — Evidências de Validação Final da Release | R.4 | A/U/V | A/V | QA atualiza recomendação fundamentada; REL verifica a suficiência dos registros; SEG contribui com controles. A verificação não é autorização. |
| ART-048 — Registro de Disponibilização | R.4 | C/A/V | C | REL registra decisão autorizada ou bloqueio e condições; QA recomenda, SEG subsidia; somente autoridade competente autoriza. |
| ART-048 — Registro de Disponibilização | R.5 | A/U/V | A | Registrar resultado real da distribuição autorizada, identidade, destino e comunicação; PL executa, REL confere/coordena; registro interno não é publicação. |

Validação pré-commit: consistência dos vínculos em ambos os sentidos, operações válidas e correspondência com por_operacao em todas as interações; referências da jornada Desenvolver Software preservadas. Testes de regressão atualizados para D.1 e demais origens. O CI integrado verifica publicação e regressões.
