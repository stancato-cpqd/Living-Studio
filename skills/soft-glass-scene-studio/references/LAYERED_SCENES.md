# Ambientes em camadas — contrato candidato 0.1

## Referência e planejamento

As seis imagens em assets/published são cópias exatas das cenas resolvidas no site (run 49007497069). Verificar hashes e visualizar a cena original. Todas contêm elenco: servem como referência, não fundo reutilizável. Preservar CGI 3D estilizado, materiais, perspectiva, paleta lilás/azul, luz ambiente e luz quente, mobiliário e continuidade. Não substituir imagens existentes. Para novo ambiente, usar a referência publicada mais próxima, explicar diferenças e solicitar aceite antes de expandir.

Receber beats, intenção, elenco e variantes reais ou propostas da Character Studio. Escolher o plano por intenção narrativa. Cada view representa um enquadramento real: não afastar artificialmente personagem sobre fundo vazio. Produzir apenas as views necessárias ao piloto. Separar:
- background: imagem opaca do ambiente sem pessoas, com perspectiva, piso, mobiliário, decoração, telas e iluminação fixos;
- foreground: no máximo uma camada fixa de oclusão, agrupando os elementos que devem ocultar partes dos personagens, com alpha real e alinhamento ao fundo;
- slots: retângulo normalizado, profundidade, posturas e orientações permitidas. Maior depth fica à frente. Calibrar ponto de apoio, escala, perspectiva e direção da luz com a variante real; documentar posição de pés/quadril e âncora de fala, não inventar encaixe.
- elenco: seleção explícita de characterId/variantId por slot, jamais raster recolado ao fundo. Variantes sentadas exigem cadeira e altura compatíveis; flutuantes não precisam de apoio. Reservar margem para balão e rosto. Não combinar pose e expressão arbitrariamente.

Cada view tem min/max participantes (zero quando fizer sentido), slots únicos e profundidades sem empate entre camadas que podem coexistir. Retângulos cabem no palco; origem superior esquerda. Uma foreground ocupa a caixa declarada, sem pessoas. Para o piloto, manter a mesma proporção de palco entre views e documentar continuidade de objetos e câmera. Não assumir que o schema garante aparência: compor prévia usando as imagens reais e conferir em desktop/mobile. Verificar sombra/oclusão, luz, escala, pés/mãos, rosto, balões, foco e continuidade. Sem ferramenta de imagem, entregar somente plano e handoff editorial, sem manifesto de imagens. Não criar assets em massa antes do aceite do piloto.

## Entrega independente

scene-composition.json: format = soft-glass.scene-composition-draft/1, compositionVersion = 0.1-draft, revision inteiro, scene ($defs.scene do schema local), assets (lista de $defs.asset), files (assetId -> images/*.png ou webp). Referências do scene apontam para journeyId, sceneId e SHA-256 publicados. Cada view declara framing, backgroundAssetId, minParticipants, maxParticipants, slots e foreground. Todos os arquivos referidos devem existir; fornecer identity.md (geometria, luz, continuidade, referência visual), qa.md (verificações e limitações) e prévia composta separada. Não inserir status approved no manifesto. Não registrar automaticamente. O manifesto é um fragmento candidato de catálogo, não um Journey Package importável.

Executar scripts/check_composition.py <pasta> para validar schema, referências, IDs, associação de arquivos, hashes, dimensão, MIME, alpha, limites de participantes, retângulos e profundidade. Revisar ausência de pessoas no fundo e camadas de objetos manualmente; a validação não prova isso, nem encaixe, identidade, aparência, aceite ou registro. A Journey Author integra catálogo e beats depois; motor e versão executável continuam futuros.

## Simplificação aprovada (12/12/2026)
Mobiliário e objetos são parte do cenário, não entidades configuráveis. Cada enquadramento tem fundo fixo com mobiliário e, somente se necessário, uma camada transparente fixa de oclusão (maxItems: 1). A Scene Studio entrega essa camada já calibrada; a Character Studio não inclui objetos de cenário no raster do personagem. A Journey Author não seleciona, move ou anima objetos; seleciona apenas sceneId, framing, cast, slotId e variantId. Não multiplicar assets por objeto. Para piloto sentado, usar mesa fixa e posição calibrada; para em pé, usar posição desobstruída. Não alterar v1.
