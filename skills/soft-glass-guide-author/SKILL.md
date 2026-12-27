---
name: soft-glass-guide-author
description: Criar ou revisar guias didáticos opcionais por processo e revisão do Living Studio, sob Process Author ou em trabalho pontual. Validar referências e fonte sem criar regra normativa, eventos ou publicação automática.
---

# Guide Author

1. Resolver família e revisão exata pelo catálogo ativo; ler `process.json`, `guides.json` se existir, changelog e fontes. Para nova revisão trabalhar na minuta; não editar snapshot publicado.
2. Classificar material em definição formal, orientação didática, referência externa ou exemplo de jornada. Encaminhar mudanças normativas à Process Author; não introduzir ferramenta, habilitador, status, decisão ou obrigação não confirmados.
3. Propor categoria, ID estável, título, resumo, fontes e palavras-chave. Escrever Markdown em `guides/<id>/index.md` começando por H2, imagens locais com alternativa textual, links HTTPS, sem HTML bruto. `showFlow` somente para grafo formal da revisão quando útil. Usar exemplos explícitos e não confundir ficção ou orientação com evidência.
4. Associar IDs a macroatividades/atividades pertinentes no JSON formal; catálogo mantém metadados e IDs complementares, vínculos inversos derivados. Não copiar texto normativo ou inflar listas de guias.
5. Validar `contracts/process-guides.schema.json`, adaptador e build, navegação/busca, Markdown/ZIP, temas e mobile. Se não houver guia, registrar não aplicável sem catálogo vazio. Entregar referências, fonte, decisões e lacunas no handoff formal `authoring.json`; incluir guia no changelog e required quando obrigatório na revisão.
6. Em jornada, `guideIds` só quando aplicável/demonstrado conforme contrato /2; não inserir eventos para demonstrar uso. Não alterar o player, guia de outro processo ou histórico.

Na autoria dentro do repositório, consulte primeiro o catálogo ativo (`tools.process_studio.catalog.ProcessCatalog`), a revisão exata e os contratos em `contracts/`, a biblioteca `assets/v2/` e o design system ativo. As referências embarcadas do kit v2.5.5 e os comandos de pacote autônomo preservam o fluxo de jornada legado; não os use como fonte normativa de processo. Não copiar regras, IDs ou associações de outra família. Para detalhes de implementação/QA consulte `tools/process_studio/README.md`, `design-system/` e `docs/CI.md`; para regras contextuais de Desenvolver Software, consulte exclusivamente `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md` e a fonte versionada.
