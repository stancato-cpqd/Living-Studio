# Gestão do Fluxo — #141, candidato para revisão

## Base e inventário

Base analisada: main b233c51f7ce66f178d344c2f5d930c9e99c90826 (CI crítico #172).
O documento considerado é Processo Desenvolver Software Atual - 2026.pdf, pp. 46–70,
SHA-256 5a6fbd4d3bd3d6399319d7b8a51ee28e01ac85a486462cd7b14081e78a5c37d3.
Não incluir o PDF nem capturas internas no repositório.

| Fonte | Entidade / projeção |
| --- | --- |
| 46–48 | níveis, tipos, desdobramentos, perfil produtos |
| 49 | workflows e de-para Jira de referência (não confirma instalação) |
| 50–55 | práticas, políticas, métricas e técnicas |
| 56–58 | FL1: seis colunas e critérios |
| 59–60 | FL2: dez colunas e critérios |
| 61 | FL3: seis colunas e critérios |
| 62–63 | cadências |
| 64–65 | classes de serviço |
| 66–68 | práticas daily, apoio e checklist de maturidade (revisão editorial pendente) |
| 69–70 | demais projetos: configuração OKR/comercial, FL2 e FL1; critérios e alguns de-paras pendentes |

O catálogo usa referências ao formal SEC-19–25 e SEC-11, artefatos e guias
da revisão exata. Os IDs de atividades, seções, artefatos e guias foram conferidos
nas fontes 26.12.16 (vigente) e 26.12.18 (mais recente). O catálogo é unificado;
essas duas edições têm opt-in separado. Nenhuma pasta publicada foi reescrita,
nenhuma edição foi promovida. As versões sem extensão preservam a experiência
anterior. O PR é candidato, não autorização de publicação.

## Limites e pendências de aceite

- Confirmar com responsáveis os nomes e condições divergentes, status Jira,
  pontos de compromisso FL2/FL3, atalhos de workflows (incluindo origens
  Todos), de-para da variante comercial e critérios não especificados.
- Revisar cobertura completa do checklist de maturidade/apoio e os vínculos
  contextuais iniciais; não propagá-los automaticamente a subatividades.
- Confirmar fontes e precedência de critérios, fechamento do épico por entrega
  integral, classes de serviço e cadências. Não confundir atividades com
  transições, nem criar papéis Jira a partir de participantes documentados.
- O catálogo consultivo oferece fichas, busca, entrada nativa, contexto na
  atividade e links às seções formais. A camada de relacionamentos #135 é
  uma projeção de dados opcional, sem alteração do mapa de execução.
- Validar visualmente os fluxos de ida e volta, gavetas, teclado/toque,
  desktop/mobile e claro/escuro antes de merge/publicação. Build, CI e as
  regressões complementares existentes continuam obrigatórios.

## Testes

Seguir docs/CI.md (#170): um módulo unitário pequeno (sem compilador ou browser)
verifica rejeição de referências inválidas, compatibilidade de revisão, edição
de JSON refletida em quadros, estados, contextos, fichas, busca e grafo opcional.
O gate crítico verifica a presença de saídas do catálogo no mesmo build.
Não há uma nova suíte de navegador nem recompilações adicionais. Como muda
contrato e projeção, a política existente seleciona regressão complementar
completa; não foi relaxada a classificação.
