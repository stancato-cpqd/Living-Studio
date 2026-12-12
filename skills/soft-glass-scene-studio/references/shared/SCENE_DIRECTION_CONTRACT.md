# Living Studio — direção de cena e linguagem corporal

Revisão 1.0 — adendo proposto para Codex, não implementado. Base: v2.5.5, adendo EXPRESSIONS_CONTRACT.md, Journey Discovery e aprovação do plano médio aberto como padrão preferencial. Não alterar o contrato executável legado nem goldens até aceite. Domínio independente: software, vendas, atendimento e outros.

## Enquadramento

| ID proposto | Plano | Indicação | Regra visual |
|---|---|---|---|
| close | Rosto/ombros | Reação, decisão importante, fala curta | Evitar cortar olhos, cabelo e balão; excepcional, não default |
| half-body | Meio corpo | Diálogo individual, explicação | Mostrar mãos se relevantes; preservar margem |
| medium-open | Médio aberto | Conversa em grupo, reunião, colaboração | Default preferencial para novas cenas; mostrar troncos, gestos, mesa e parte do ambiente |
| full-body | Corpo inteiro | Apresentação em pé, deslocamento, interação física | Mostrar pés e apoio, cenário suficiente |
| wide | Geral | Abertura de capítulo, mudança de ambiente, contextualização | Grupo menor no quadro, ambiente protagonista; manter legibilidade |

Usar o plano aprovado como referência, sem quotas fixas. Não mudar enquadramento apenas por troca de falante. Variar quando intenção, ação ou ambiente mudar. Preferir planos estáveis; transições discretas, sem zoom pulsante. Cena e capítulo independentes de workflow e status. Não simular afastamento com escala menor sobre fundo vazio: quando o raster original não contém o restante do ambiente/corpo, produzir novo enquadramento consistente ou compor cenário limpo com camadas. Preservar a área do palco, chat, indicadores, transportes e cronologia. Ajustar âncoras de balão por variante real; evitar sobreposição de rosto e gestos, incluindo mobile. Se não houver variante válida, manter enquadramento legado, nunca cortar personagem silenciosamente.

## Vocabulário de atuação (IDs propostos)

Face: `neutral`, `happy`, `thinking`, `concerned`, `surprised` (já definidos no adendo). Corpo, independente da face na intenção editorial:

| Pose | Descrição | Disponibilidade comprovada nos arquivos do Arquiteto |
|---|---|---|
| neutral | Postura natural, apoio estável | Corpo inteiro base; não é pose dinâmica cadastrada |
| explaining | Gesto aberto e atenção ao interlocutor | Imagem de pose |
| listening | Orientação para falante, gesto contido | Imagem de pose |
| presenting | Apontar para tela/quadro | Imagem de pose |
| reviewing | Analisar documento | Imagem de pose |
| working | Interagir com equipamento | Imagem de pose |
| reflecting | Mão no queixo, contemplação | Proposta |
| collaborating | Engajar-se na discussão | Proposta |
| concerned | Postura contida e atenta | Proposta; não confundir com face concerned |
| celebrating | Postura aberta de satisfação | Proposta |

Nos demais dez personagens, avatar e corpo inteiro base; variantes específicas ainda não comprovadas. Adaptar robôs e personagens não humanos à anatomia própria. Não exigir que todos gesticulem simultaneamente. Variar direção de olhar, mãos e ouvintes conforme intenção. Manter continuidade de posição e adereços. Não impor emoção com base em papel ou identidade.

## Contrato editorial, não importável

Journey Author registra por cena/beat, em roteiro ou Markdown separado: identificador de cena e beat, plano, ambiente, participantes, posição/orientação, fala/ação, expressão facial e pose de cada participante, intenção do ouvinte, assets disponíveis/necessários, âncoras e pendências. Exemplo: B-011, architecture, medium-open; architect: thinking + reviewing; ai-agent: listening (adaptar ao robô); documento na mesa. O exemplo é intenção, não combinação de imagens comprovada. O sidecar facial existente `.expressions.draft.json` continua separado e limitado ao contrato já estabelecido. Não adicionar framing, pose ou novo estado ao Journey Package vigente. Não criar segundo compilador. Não gerar todos os cruzamentos possíveis; planejar e produzir combinações necessárias às cenas. Se uma pose raster inclui rosto, ela é combinação fixa; só usar combinação realmente revisada. Não colar retrato na cena integrada.

## Handoff e implantação

1. Validar baseline e identificar quais fundos já incluem elenco, quais imagens são isoladas e quais âncoras existem. Usar piloto de uma cena com referência medium-open, alternativa full-body/wide e uma reação de ouvinte. Character Studio entrega candidatos e ficha/manifesto de assets; não registrar automaticamente.
2. Separar enquadramento, ambiente, composição e atuação da lógica de negócio. Avaliar variantes de cena prontas versus camadas com fundo limpo, escala/apoio, oclusão, ordem de profundidade e luz. Não prometer rig 3D com PNGs. Escolher técnica após piloto visual, não refatorar tudo. Validar uma imagem do rosto no balão como incremento independente conforme EXPRESSIONS_CONTRACT.md.
3. Definir schema/registro versionado só após prova; validação de IDs confiáveis, combinações existentes, cena/participantes e anchors; rejeitar paths, URLs, estados sem assets e campos desconhecidos. Preservar pacote antigo e não reinterpretar default legado. Opcional futuro por cena/beat, ausência = comportamento anterior. Não ativar skill até compilador/importador/renderer sincronizados. Não usar eventos de negócio para pose/expressão/câmera. Relógio virtual determina transições; pausa, seek, replay e reduced motion previsíveis; evitar deslocamentos e alterações de tempo/commit.
4. Comparar antes/depois desktop e mobile: identidade, proporções, enquadramento completo, rostos legíveis, alinhamento de balões, gestos/objetos, continuidade, transições, foco e reduced motion. Garantir que métricas, estados, diálogos, histórico, eventos, tempo, áudio e navegação não mudaram. Executar gates legados no ambiente de destino e novos casos positivos/negativos (assets inexistentes, personagem ausente, combinação não cadastrada, seek/reset). Atualizar goldens somente após aceite explícito. Se faltar capacidade, manter roteiro editorial e solicitar cadastro/evolução; fallback reduzido só com aceite se mudar experiência.
