---
name: soft-glass-character-studio
description: Criar, revisar e manter identidades visuais canônicas dos personagens do Living Studio. Usar para novo personagem, ficha visual, avatar, referência de rosto/corpo, figurino e verificação de consistência entre cenas completas geradas por IA. Não criar biblioteca de sprites ou poses para motor de composição, nem registrar assets automaticamente.
---
# Soft Glass Character Studio

Revisão 1.3 — fluxo ativo de cenas completas, protocolo compartilhado 0.2. A biblioteca publicada é canônica. O candidato em camadas 0.1 foi superado; seus scripts e manifestos são históricos.

## Uso da identidade visual

Reutilize a identidade visual do catálogo em jornadas e em outros contextos da plataforma. Registre o papel e o vínculo com o personagem no contexto que o define. Preserve o ID do personagem e a versão da referência no handoff.

## Contrato compartilhado e handoff
- Ler `references/shared/SKILLS_CONTRACT.md`, `references/shared/CONTRACTS_MANIFEST.json` e `references/shared/HANDOFF_SCHEMA.json`; executar `python scripts/validate_shared.py --check` antes de usar as referências. Conferir o registro real da instalação de destino separadamente; snapshot do kit não comprova cadastro.
- No modo de jornada, receber handoff validado da Journey Author ou Story Director, com papel, cenas, identidade, intenções, enquadramentos e lacunas; confrontar com a referência canônica. Ao devolver ficha ou pacote candidato, escrever handoff conforme schema e validar com `python scripts/validate_shared.py --handoff <arquivo.json>`. Manter o handoff fora do ZIP de imagens e do Journey Package.

## Fluxo ativo — identidade canônica
1. Ler references/PRERENDERED_SCENES.md e references/VISUAL_IDENTITY.md. Executar python scripts/check_composition.py --references exclusivamente para verificar hashes da biblioteca publicada (não usar manifesto de sprites). Visualizar cena relevante, avatar e corpo em assets/published/. Priorizar a imagem de palco.
2. Reutilizar ID existente quando adequado. Definir ficha curta de rosto, silhueta, cabelo, pele, roupa, acessórios, anatomia e proporções. Para personagem novo, produzir referências de rosto/corpo com ferramenta de imagem quando disponível e obter aceite antes de usar em cenas. Não produzir poses antecipadamente.
3. Entregar identity.md, referências reais e handoff de jornada 0.2 ou handoff formal (conforme o modo), com procedência e lacunas. Para personagens existentes, reutilizar arquivos canônicos. Na autoria no repositório, resolver avatar e corpo inteiro em `assets/v2/asset-manifest.json`. Em instalações separadas, usar a biblioteca selecionada para o destino. Se não houver imagens, entregar somente proposta editorial. Não declarar cadastro nem aprovação sem evidência.
4. Revisar cenas completas produzidas pela Scene Studio lado a lado com as referências e entre si. Corrigir deriva de identidade na cena problemática. Não colar sprites ou trocar rostos no player. Preservar v1 e Experience Lock.

## Narração externa à cena (1.2)
- Não criar identidade, avatar, pose, expressão ou voz para o narrador. Ele não pertence ao elenco; preserve as fichas dos participantes reais e suas ações.

## Identidades compartilhadas com Process Studio

Sob Process Author, receber proposta de papel e necessidade visual vinculada ao ID/revisão formal. Se houver associação visual, consultar `role-map.json` da revisão exata e o manifesto ativo; se não houver, a ficha de papel permanece legível sem personagem. Reutilizar identidades quando adequado, sem exigir avatares, mascotes ou IA. Papel é responsabilidade formal; personagem é representação visual independente; ator/participante é instância narrativa. Não converter personagem em papel ou atribuir responsabilidade pela imagem. Para novo recurso, entregar candidato e evidência visual; não cadastrar automaticamente.

Em jornadas orientadas pelo processo, preservar vínculo, atores, imagens canônicas e contexto; destaque visual de papel não comprova execução. Use o contrato /2 e o handoff de jornada somente para jornadas; para processo formal registre referência/decisões no `authoring.json`.

Na autoria dentro do repositório, consulte primeiro o catálogo ativo (`tools.process_studio.catalog.ProcessCatalog`), a revisão exata e os contratos em `contracts/`, a biblioteca `assets/v2/` e o design system ativo. As referências embarcadas do kit v2.5.5 e os comandos de pacote autônomo preservam o fluxo de jornada legado; não os use como fonte normativa de processo. Não copiar regras, IDs ou associações de outra família. Para detalhes de implementação/QA consulte `tools/process_studio/README.md`, `design-system/` e `docs/CI.md`; para regras contextuais de Desenvolver Software, consulte exclusivamente `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md` e a fonte versionada.
