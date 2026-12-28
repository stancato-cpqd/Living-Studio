# ADR 004 — Arquitetura híbrida orientada a modelos

- **Status:** proposta para revisão; não autoriza merge, publicação ou promoção de processo.
- **Issue:** [#181 — piloto de carregamento sob demanda no mapa 2D](https://github.com/stancato-cpqd/Living-Studio/issues/181)
- **Complementa:** [ADR 003 — Uma plataforma para processos e jornadas](ADR-003-PLATAFORMA.md)
- **Decisão registrada em:** 28/12/2026

## Contexto

O site atual publica páginas estáticas compiladas em Python. O Process Studio já
tem fontes formais versionadas, validação canônica, histórico por processo e
revisão, mapas 2D/3D, documentação clássica, exportações e busca. O mapa 2D
materializa conteúdo de atividades e fichas na página inicial; a issue #181
propõe medir esse custo e introduzir carregamento sob demanda em um recorte
controlado.

A direção aprovada na issue é evoluir para React + TypeScript sem reescrever a
plataforma de uma vez. O plano técnico versionado em
[`Plano_Tecnico_Living_Studio_ADR004.md`](Plano_Tecnico_Living_Studio_ADR004.md)
organiza o trabalho #181 em LS-00–LS-06. Esta proposta formaliza a direção; a
seleção final de versões e dependências e a ativação do piloto continuam gates
próprios.

## Decisão proposta

1. Manter Python como autoridade para validar fontes formais, normalizar o
   domínio, gerar projeções e compilar a publicação estática.
2. Adotar React + TypeScript para a evolução modular da interface, começando
   por componentes limitados do painel/fichas do mapa 2D. Selecionar bundler,
   versões e dependências no spike de toolchain do piloto; Vite é candidato.
3. Gerar contratos de leitura versionados a partir das fontes e perfis
   publicados. Os pacotes não são editados manualmente, não substituem a fonte
   normativa e não contêm regras de negócio duplicadas.
4. Fornecer primeiro os pacotes por arquivos JSON estáticos e interfaces de
   acesso independentes da origem. Um adaptador HTTP poderá ser avaliado depois,
   sem dependência de backend neste piloto.
5. Preservar HTML canônico, URLs diretas e históricas, âncoras, exportações,
   mapa, motor de jornadas e seleção explícita de compiladores/contratos. React
   será integrado ao site atual; não se adota uma SPA integral ou microfrontends
   nesta etapa.
6. Carregar primeiro a estrutura visual necessária e buscar detalhes/fichas
   quando solicitados, com cache por família, revisão e hash do pacote,
   tratamento de erro e fallback ao comportamento atual durante homologação.
7. Reutilizar tokens, temas, fontes e identidade visual de `design-system/`.
   O piloto mantém a apresentação e a navegação existentes.

## Invariantes

- A fonte oficial é única por família e revisão. Nenhum JSON derivado vira
  fonte normativa.
- O core Python continua responsável por semântica e validação normativa.
  Tipos TypeScript complementam a validação em runtime e não a substituem.
- Revisão desconhecida não resolve silenciosamente para a vigente. IDs,
  relações, âncoras, links contextuais e proveniência preservam o namespace
  explícito da família e da revisão.
- A migração preserva as oito revisões publicadas, as 32 atividades, RACI,
  artefatos, guias, habilitadores, FLSA, histórico e as jornadas ligadas à
  revisão exata. Nenhuma fonte ou vigência é alterada pelo piloto.
- O player, seus contratos históricos e o motor Canvas/3D não são reescritos
  pelo piloto do mapa 2D.
- Conteúdo público, identidade de usuários e estado privado/operacional
  permanecem separados. Não adicionar autenticação ou dados privados ao site
  estático.

## Limites do piloto #181

Inclui formalização arquitetural, baseline reproduzível, projeções mínimas em
Python, contrato tipado validado, adaptador JSON estático e detalhes de
atividade/fichas carregados sob demanda no mapa 2D. A validação deverá cobrir as
32 atividades e oito revisões, com equivalência, regressão, métricas e rollback
documentado antes de qualquer substituição do caminho estável.

Não inclui migração integral do mapa, mapa 3D, documentação clássica em React,
player, editor, Learning Studio, integração real com Sabiá, OIDC/Keycloak,
autenticação, banco de dados ou serviço de escrita. Essas frentes mantêm suas
issues e gates próprios.

## Consequências e critérios de avanço

O build mantém a publicação estática e passa a produzir pacotes de consumo
compactos e verificáveis. A interface ganha carregamento e erro explícitos,
cache versionado e uma fronteira de dados que pode receber outro adaptador no
futuro. Em troca, o build e a CI terão uma toolchain de frontend fixada; o
bundle, a acessibilidade e a compatibilidade de cache/URLs passam a ser
medidos junto do HTML.

O avanço para o piloto depende de revisão deste ADR, inventário de contratos e
consumidores, baseline repetível no mesmo ambiente para base e candidata,
seleção de stack/limiares e definição do recorte representativo. Metas iniciais
de redução de HTML e orçamento de bundle são hipóteses do plano técnico, não
resultados confirmados. A decisão de substituir o fallback depende de
paridade funcional e visual, regressão aplicável, medições e homologação
explícita.

## Reversão

O caminho legado permanece disponível por configuração durante homologação.
Para reverter, desabilitar a montagem React e a leitura de pacotes no build,
republicar o artefato validado e conservar as fontes/revisões oficiais atuais.
Rollback de código não reverte nem promove conteúdo ou vigência. Invalidar cache
por geração/hash; não misturar pacotes entre revisões.

## Direções futuras

Explore, Experience, Learn e Create compartilham identidade, contratos e
contexto, com módulos técnicos mantendo suas responsabilidades. Jornadas
continuam no Journey Studio e preservam replay/versionamento. Sabiá poderá ser
integrada por contratos e fronteiras a definir com seus responsáveis. OIDC é a
fronteira preferencial futura, com Keycloak candidato; autorização real deve
ser aplicada por serviço confiável quando houver operações protegidas. Estas
direções não ativam módulos, serviços, login ou integração no piloto.

## Referências

- [Issue #181 e critérios de aceite](https://github.com/stancato-cpqd/Living-Studio/issues/181)
- [Plano técnico ADR 004](Plano_Tecnico_Living_Studio_ADR004.md)
- [ADR 003 — Plataforma](ADR-003-PLATAFORMA.md)
- [Política de CI](CI.md)
