# Process Studio

O módulo exibirá a definição formal de processos no mesmo site estático das jornadas. O namespace de saída previsto é `processes/`.

## Validar uma minuta local

O adaptador usa o formato de origem `schema_version: "1.0.0"` empregado na minuta v0.12. A versão do processo, o estado editorial e os IDs são preservados. O CLI recebe o caminho do JSON e escreve o resultado em stdout.

```sh
python -m tools.process_studio.adapter /caminho/para/processo.json
python -m tools.process_studio.adapter /caminho/para/processo.json --model
python -m unittest tools.process_studio.test_adapter
```

Por padrão, a saída é um relatório com a cobertura, os vínculos verificados e o SHA-256 da origem. `--model` emite o modelo de leitura local, com os blocos alcançáveis desde a abertura e as seções, incluindo as células das tabelas. O histórico é verificado na origem. Ele fica fora da projeção, junto com os apontadores para blocos substituídos. A projeção mantém os IDs de destino dos links internos e inclui imagens referenciadas por blocos ativos após conferir tamanho e hash.

O modelo inclui conteúdo da origem e deve receber o mesmo tratamento de acesso que a minuta. O adaptador roda sob demanda, separado do build do site. A validação confere estrutura e consistência das referências. A aprovação normativa e a fidelidade visual dependem das respectivas revisões.

## Prévia navegável local

Selecione na linha de comando os IDs de uma macroatividade e de uma subatividade. Para testar Descobrir Solução e D.1 com a minuta v0.12:

```sh
python -m tools.process_studio.preview /caminho/para/processo.json --output /caminho/para/previa --macro D --activity D.1
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/previa
```

Abra `http://127.0.0.1:8765/processes/cpqd-desenvolver-software/0.12/index.html`. O índice leva à macroatividade e à atividade selecionadas. Cada artefato vinculado tem uma página com URL própria e retorno à atividade. O visual usa os tokens e o seletor de tema compartilhados. O tema persiste no navegador entre páginas servidas pela mesma origem.

Use um diretório de saída novo fora da árvore versionada. A prévia contém HTML renderizado a partir da minuta e roda com o servidor restrito ao loopback. A geração da prévia é um comando separado do build de publicação.

```sh
python -m unittest tools.process_studio.test_adapter tools.process_studio.test_preview
```

## Leitor local da documentação

O leitor gera as seções ativas na ordem de navegação do JSON, com links por seção e por bloco. O catálogo, a galeria de papéis e o glossário têm endereços próprios. A busca usa um índice local gerado somente com conteúdo ativo. Uma consulta pode ser reaberta pela URL da busca, e cada resultado aponta para o trecho ou a ficha correspondente.

```sh
python -m tools.process_studio.reader /caminho/para/processo.json --output /caminho/para/leitor
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/leitor
python -m unittest tools.process_studio.test_reader
```

Abra `http://127.0.0.1:8765/processes/cpqd-desenvolver-software/0.12/index.html` para a minuta v0.12. O HTML e o índice de busca contêm material da minuta. Use um diretório novo fora do Git e mantenha o servidor no loopback. As páginas e os links funcionam com JavaScript desativado. O seletor de tema e a busca no índice local usam JavaScript.

## Mapa ilustrado local

Passe um perfil de apresentação ao leitor para habilitar a aba **Mapa**. O visualizador busca os nomes e os links diretamente na versão do processo carregada.

```sh
python -m tools.process_studio.reader /caminho/para/processo.json --map-profile /caminho/para/perfil.json --output /caminho/para/previa
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/previa
python -m unittest tools.process_studio.test_process_map
```

O perfil versão 1 identifica o processo e a versão, registra a procedência e contém a superfície (`world`), as estações (`stations`) e as conexões (`edges`). Uma estação referencia uma macroatividade por `macroatividade_id` e declara `x`, `y`, `width`, uma ilustração WebP relativa à pasta do perfil e seu SHA-256. Uma conexão referencia as estações por `from` e `to`, com caminho SVG em `path` e direção dupla opcional em `bidirectional`. Os recortes e efeitos opcionais usam os espaços `rig_artboard` e `effects_artboard`.

O mapa oferece zoom, enquadramento, foco nas estações e pausa de animações. A lista de macroatividades abre as mesmas seções pelo teclado ou com JavaScript desativado. As preferências de movimento reduzido do sistema também se aplicam ao mapa.

Mantenha o perfil, as artes do Playbook e a prévia fora do Git enquanto a distribuição estiver em revisão. As conexões recuperadas do Playbook v0.11 são uma referência visual durante a validação do processo v0.12. A geração ocorre somente no leitor local.

## Prévia integrada local

O comando de build do Living Studio aceita um JSON local de processo e, quando disponível, seu perfil de mapa:

```sh
python tools/build_journey_site.py --process-source /caminho/processo.json --map-profile /caminho/perfil.json --output /caminho/previa/living-studio
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/previa
```

Abra `http://127.0.0.1:8765/living-studio/`. A raiz mantém o redirecionamento existente, incluindo query e fragmento. O cabeçalho do player oferece **Processos**, e a navegação do leitor oferece **Jornadas**. O retorno usa a raiz do site, que abre a última jornada disponível. Os links entre módulos são relativos ao mesmo site e funcionam sob um prefixo de URL.

A opção `--process-source` habilita a integração. O build padrão do catálogo de jornadas continua disponível com apenas `--output`. A prévia integrada inclui conteúdo da minuta e deve ser gerada fora do Git e servida no loopback. O workflow de publicação existente usa o build padrão.

## Integração do conteúdo

1. Revisar o formato e o conteúdo antes de ativar o Process Studio na publicação. Tratar separadamente a identidade do processo, sua versão e a versão do formato. Manter a leitura dos formatos publicados.
2. Renderizar a hierarquia, os fluxos informacionais, os papéis, os artefatos, as entradas, as saídas, os indicadores, as políticas e o glossário com o [Design System e o tema](../../design-system/README.md). Os modos estruturados preservados pelo adaptador orientam a resolução das referências. A definição de transições e a apresentação do mapa exigem dados próprios.
3. Resolver personagens, cenários e demais referências visuais pelos manifestos da biblioteca compartilhada com versão explícita. Um papel pode referenciar vários personagens. Resolver a identidade visual fora do conteúdo formal mantém estáveis as responsabilidades do processo.
4. Resolver links para jornadas pelo ID do catálogo publicado. Prever vínculos opcionais a uma versão exata de processo e, quando aplicável, a IDs de atividades ou subprocessos. A relação poderá ser mantida como metadado de integração sem migrar o contrato de replay. Validar vínculos e versões sem depender deles para reproduzir uma jornada.
5. Quando houver conteúdo verificável, revisar a ativação da rota de Processos e a navegação para Jornadas e Configurações Gerais. Preservar o redirecionamento da raiz, URLs legadas e preferências armazenadas. Testar links em publicação com prefixo, referências ausentes, versões anteriores e navegação de ida e volta.

O mapa editorial da skill Process Designer continua ligado ao roteiro e ao handoff de autoria. Consulte o [ADR 003](../../docs/ADR-003-PLATAFORMA.md).
