# Dados de consumo em runtime — etapa 1 (#181)

O build com `--registry` continua entregando todas as páginas existentes, sem
alteração de navegação ou layout, e acrescenta `process-data/` e
`runtime-process.mjs`. O catálogo e os pacotes são derivados dos leitores
validados de ProcessCatalog/Registry **antes** da renderização HTML. O catálogo
formal, os JSONs oficiais, as extensões e a vigência continuam sendo a fonte
autorizada. Rascunhos e revisões em review não entram nos dados de consumo.

- `process-data/catalog.json`: contrato v1, famílias, nome, vigente, versões
  publicadas, URL relativa do pacote, hash SHA-256, tamanho em bytes.
- `process-data/packages/<processId>/<version>/<sha256>.json`: modelo normalizado
  v1, fonte SHA-256, estrutura, catálogo semântico, RACI, guias, habilitadores
  (ganhos e orientações separados), FLSA e perfis de apresentação. As
  sobreposições editoriais de artefatos/FLSA ficam distintas do catálogo.
- `process-data/assets/<sha256>.<ext>`: binários deduplicados, referenciados pelo
  mapa de caminhos relativos à raiz da revisão em `resources.assets`. Imagens
  e retratos apontam para esse mapa; imagens dos guias são relativas ao guia.
  Markdown está no registro do guia. Não carregar binários Base64.
- `runtime-process.mjs`: **loadCatalog()** revalida o catálogo via HTTP;
  **loadRevision(catalog, processId, version?)** usa a vigente quando a versão
  é omitida, rejeita caminhos/identidades incompatíveis e valida bytes e
  SHA-256 antes de retornar dados. Usa Web Crypto (HTTPS ou localhost).
  O pacote é endereçado pelo hash, podendo ser servido com cache imutável.
  O catálogo deve ser revalidado (não usar cache imutável). Não há regras
  normativas duplicadas em JS; a validação semântica é do Python.

Schemas: [catálogo](../contracts/process-runtime-catalog.schema.json) e
[pacote](../contracts/process-runtime-package.schema.json). Os campos internos
da fonte normalizada conservam a semântica do adaptador; os schemas definem
o envelope de consumo. Não há promessa de renderização independente nesta
etapa. Projeções menores por ficha/mapa e vínculos de navegação/Experience
serão tratados conforme os consumidores das etapas posteriores.

## Gerar e publicar apenas dados

```sh
python -m tools.process_studio.runtime_data \
  --registry process-content/releases.json --output /tmp/dados-candidatos
```

O comando não compila frontend, jornadas nem HTML; cria um novo
`process-data/` completo em destino sem essa pasta, falhando sem substituir
uma publicação existente. Para uma publicação aprovada, distribuir primeiro
os assets e pacotes imutáveis, depois substituir atomicamente o catálogo
(ou usar um deploy atômico dos arquivos). Reter os hashes anteriores até
expirar o cache/leituras em andamento. Preservar versões e links do site.
Rollback: restaurar o catálogo anterior e os respectivos pacotes. Em Pages,
esta fase continua coexistindo com o deploy completo. A migração das rotas
históricas e a capacidade de navegação sem HTML específico são etapas 2–3.

## Homologação

`tools/process_studio/runtime-preview.html` é uma página técnica independente
do site oficial. Copiar para a raiz de uma homologação privada que contém o
build, como `runtime-preview.html`. Permite selecionar família/revisão e
carregar os dados ao vivo, sem regenerar HTML de processo. No ambiente de
teste, pode-se acrescentar uma família fictícia de autoria já existente no
repo ao catálogo privado, com seus pacotes/recursos, sem publicar oficialmente
a fixture. Nenhuma promoção de versão é feita por esse procedimento.

## Limitações desta entrega

O frontend atual ainda usa a renderização antiga. Não elimina HTML antigo,
não modifica mapas, Clássico, Experience ou Create, não instala React ou
backend. O custo adicional da publicação é temporário; o navegador atual
não faz download dos pacotes até que um consumidor os solicite.

## Etapa 2 — piloto de atividades e fichas sob demanda

```sh
python tools/build_journey_site.py --registry process-content/releases.json \
  --output /tmp/living-runtime-pilot --runtime-details
```

O modo é **opt-in**: sem a flag o caminho legado permanece ativo e o site
oficial não é promovido. O motor gera as mesmas projeções HTML usadas atualmente
em envelopes JSON v1, endereçados por SHA-256, na pasta `fragments/` da revisão.
A estação carrega seu painel de macroatividade (incluindo as atividades) ao
selecioná-la. Papéis, artefatos, habilitadores e entidades FLSA carregam a ficha
ao abri-la. Guias e documentos já possuem rotas próprias, que permanecem
acessíveis sem duplicação. Cacheia o fragmento inserido durante a navegação da
página, valida identidade/revisão/tipo e hash antes de inserir, e mantém link
para a documentação clássica em caso de falha. Não reimplementa regras do
processo ou renderizadores JS. Busca e links contextuais aguardam a carga
antes de localizar o conteúdo.

O piloto é uma ponte: gera o HTML de leitura junto com os pacotes da etapa 1,
mas não recria o DOM inteiro na carga inicial. Não é a etapa 3 (interface
genérica sem HTML por revisão); o build oficial continua gerando as rotas
existentes. Para rollback basta omitir `--runtime-details`. Validar em
homologação desktop/mobile, acesso por fragmentos, busca, abertura/retorno de
fichas, falha/retry, temas e versões sem promover a vigência.

## Etapa 3 — primeiro incremento: mapa de relacionamentos genérico

O piloto `--runtime-details` com mapa 3D gera uma única página
`explore-3d.html`, independente de processo e revisão. O mapa legado mantém
suas URLs e o mesmo motor de Canvas e interações. Um link discreto na
página 3D legada permite experimentar a nova rota; nela, o seletor de família
e revisão deriva do catálogo a cada abertura, com suporte a links diretos
`?process=<id>&version=<versão>` (omitir versão seleciona a vigente).

A projeção estruturada de nós, relações e seus campos/proveniências é
produzida pelo mesmo `relationship_projection.project` usado no mapa 3D
legado. Um campo opcional `relationshipMap` no manifesto referencia um JSON
imutável por identidade/revisão/hash; o carregador valida bytes, hash,
identidade e estrutura mínima antes de iniciar o mesmo módulo visual, sem
HTML de conteúdo embutido. Retratos e mascotes vêm dos assets endereçados por
hash. A seleção de camadas segue os dados reais. O grafo fica separado do
pacote semântico para não aumentar o tráfego dos demais consumidores.

Para disponibilizar dados sem compilar o frontend:

```sh
python -m tools.process_studio.runtime_data \
  --registry process-content/releases.json --output /tmp/dados-explore \
  --relationship-maps
```

Publicar os novos arquivos imutáveis e depois substituir o catálogo, como na
etapa 1. Se a documentação antiga da revisão já existe, os links retornam à
revisão exata; em uma família disponibilizada apenas via dados, o mapa
funciona, mas a documentação legada não é oferecida. A página genérica
informa falha de carga e permite tentativas novamente. Não publicamos
rascunhos: usar catálogo validado ou simulação de prévia isolada.

Este é **um primeiro incremento da etapa 3**, não sua conclusão: mapas
ilustrados 2D e Clássico ainda têm rotas/esqueletos específicos e serão
migrados separadamente. Sem alterar conteúdo, vigência, player ou exportações.
O site oficial sem a flag continua no modo anterior; o campo de grafo é
opcional e o leitor aceita os manifestos da etapa 1. A homologação de
novo processo pelo Create é a etapa 4, não substituída por este piloto.

## Etapa 3B — mapa ilustrado 2D genérico

Com `--runtime-details`, `explore-2d.html?process=<id>&version=<versão>`
abre o mapa ilustrado usando um único shell para todas as famílias e revisões.
O seletor é derivado do catálogo; a revisão vigente é o padrão. O campo
opcional `illustratedMap` referencia uma projeção JSON endereçada por hash,
com os fragmentos de apresentação do renderizador Python existente, índice
de busca separado e aliases de assets imutáveis. Os painéis e fichas
continuam sendo carregados sob demanda, com identidade e hash verificados.
Os mesmos controladores e estilos do mapa legado são reutilizados; não
introduzimos um segundo renderizador nem uma dependência de React nesta etapa.

Para publicar uma família validada sem recompilar o frontend:

```sh
python -m tools.process_studio.runtime_data \
  --registry process-content/releases.json --output /tmp/dados-explore \
  --relationship-maps --illustrated-maps
```

Publicar os recursos imutáveis antes de atualizar o catálogo. Nenhum HTML
por processo é necessário para abrir seu mapa 2D. A projeção de apresentação
é derivada dos JSONs oficiais, não uma segunda fonte de verdade. Renderizar
diretamente as estruturas semânticas em componentes é uma evolução
independente, não uma condição para esta fase do piloto.

As rotas legadas permanecem no build oficial. A documentação clássica e
os downloads de uma família nova que só disponibilize dados não são
gerados nesta etapa (3C); a publicação pelo Create permanece na etapa 4.
Sem a flag, o fluxo de publicação oficial não muda.

## Etapa 3C — documentação Clássica genérica

O piloto opt-in também oferece `explore-classic.html?process=<id>&version=<versão>&page=<rota>`.
Sem versão, abre a vigente; sem rota, abre o índice documental. A projeção
`classic` no catálogo referencia um índice imutável por revisão, com uma
entrada JSON individual por documento (carregada somente quando aberta),
busca, snapshots de histórico e aliases de assets/downloads. A mesma
renderização Python e os mesmos controladores do Clássico são utilizados.
O histórico é uma visão da família publicada uma vez na revisão vigente;
seus links e comparações preservam a identidade de cada revisão.

```sh
python -m tools.process_studio.runtime_data \
  --registry process-content/releases.json --output /tmp/dados-explore \
  --relationship-maps --illustrated-maps --classic-pages
```

Publicar os recursos imutáveis primeiro e depois o catálogo. O shell,
estilos e controladores não precisam ser recompilados para novas famílias.
Os links entre mapas e documentos, busca, fichas, RACI, gestão de fluxo,
guias, histórico e exportações usam projeções derivadas da mesma fonte.
O ZIP de Markdown da projeção usa timestamps fixos para manter a identidade
por conteúdo. O build legado segue disponível e as URLs antigas permanecem
válidas; a implantação em hospedagem estática pode usar redirecionamentos
para as rotas genéricas sem gerar documentos específicos para novas famílias.

A projeção contém fragmentos de apresentação (não uma segunda fonte de
verdade nem uma reimplementação de regras no navegador). O modo sem flag
permanece inalterado. A integração do Create à publicação validada é a
etapa 4; não promove conteúdo oficial nem substitui os gates existentes.

## Etapa 4 — Create → Explore dinâmico (homologação privada)

O editor continua independente (#204); o contrato de integração é o ZIP
candidato `living-studio.authoring-model/1` produzido por **Gerar JSONs**.
A integração recebe somente processos novos. A validação de integridade
do manifesto e identidade é repetida, e o motor Python canônico lê os
JSONs e todas as extensões antes de gerar as três projeções de consumo.
Não reutiliza o HTML, JS ou relatório de validação do ZIP. Um registro
transitório, exclusivamente de homologação, simula a publicação; não
modifica os registros oficiais ou promove a minuta.

Em uma cópia isolada e privada do site já compilado com `--runtime-details`:

```sh
python -m tools.process_studio.runtime_create candidato.zip \
  --private-homologation /tmp/living-runtime-pilot
```

O comando adiciona os recursos imutáveis e substitui o catálogo por último;
rejeita colisões de identidade e hashes. Não altera nenhum HTML, JS ou CSS;
o processo aparece no seletor de 2D, 3D e Clássico. Não executar sobre o
destino de deploy oficial. O operador deve serializar publicações e
manter a homologação privada; não há serviço de autorização nesta etapa.
Para reverter, restaurar o catálogo anterior. O teste usa uma exportação
real da fixture de manutenção predial do editor (PR #204, commit 5bd7f82),
compara hashes dos arquivos frontend antes/depois e percorre as três
visualizações. Edição de revisão existente segue fora deste incremento;
não substituir a família vigente. O modo dinâmico segue opt-in até aceite.

## Etapa 5 — prévia dinâmica no editor e build isolado

O botão **Abrir no Explore dinâmico** do Create valida o ZIP candidato no
mesmo motor Python e abre os shells genéricos, usados também na homologação.
A prévia aceita processo novo e revisão de uma fonte oficial: cada minuta
tem um namespace próprio no Cache Storage, com catálogo e recursos por
hash. Dados ausentes não são buscados na rede. A interface indica que a
minuta não foi publicada e permite retornar ao editor. O ZIP continua
disponível como alternativa estática. Não há envio para servidor, promoção
de versão, controle de acesso multiusuário ou publicação automática.
O comando de anexar candidatos a uma homologação continua restrito a
novas famílias, sem substituir revisões vigentes.

Para medir o Explore sem HTML por revisão (sem jornadas nem garantia de
URLs antigas, exclusivamente para homologação):

```sh
python -m tools.process_studio.runtime_data --registry process-content/releases.json \
  --output /tmp/living-explore-only --explore-only
```

O resultado contém somente quatro HTMLs genéricos (entrada, 2D, 3D e
Clássico), controladores, assets e projeções. É possível adicionar uma
família nova com o comando privado da etapa 4 sem regenerar os shells.
O modo oficial permanece inalterado; a mudança de padrão e o plano de
redirecionamento das URLs antigas dependem do aceite de homologação.

Para homologar também o editor na mesma entrada, sem alterar o site
público, compile `prototypes/create` com `npm ci && npm run build` e
acrescente `--create-dist prototypes/create/dist` ao comando acima.
O Create ficará em `/create/` na homologação; a prévia permanece
armazenada no navegador e retorna ao editor.
