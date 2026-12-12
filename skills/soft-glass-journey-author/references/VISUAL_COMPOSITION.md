# Integração visual candidata 0.1

Coordenar Character Studio 1.2 e Scene Studio 1.1. Preservar protocolo editorial 0.2 e Journey Package 1.0. Referência obrigatória: cenas publicadas (auditoria #48, run 49007497069), incorporadas às duas skills. Não usar imagens alternativas como referência principal.

1. Ler jornada/outline real. Selecionar beats e intenção visual, sem mudar falas, eventos, capítulo ou processo. Planejar ambiente, elenco, posição, postura, pose, expressão, orientação e plano. Solicitar apenas variantes necessárias.
2. Receber character-composition.json e scene-composition.json, imagens e QA. Executar os validadores dos produtores e validar handoffs. Preservar arquivos e hashes; se imagens não existirem, documentar lacunas sem fabricar catálogo. Revisar fidelidade visual.
3. Reunir assets, characters e scenes em catálogo candidato de versão explícita; IDs de asset únicos entre pacotes, sem paths/URLs no sidecar. Devolver colisões ao produtor, não renomear silenciosamente. Por beat selecionar beatId, sceneId, framing, cast (characterId, slotId, variantId). Speaker deve estar no elenco; actorAvatars traduz aliases. Beats não selecionados ficam fora do piloto; não presumir fallback executável.
4. Salvar sidecar conforme schema local; executar scripts/validate_composition.py com a jornada real. O teste verifica IDs, referências, slots, limites, compatibilidade; não prova bytes de imagens, identidade, QA visual ou registro. Narrador fora do palco não é suportado neste piloto; registrar lacuna.
5. Apresentar antes/depois com cena publicada e prévia composta usando imagens reais, desktop/mobile, reações e balões. Separar aceite humano e registro. Não alterar jornadas existentes nem publicar antes de suporte versionado e testes.

Piloto proposto: architecture, Arquiteto e IA. B-008, B-009 e B-010 de antifraude-ownership-demo são beats reais com falas desses personagens. Experimentar sentado/em pé e planos médio aberto/corpo inteiro, IA flutuante. Calibrar geometria antes de atribuir variantes; proposta não é imagem aprovada.

## Simplificação aprovada (12/12/2026)
Mobiliário e objetos são parte do cenário, não entidades configuráveis. Cada enquadramento tem fundo fixo com mobiliário e, somente se necessário, uma camada transparente fixa de oclusão (maxItems: 1). A Scene Studio entrega essa camada já calibrada; a Character Studio não inclui objetos de cenário no raster do personagem. A Journey Author não seleciona, move ou anima objetos; seleciona apenas sceneId, framing, cast, slotId e variantId. Não multiplicar assets por objeto. Para piloto sentado, usar mesa fixa e posição calibrada; para em pé, usar posição desobstruída. Não alterar v1.
