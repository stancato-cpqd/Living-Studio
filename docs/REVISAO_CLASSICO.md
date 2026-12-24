# Revisão da documentação clássica — #166

## Escopo e fonte

Auditoria da projeção das 32 atividades em 26.12.18 (revisão mais recente publicada), com conferência da vigente 26.12.16. A fonte formal de cada versão continua a mesma; não transportar ganhos da 26.12.18 para a 26.12.16. Nenhuma alteração normativa, promoção ou edição no mapa.

Cada registro abaixo foi confrontado com os blocos formais e as relações do catálogo. Entradas/resultados/referências são a partição de todos os artefatos vinculados; resultados incluem os recolhidos em Mais detalhes. A orientação Jataí é um bullet original quando existente; o ganho é exclusivamente o tooltip. As operações/condições de exceção preservam IDs e gatilhos, agrupando apenas metadados idênticos. Sobreposições narrativas não literalmente equivalentes permanecem quando a remoção poderia perder uma condição normativa.

| Atividade | Entradas / resultados / referências | A (RACI) | Jataí: orientação / ganho | Revisão editorial/contextual |
|---|---:|---|---|---|
| D.1 — Compreender o problema | 1 / 3 / 0 | RS | Não / Não | Discovery proporcional e sem ticket duplicado; sem vínculo Jataí. |
| D.2 — Explorar alternativas de solução | 1 / 6 / 0 | RS | Sim / Sim | Avaliação de alternativas de reúso como orientação; ganho separado. |
| D.3 — Avaliar hipóteses e viabilidade | 0 / 5 / 1 | RS | Sim / Sim | Experimentos com evidência real; avaliação de capacidades não é evidência de viabilidade. |
| D.4 — Definir e consolidar a solução | 3 / 4 / 0 | RS | Sim / Não | Decisão humana; orientação de encaminhar gaps, sem ganho artificial. |
| A.1 — Situar a entrega de valor | 3 / 0 / 0 | AN | Não / Não | Consulta inicial; nenhum artefato resultante presumido. |
| A.2 — Decompor a entrega de valor | 2 / 2 / 0 | AN | Sim / Sim | Decomposição condicionada; itens de integração/adaptação não duplicam tickets. |
| A.3 — Detalhar requisitos e regras de negócio | 1 / 4 / 0 | AN | Sim / Sim | Cobertura de requisitos e lacunas; ganho contextual separado. |
| A.4 — Analisar riscos, dependências e impactos funcionais | 2 / 4 / 0 | AN | Sim / Sim | Impactos, versões e dependências; regra não exige documento independente. |
| A.5 — Definir critérios de aceite | 2 / 3 / 0 | AN | Não / Não | Critérios observáveis por item; sem associação Jataí inventada. |
| P.1 — Definir a arquitetura | 4 / 5 / 0 | AR | Sim / Sim | Arquitetura, ADR e Setup proporcionais; orientação de avaliar gaps e ganho em tooltip. |
| P.2 — Projetar a experiência do usuário | 2 / 4 / 0 | UX | Sim / Sim | A experiência é condicional; orientação Quati e ganho de reúso. |
| P.3 — Definir o design técnico | 1 / 12 / 0 | AR | Sim / Sim | Design proporcional; integração/adaptação; exceções com gatilhos independentes e contexto comum agrupado. |
| P.4 — Definir estratégia e cenários de teste | 3 / 6 / 0 | QA | Sim / Sim | Estratégia definida por QA; cenários de contratos e limitações reutilizadas, não ferramenta de testes Jataí. |
| S.1 — Preparar repositórios e estrutura de software | 2 / 2 / 0 | PL | Não / Sim | Reaproveitar estrutura; somente ganho Jataí; nenhuma operação presumida como realizada. |
| S.2 — Preparar ambientes e acessos | 1 / 2 / 0 | PL | Sim / Sim | Dependências e acessos autorizados; orientação e ganho distintos. |
| S.3 — Configurar esteira de CI/CD | 4 / 3 / 0 | PL | Não / Sim | Esteira CI/CD; apenas ganho, evidência real. |
| S.4 — Configurar ferramentas de qualidade e segurança | 2 / 4 / 0 | PL | Não / Sim | Ferramentas e gates; somente ganho, sem confundir casos de teste com setup. |
| S.5 — Preparar recursos para execução com IA | 3 / 2 / 0 | PL | Sim / Sim | Contextualização IA quando autorizada; orientação e ganho separados. |
| I.1 — Implementar o item de desenvolvimento | 4 / 14 / 0 | DEV | Sim / Sim | Implementação e contribuição coordenada à plataforma; ganho separado. |
| I.2 — Implementar e executar testes de construção | 4 / 4 / 0 | DEV | Não / Não | Testes de construção e defeitos; sem vínculo Jataí. |
| I.3 — Revisar alterações | 11 / 2 / 0 | REV | Não / Não | Revisão independente, A=REV e execução conforme catálogo; sem vínculo Jataí. |
| I.4 — Integrar e verificar o item de desenvolvimento | 2 / 6 / 0 | DEV | Sim / Sim | Integração rastreável; compatibilidade de capacidades e ganho distinto. |
| V.1 — Preparar casos e condições específicas de teste | 4 / 3 / 0 | QA | Não / Não | Casos e condições conforme estratégia de QA; sem associação Jataí. |
| V.2 — Desenvolver e manter testes automatizados de validação | 3 / 4 / 0 | QA | Não / Não | Automação condicional à estratégia; evitar suítes duplicadas; sem Jataí. |
| V.3 — Executar testes de validação | 9 / 3 / 0 | QA | Não / Sim | Execução e evidências reais; somente ganho contextual; não tratar Jataí como ferramenta de testes. |
| V.4 — Validar com o cliente | 1 / 2 / 0 | ST | Não / Não | Aceite quando aplicável e autorizado; separar homologação externa. |
| V.5 — Avaliar resultados da validação | 8 / 4 / 0 | QA | Sim / Sim | Distinguir falha na solução, integração ou capacidade; orientação e ganho distintos. |
| R.1 — Preparar a release | 5 / 3 / 0 | GF | Não / Não | Composição da candidata e escopo incluindo itens sem épico; sem Jataí. |
| R.2 — Consolidar e versionar os artefatos da release | 5 / 5 / 0 | GF | Não / Não | Preferir conjunto já validado; transformação rastreável; sem Jataí. |
| R.3 — Validar a release | 9 / 4 / 0 | QA | Não / Não | Validar candidata e retestar após correções; sem Jataí. |
| R.4 — Verificar condições de disponibilização | 9 / 3 / 0 | GF | Não / Não | Decisão de disponibilização por autoridade competente; sem Jataí. |
| R.5 — Disponibilizar e comunicar a versão | 3 / 9 / 0 | GF | Não / Não | Disponibilização após autorização, não implantação; release parcial não fecha épico; sem Jataí. |

## Navegação

- O índice clássico é a raiz; Processos, breadcrumbs, seletor e retorno à vigente não direcionam ao mapa.
- O fluxo operacional está em Visão geral com BPMN, regras e relações, na mesma revisão. O histórico e suas comparações apontam para documentação, não mapa.
- Referências externas e jornadas permanecem identificadas como texto na leitura clássica; os documentos descarregáveis preservam a referência formal. A ação de retorno ao mapa é única.
- Catálogo e glossário são destinos canônicos. O catálogo formal de artefatos/templates permanece acessível pela referência formal; o glossário mantém os vínculos às seções de origem.

## Verificação

- Regra automática: cada atividade tem todas as âncoras formais uma vez e os ganhos/orientações mantêm independência; teste de links de todas as páginas clássicas e retorno exclusivo ao mapa; teste de seletor e fallback histórico.
- Comparação local da renderização das duas páginas de mapa (index.html e mapa.html) antes/depois nas revisões 26.12.16 e 26.12.18: idênticas.
- A renderização estática das duas revisões e do registro integral foi executada: sete versões publicadas, 839 páginas clássicas, nenhum link de saída indevido ao mapa, destino inexistente ou fragmento inválido. O Chromium local não pôde iniciar por restrição de socket do ambiente; aceite visual e regressão integrada dependem da CI e avaliação do PR.
