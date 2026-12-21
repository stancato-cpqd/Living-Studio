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
- Receber handoff validado da Journey Author ou Story Director, com papel, cenas, identidade, intenções, enquadramentos e lacunas; confrontar com a referência canônica. Ao devolver ficha ou pacote candidato, escrever handoff conforme schema e validar com `python scripts/validate_shared.py --handoff <arquivo.json>`. Manter o handoff fora do ZIP de imagens e do Journey Package.

## Fluxo ativo — identidade canônica
1. Ler references/PRERENDERED_SCENES.md e references/VISUAL_IDENTITY.md. Executar python scripts/check_composition.py --references exclusivamente para verificar hashes da biblioteca publicada (não usar manifesto de sprites). Visualizar cena relevante, avatar e corpo em assets/published/. Priorizar a imagem de palco.
2. Reutilizar ID existente quando adequado. Definir ficha curta de rosto, silhueta, cabelo, pele, roupa, acessórios, anatomia e proporções. Para personagem novo, produzir referências de rosto/corpo com ferramenta de imagem quando disponível e obter aceite antes de usar em cenas. Não produzir poses antecipadamente.
3. Entregar identity.md, referências reais e handoff 0.2 com procedência e lacunas. Para personagens existentes, reutilizar arquivos canônicos. Na autoria no repositório, resolver avatar e corpo inteiro em `assets/v2/asset-manifest.json`. Em instalações separadas, usar a biblioteca selecionada para o destino. Se não houver imagens, entregar somente proposta editorial. Não declarar cadastro nem aprovação sem evidência.
4. Revisar cenas completas produzidas pela Scene Studio lado a lado com as referências e entre si. Corrigir deriva de identidade na cena problemática. Não colar sprites ou trocar rostos no player. Preservar v1 e Experience Lock.

## Narração externa à cena (1.2)
- Não criar identidade, avatar, pose, expressão ou voz para o narrador. Ele não pertence ao elenco; preserve as fichas dos participantes reais e suas ações.

## Identidades compartilhadas com Process Studio
- No repositório, consulte primeiro `assets/v2/asset-manifest.json` e `process-content/<versão>/role-map.json` (raiz do projeto). São a fonte ativa de IDs e associações exatas por processo/versão; os 28 assets históricos continuam intactos para verificação. Segurança (`security-specialist`) e SRE (`sre`) são identidades já aprovadas nessa biblioteca.
- Ao reutilizar retratos de papéis, conferir a referência original e escolher um único sujeito por personagem. Produzir exclusivamente avatar e corpo inteiro com transparência, preservar identidade e revisar em fundos claros/escuros. A associação é visual, não modifica a responsabilidade formal. Registrar somente após aceite e evidência no catálogo de destino.

## Jornadas orientadas pelo processo
Reutilize o mapa de papéis da versão formal ao resolver identidades. O elenco não define as responsabilidades; preserve o papel formal e a identidade visual separadamente. Não promova a IA a papel formal.

## Visualização contextual do processo na jornada
No painel Papéis, reutilize retratos da biblioteca oficial vinculados à versão. O papel associado ao beat é destaque contextual, não comprovação de execução nem aprovação. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Rastreabilidade de artefatos na jornada
Mantenha ator humano, papel formal e agente de IA distintos para autoria rastreável. O personagem/locutor visível não comprova execução, revisão ou autoridade; use o ator declarado no evento e a solicitação humana correspondente. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Versão formal do processo

Consulte process-content/releases.json. Preserve processId e processVersion no handoff formal e no vínculo da jornada. Resolva fontes na pasta da versão. Registre lacunas sem usar a vigente como substituta de um vínculo existente. Confira os personagens no role-map.json da versão e no manifesto da biblioteca declarada. Informe lacunas sem inventar equivalências.

Na revisão 26.12.13 de Desenvolver Software, REL foi retirado do catálogo e as responsabilidades de coordenação/autorização de release pertencem ao Gestor de Fluxo (GF), com execução por PL ou profissional autorizado. Use a associação de personagem da revisão exata; preserve REL e respectivos personagens para jornadas 0.12.

## Guias e técnicas do processo
Preserve a versão formal exata. Consulte o catálogo `guides.json` quando existente; a aplicabilidade vem dos IDs `guias` nas atividades. Guias são material didático opcional, não novos passos, responsabilidades, eventos ou provas de execução. Encaminhe autoria/revisão à skill Guide Author. Em sidecars de jornada /2, `guideIds` opcionais só podem referenciar guias da atividade e versão selecionadas; não os adicione às jornadas históricas automaticamente. Verifique navegação, links, temas e mobile em mudanças que afetem apresentação.
