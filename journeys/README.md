# Jornadas publicadas

Adicione nesta pasta um arquivo `.journey.json` validado pelo compilador do Living Studio. Cada cenário precisa de um ID único, em minúsculas, composto de letras ASCII, dígitos e separadores `-` ou `_`. Use o mesmo ID ao revisar uma jornada para conservar sua URL. Mova o pacote e suas dependências para fora desta pasta para retirar a jornada do catálogo no próximo deploy. Os cinco exemplos anteriores foram preservados em `archive/journey-regression/` exclusivamente para regressão; o catálogo ativo contém apenas Reserva de salas.

Nas jornadas simuladas, use chaves `INI-001` para iniciativas, `SOL-001` para soluções, `EPI-001` para épicos, `HIS-001` para histórias e `DEF-001` para defeitos. Documentos usam chaves como `DOC-01`. Repita a chave nas referências entre eventos, nas falas e nos documentos da jornada.

Ao escrever uma fala que aciona uma animação na cena, dê foco a um único card ou documento. Mudanças consecutivas no mesmo card, como atribuir um responsável e mover o card, podem ficar na mesma fala. Use outra fala quando a cena precisar animar outro card ou documento.

O workflow compila os pacotes da pasta, cria os HTMLs e atualiza o seletor visual integrado ao cabeçalho de cada player quando uma alteração entra em `main`. A página inicial apresenta os processos com suas jornadas publicadas vinculadas, busca integrada e retomada opcional da última jornada disponível. Jornadas livres são acessíveis pela busca, pelo seletor do player e pelas URLs diretas; o build standalone sem processo lista suas jornadas. Não há redirecionamento automático. As URLs individuais continuam estáveis. Se houver um erro de compilação, o deploy é interrompido e a versão publicada fica disponível.

Para ativar o deploy, selecione **GitHub Actions** em **Settings → Pages** e confira a visibilidade do site. A visibilidade do site é independente da do repositório. Em **Settings → Secrets and variables → Actions → Variables**, configure `JOURNEY_PAGES_ENABLED` como `true` após confirmar o público autorizado. Execute **Catálogo de jornadas** em **Actions** sobre a branch `main` para a primeira publicação. O endereço aparece no deploy.

## Versão do contrato

A publicação seleciona o compilador pela combinação exata de `format`, `scenario.schemaVersion` e `scenario.contractVersion`. Os pacotes `soft-glass.journey/1`, schema 1, contrato `1.0`, usam o compilador e o player do commit que publicou as duas primeiras jornadas. Os HTMLs incorporam esse player. Um pacote sem versão reconhecida interrompe o build antes do deploy.

Para lançar um contrato incompatível, publique a implementação correspondente em um commit estável e cadastre a nova combinação em `engine/compiler.py`. Preserve as entradas antigas e mantenha no workflow as dependências necessárias a cada compilador. Para compilar localmente, use um checkout Git com os commits cadastrados disponíveis.

O contrato [1.1](../contracts/JIRA_DELEGATION.md) acrescenta ações delegadas no
Jira simulado e a opção de balões sem âncora. O catálogo do site compila essa
versão. O importador legado usa o contrato 1.0.


O contrato [1.2](../contracts/NARRATOR.md) admite beats `kind: narration` sem `speaker` e mantém diálogo como padrão. Use o compilador ativo do repositório; não migre jornadas antigas apenas pela existência da nova versão. Voz audível permanece futura.

## Vínculos entre cenas e processos

Um pacote pode declarar vínculos no arquivo adjacente `<nome>.process-links.json` ou em `journey.process-links.json` dentro da pasta de uma jornada. O arquivo fixa `processId` e `processVersion`. Cada entrada em `scenes` aponta para um `beatId`, um `activityId` e uma lista `artifactIds` de artefatos do fluxo da atividade. A jornada mantém seu contrato original.

O build valida o arquivo e os beats mesmo ao gerar somente Jornadas. Quando inclui Processos, valida também o ID e a versão exatos, a âncora da atividade e os artefatos. Uma referência inválida interrompe o build integrado antes de publicar a pasta de saída. O player oferece **Processo nesta cena**, e a seção da atividade e as fichas oferecem links para voltar ao beat correspondente. Jornadas sem arquivo de vínculos preservam seus controles e rotas.

Na Antifraude arquivada (fixture de regressão), as cenas do PRD, do Design Doc e da homologação apontam respectivamente para ART-004, ART-016 e ART-047. A cena de acompanhamento do resultado (B-030) permanece sem vínculo porque o relato de outcome não identifica uma atividade ou artefato operacional específico nesta versão.

### Processo formal vinculado
As jornadas podem incluir um arquivo lateral de vínculos /2, conforme [contrato](../contracts/PROCESS_DRIVEN_JOURNEYS.md). Compile usando o processo de versão exata e publique o sidecar junto ao pacote. A barra formal é opt-in; o replay e o formato histórico não mudam.

Na apresentação /2, o destino Artefatos e a aba contextual exibem histórico por instância sincronizado com o commit do replay. Preserve os IDs e referências entre eventos; a visão não requer novo schema de replay.

No build com --registry, referências ausentes bloqueiam a publicação. Migração exige revisão das cenas e atualização explícita do sidecar. Consulte [histórico e publicação](../process-content/README.md).

## Retirada experimental (#218)

O catálogo publicado está intencionalmente vazio. A jornada Reserva de salas permanece recuperável no [commit anterior à retirada](https://github.com/stancato-cpqd/Living-Studio/tree/220fff7530dcf0e4a42cb3b2ec21274b485a7b64/journeys), com seu vínculo original. Não republicar sem validar contra uma revisão disponível.
