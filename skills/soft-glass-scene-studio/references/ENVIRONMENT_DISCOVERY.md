# Environment Discovery

Consultar acervo antes de propor novos locais. As seis imagens legadas são referências de estética, não ambientes vazios. Não vincular ambientes a etapas fixas de software.

Entrevistar progressivamente, uma ou duas perguntas por vez, aproveitando respostas anteriores. Descobrir finalidade, tipos de interação, ocupação típica e máxima, pessoas sentadas/em pé/circulando, privacidade, objetos, zonas, mobiliário, circulação, pontos focais e enquadramentos necessários. Propor alternativas concretas e recomendar reutilização quando suficiente. Diferenciar espaços pela arquitetura e função, não pelo conteúdo dos monitores. Para uma biblioteca, descobrir famílias de interações antes de fixar quantidade.

Confirmar briefing antes da geração: ID proposto, finalidade, usos alternativos, ocupação, ações, layout, invariantes, enquadramentos, diferenças do acervo, referências disponíveis. Registrar defaults delegados. Gerar imagem individual 16:9 em plano médio-aberto à altura dos olhos, sem pessoas, robôs, silhuetas, balões ou UI narrativa. Anexar referências visuais reais ao gerador; se indisponíveis, entregar briefing ou obter autorização explícita para proposta apenas descritiva, sem alegar fidelidade. Comparar com acervo e obter aceite visual explícito.

## Padrão permanente de câmera e direção visual

- Referência canônica: 16:9, plano médio-aberto à altura dos olhos, horizonte nivelado, perspectiva natural (evitar lente ultra-angular, visão aérea, isometria e deformação de bordas). Aproximar a câmera da zona principal de atuação; mostrar zonas secundárias parcialmente, quando necessário. Manter escala humana plausível, circulação, profundidade e espaço para personagens sentados/em pé e para balões independentes. Não pedir confirmação desses defaults a cada ambiente.
- A referência vazia é um set visual, não fundo fixo, mapa 3D ou camada do player. Na geração de cenas completas, anexar a referência aprovada e os personagens reais; variar câmera, ângulo, zoom, pose e expressão conforme narrativa. Médio-aberto como base, plano médio para diálogo, close para emoção, plano geral ou corpo inteiro quando ação exigir. Preservar arquitetura, posição relativa dos objetos, materiais, iluminação, proporções e continuidade espacial; não simplesmente recortar a referência.
- Revisar se o enquadramento permite inserir elenco em escala plausível sem refazer a sala. Se ângulos alternativos não estiverem bem documentados, criar vista auxiliar do mesmo ambiente com ID/revisão associado, mediante necessidade; não inventar geometria como se fosse comprovada. Comparar cenas consecutivas e rejeitar deriva de espaço ou personagens. O player não altera a câmera; as novas imagens são geradas na autoria.

## Entrega

Após aceite, entregar WebP estático opaco, ID independente do domínio, revisão inteira positiva, dimensões, SHA-256, referências e hashes realmente usados, descrição espacial, usos, restrições e evidência de aprovação. Usar assets/environments/<id>-r<revision>.webp e inventário separado. Transportar via ZIP/Codex ou upload autorizado. Preservar versões anteriores. Novo ID para local fisicamente diferente; nova revisão para evolução do mesmo local.

Journey Author seleciona editorialmente ambiente principal por capítulo (ID/revisão); reutilizar entre jornadas. Scene Studio gera cenas completas com elenco, câmera e atuação variados, mantendo geometria e iluminação. Mudar ambiente apenas por deslocamento narrativo explícito. Não alterar JSON 1.0, runtime ou assets legados. Ambientes vazios são referências de geração, não camadas do palco.
