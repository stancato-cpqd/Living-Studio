# Cenas completas pré-renderizadas — decisão de arquitetura (#28)

Revisão editorial 1.0, aprovada em 12/12/2026. Substitui o fluxo candidato de composição em camadas 0.1. Não é contrato importável nem mudança do Journey Package 1.0. Os schemas, scripts e testes de camadas ficam como histórico técnico, fora do fluxo ativo; não gerar sprites, máscaras, slots ou objetos independentes para o palco.

## Referências mínimas
- Identidade de cada personagem: ID, rosto e corpo de referência, cabelo, pele, proporções, roupa, acessórios, anatomia; postura e emoção são instruções de geração, não assets obrigatórios.
- Ambiente: uma imagem canônica com layout, mobiliário, iluminação e paleta; não precisa estar vazio. Usar as imagens efetivamente publicadas, verificadas no run 49007497069, como referência obrigatória de estética. Na divergência, priorizar a representação de palco.
- Para a geração, anexar efetivamente os arquivos de referência relevantes. Não substituir anexos por descrição textual. Usar a cena anterior aprovada como referência auxiliar de continuidade, sem abandonar os canônicos. Se não conseguir fornecer as imagens ao gerador, declarar limitação e não afirmar fidelidade.

## Autoria
Journey Author agrupa beats consecutivos quando não há mudança visual relevante; define ambiente, elenco, ação, expressão, postura, orientação, plano, reações dos ouvintes e intenção. Character Studio fornece ficha e referências estáveis, sem produzir biblioteca cartesiana. Scene Studio gera uma imagem completa por mudança visual significativa, incluindo mobiliário, personagens, perspectiva, sombras e interações naturais. Gerar imagens individuais horizontais 16:9, sem balões, legendas, molduras, painéis ou texto narrativo. Reservar áreas legíveis para balões. Médio aberto preferencial; close, corpo inteiro e geral apenas quando justificáveis. Não trocar imagem automaticamente a cada fala. Não usar geração durante o build ou player.

## Controle de qualidade
Comparar cada imagem com as referências e a sequência: rosto, cabelo, roupa, acessórios, anatomia, escala, ambiente, luz, continuidade, olhar, emoção, mãos, pés, objetos e espaço para UI. Rejeitar deriva de identidade ou cenário; corrigir somente a imagem problemática. Aprovação estética é humana e separada da validação técnica. Guardar arquivo final imutável (PNG/WebP), SHA-256, dimensões, revisão, ID estável, referências usadas, prompt/intenção e evidência de aceite. Não sobrescrever imagem aprovada; reutilizar por ID/revisão. Sem imagens reais ou aceite, manter proposta editorial.

## Handoff e build
Entregar imagens completas e mapa editorial beatId -> imageId/revision, elenco presente e âncoras de fala medidas sobre cada raster final (coordenadas normalizadas, não herdadas da imagem anterior). Cada falante deve ter âncora legível; não inventar coordenadas antes de existir imagem. O mapa fica separado do Journey Package vigente. Após piloto, escolher a menor integração possível com compilador/player, verificando os recursos de catálogo e visualOverrides existentes. Registrar somente assets confiáveis, validar hashes e referências, rejeitar paths/URLs arbitrários. Build convencional não chama IA, não muda imagem entre builds, não altera v1. Seek/replay/pausa/reduced motion determinísticos; preservar diálogos, eventos, estados e métricas. Não prometer compatibilidade até testar o destino.
