## Três níveis, um fluxo de valor

Flight Levels organiza a coordenação do trabalho em diferentes escalas. Não são três equipes nem três departamentos. O nível estratégico trata oportunidades; o tático coordena entregas de valor; o operacional constrói e valida incrementos. O diagrama BPMN acima representa o grafo desta revisão, não uma automação obrigatória do Jira.

| Nível | Foco | Item de trabalho |
| --- | --- | --- |
| FL3 | Entender a oportunidade e decidir o encaminhamento | Iniciativa, Solução, hipóteses e experimentos quando aplicáveis |
| FL2 | Coordenar a entrega de valor | Épico |
| FL1 | Construir e validar unidades de desenvolvimento | Histórias e outros itens de desenvolvimento |

Uma ideia pode chegar de fora do processo; não se confunde com uma solução aprovada. Para oportunidades com incerteza relevante, a investigação explicita hipóteses e experimentos e a decisão fica registrada; o PRD consolida a solução conforme aplicabilidade. O entendimento e a decisão não desaparecem em demandas simples — a formalização é proporcional.

## Da oportunidade à entrega

1. **Descobrir Solução:** entender a necessidade, avaliar alternativas e decidir prosseguir, adiar ou descartar. Evitar assumir a primeira solução como resposta.
2. **Analisar e projetar Entrega de Valor:** análise e projeto podem avançar em paralelo e se retroalimentar. O épico representa a entrega; itens menores delimitam incrementos verificáveis.
3. **Realizar Setup Técnico:** preparar capacidades quando uma lacuna impede a execução. Quando ambientes, acessos, dependências e esteiras já estão prontos, consumir a capacidade existente; não transformar setup em uma barreira repetida.
4. **Implementar e validar:** construir o item, revisar, integrar, preparar condições e validar resultados. Correções, revisão e retestes são ciclos normais no FL1. Reabra Analisar ou Projetar somente se uma definição anterior exigir revisão substancial; se a solução se tornar inviável, reavalie-a no FL3. Acione Setup por lacuna de capacidade, não por falha comum.
5. **Disponibilizar Release:** consolidar os itens selecionados em candidata identificada, validar e decidir disponibilização. Item validado pode aguardar uma release futura; não é necessário esperar todos os épicos para consolidar candidata. A entrega efetiva do escopo integral encerra o épico, não a simples implantação.

## Visualização dos itens no Jira

Os níveis oferecem perspectivas complementares. Use os vínculos entre itens para navegar da hipótese à entrega e desta ao incremento. A configuração concreta de campos, quadros, automações e permissões depende da governança Jira; este guia não introduz novos estados obrigatórios. Um Defeito de História é uma subtarefa; a rejeição e a correção/reteste pertencem ao ciclo normal do FL1. Uma Falha independente continua sendo um item próprio. Retorno excepcional de definição não presume mudança automática de estado Jira.

## Exemplo ilustrativo

Uma oportunidade de autosserviço exige compreender o problema de acesso, testar alternativas de configuração e decidir a solução. Uma entrega de valor pode permitir o primeiro acesso autônomo; duas histórias podem tratar a criação e a confirmação. Análise e arquitetura negociam contratos e critérios. Se a infraestrutura já existe, não há novo setup; se falta autorização, aciona-se apenas a lacuna. Cada história é validada e uma candidata seleciona os itens prontos. Um defeito de autorização que contraria a regra definida retorna à implementação do item e os testes afetados são reexecutados. Se a regra estiver incorreta, reabra Analisar; se a candidata revelar defeito no software, retorne ao item e revalide a candidata antes da autorização.

## Coordenação e aprendizado

- Dimensione WIP pela capacidade do serviço e observe envelhecimento, bloqueios, vazão e tempo de ciclo.
- Realize replenishment para decidir o que puxar com base em capacidade, risco e prioridade; a daily trata o fluxo, não a prestação de contas individual.
- Faça review de entregas e retrospectiva das políticas e gargalos. Use feedback de operação para alimentar novas oportunidades.
- IA pode resumir evidências, sugerir inconsistências e apoiar a análise de fluxo. A decisão, aprovação e responsabilidade continuam humanas.

As regras e condições das atividades permanecem no processo formal; este guia explica seu uso.
