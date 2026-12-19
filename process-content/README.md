# Fonte de processo do Living Studio

O JSON formal de Desenvolver Software v0.12 está em [0.12/process.json](0.12/process.json). A mesma pasta contém o [perfil do mapa](0.12/map.json) e suas artes. O GitHub Actions lê esses arquivos no checkout para gerar o site, o Markdown e o BPMN.

`release.json` registra a versão vigente para publicação. O build confere o ID e a versão do JSON e aplica o estado oficial em memória.

Para atualizar o conteúdo, edite `process.json`, valide o JSON, gere uma prévia e abra um PR com a alteração. Preserve os IDs para manter links e progresso. Para publicar outra versão, registre a fonte, o perfil do mapa e as artes em sua pasta de versão e atualize `release.json` na mesma revisão. O GitHub Actions seleciona a pasta pela versão registrada e o [endereço fixo de Desenvolver Software](https://stancato-cpqd.github.io/Living-Studio/processes/cpqd-desenvolver-software/) abre a versão vigente a cada publicação.

```sh
python -m tools.process_studio.adapter process-content/0.12/process.json
python tools/build_journey_site.py --process-source process-content/0.12/process.json --map-profile process-content/0.12/map.json --process-release process-content/release.json --output /tmp/living-studio
```

A compilação de referência ocorre em Linux por causa do compilador histórico de jornadas.

O mapa usa as faixas declaradas no JSON. As setas inferidas representam a sequência de leitura.

A extensão visual `artifact-types.json` ao lado da fonte formal classifica cada ID do catálogo pela natureza predominante. É versionada com o processo; ao incluir ou remover um artefato, atualize o mapa na mesma revisão. O adaptador confere processo, versão, cobertura e enumeração, e inclui o hash da extensão no relatório. A fonte JSON formal e suas operações permanecem inalteradas. Fontes legadas sem extensão mantêm um ícone neutro.

## Habilitadores estratégicos

A extensão versionada `enablers.json` é parte da fonte de leitura da versão e contém o catálogo, orientações de macroatividades e orientações complementares de atividades por ID. As orientações existentes IA-assisted por atividade são extraídas diretamente dos blocos ativos de `process.json`, preservando as âncoras. O adaptador verifica ID/versão, fichas, referências e orientações, gera os vínculos inversos em memória e registra o hash da extensão. Não mantenha listas de ocorrências duplicadas. Em 0.12, o escopo é IA-assisted e Jataí; não incluir ferramentas operacionais. Benefícios são qualitativos e indicadores são candidatos, não resultados medidos. A extensão não modifica o estado normativo nem exige adoção indiscriminada.
