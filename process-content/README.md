# Fonte de processo do Living Studio

O pacote versionado deste diretório contém o JSON de Desenvolver Software v0.12, o perfil e as artes. O pacote usa AES-256-GCM. O GitHub Actions usa `PROCESS_PACKAGE_KEY` para abrir o pacote em um diretório temporário e publica somente a saída do gerador. O JSON-fonte e a chave ficam fora da árvore publicada.

`release.json` registra a versão vigente para publicação. O workflow aplica esse estado apenas à cópia temporária do JSON antes da validação e do build. O pacote cifrado permanece intacto; a versão e o estado oficiais publicados são identificados pelo registro de release versionado aqui.

Para atualizar o conteúdo, abra o pacote em ambiente autorizado, altere `process.json`, valide o JSON, gere uma prévia e crie um novo pacote. Preserve IDs para manter links e progresso. Para mudar a versão ou o estado vigente, atualize `release.json` com a mesma revisão. Use a mesma chave em armazenamento de credenciais privado e no segredo do Actions.

```sh
node tools/process_studio/package.mjs unpack process-content/desenvolver-software.bundle /tmp/entrada-processo
python -m tools.process_studio.apply_release /tmp/entrada-processo/process.json process-content/release.json
python -m tools.process_studio.adapter /tmp/entrada-processo/process.json
python tools/build_journey_site.py --process-source /tmp/entrada-processo/process.json --map-profile /tmp/entrada-processo/map.json --output /tmp/living-studio
```

O comando `pack` recebe o diretório contendo `process.json`, `map.json`, `ilustracoes/` e `retratos/`, seguido de um novo arquivo de saída. A chave entra pela variável de ambiente `PROCESS_PACKAGE_KEY`, com 32 bytes em hexadecimal. A compilação de referência ocorre em Linux por causa do compilador histórico de jornadas.

O mapa usa as faixas declaradas no JSON. As setas inferidas representam a sequência de leitura. O checklist é uma simulação persistida no navegador por URL de processo e versão.
