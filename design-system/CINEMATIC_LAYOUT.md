# Cinematic Layout — v1.9.2

- Processo no topo, capítulo sobre a cena, controles imediatamente abaixo, histórico ao lado em desktop e abaixo em mobile, Kanban seguido de métricas. Tema claro original.
- O gradiente suaviza a imagem atrás do texto, sem alterar o asset. A heurística de balões penaliza interseção com o título. No mobile, o subtítulo é ocultado durante diálogos; permanece na abertura cinematográfica. Avisos, intros e resumo preservam suas sobreposições.
- Capítulos: botão junto aos controles, lista de aberturas na ordem da timeline. Selecionar pausa e navega para a abertura, usando a reconstrução existente. Retomadas são identificadas. Não cria eventos nem altera o processo.
- Métricas: WIP e throughput do nível métrico configurado, defeitos abertos e cycle time médio. Deltas comparam os estados antes/depois do conjunto de eventos do diálogo; sem amostra é distinto de zero. Os valores animam no relógio virtual e as variações recebem destaque. O botão de cada KPI abre gráfico até o cursor de eventos; o painel completo preserva contagens de ações e outcomes. Não infere produtividade nem variações percentuais.
- O painel completo é uma janela sobreposta; a faixa compacta permanece no layout. Em telas baixas, a página rola naturalmente. Não foram criados modos de layout adicionais.
- Nenhum novo campo de autoria. A compilação HTML offline segue o contrato anterior.

## Narrador (contrato 1.2)
Faixa inferior translúcida, sem avatar nem cauda, com contraste independente da cena. Reutiliza texto progressivo, relógio, botão de avançar e histórico. O painel de conversa e as animações de Jira devem respeitar a faixa. Reservar região inferior livre de rostos na autoria; dividir narrações longas.
