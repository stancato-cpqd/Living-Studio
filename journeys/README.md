# Jornadas publicadas

Adicione nesta pasta um arquivo `.journey.json` validado pelo compilador do Living Studio. Cada cenário precisa de um ID único, em minúsculas, composto de letras ASCII, dígitos e separadores `-` ou `_`. Use o mesmo ID ao revisar uma jornada para conservar sua URL. Remova o pacote para retirar a jornada do catálogo no próximo deploy.

O workflow compila os pacotes da pasta, cria os HTMLs e atualiza a página inicial quando uma alteração entra em `main`. Se houver um erro de compilação, o deploy é interrompido e a versão publicada fica disponível.

Para ativar o deploy, selecione **GitHub Actions** em **Settings → Pages** e confira a visibilidade do site. A visibilidade do site é independente da do repositório. Em **Settings → Secrets and variables → Actions → Variables**, configure `JOURNEY_PAGES_ENABLED` como `true` após confirmar o público autorizado. Execute **Catálogo de jornadas** em **Actions** sobre a branch `main` para a primeira publicação. O endereço aparece no deploy.
