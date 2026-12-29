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
