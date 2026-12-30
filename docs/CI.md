# CI e publicação — Living Studio

Objetivo: feedback crítico em até 60 segundos em ambiente preparado, sem sacrificar contratos, segurança, semântica do processo, versões publicadas ou o funcionamento essencial. Evolução da #118, acompanhada pela #170. Não é uma meta de cobertura nem um timeout que transforma falha em aprovação.

## Política

| Nível | Quando | Verificações |
| --- | --- | --- |
| Crítico | Todo PR e push | Casos negativos dos validadores, build único completo, integridade histórica e de publicação, abertura de todas as jornadas/versões em Chromium (claro/escuro, desktop/mobile), um percurso de uso real. |
| Complementar | Impacto conhecido de artefatos, relevância ou editorial | Crítico + grupos pertinentes. Mudanças mistas recebem a união. |
| Complementar completo | Motor, contratos, design system, novas jornadas/versões, CI, impacto desconhecido, execução manual e noturna | Crítico + regressão existente, inclusive WebKit, acessibilidade e quatro shards de versões. |

O plano é escolhido por diff confiável, nunca por mensagem de commit. Somente os caminhos de baixo risco explicitamente enumerados em `tools/ci_pipeline.py` podem usar o gate crítico isolado. Não ampliar a lista sem demonstrar que o comportamento essencial é coberto. O horário noturno é 03h de Brasília (06h UTC); execuções manuais e noturnas não publicam. Somente push na main aprovado pode publicar.

Adicionar testes somente para contratos, regras de negócio, integridade, segurança, compatibilidade, acessibilidade ou comportamentos essenciais. Testar comportamento observável, não detalhes cosméticos, geometria ou implementação interna sem justificativa. Preferir fixtures pequenas, casos representativos e reutilização do site compilado. Testes especializados das skills mantêm seus gatilhos.

## Comandos portáveis (GitHub Actions / Jenkins)

Usar Python 3.13, histórico Git acessível e dependências do compilador:

```bash
git show 5c8c8b14563a28debb5a5d414252a1e588889fe4:kit/requirements.txt > .ci-requirements-journey.txt
python -m pip install -r .ci-requirements-journey.txt
python -m playwright install --with-deps chromium
export CHROMIUM_PATH="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
python tools/ci_pipeline.py plan --base "$LAST_VALIDATED_SHA"
python tools/ci_pipeline.py critical /tmp/living-studio-site --base "$LAST_VALIDATED_SHA"
```

A lista explícita `CRITICAL_TESTS` testa rejeições e invariantes básicas; o build valida as fontes reais, e `check_publication` compara o histórico e exige saídas não vazias. O smoke usa o mesmo site gerado; também percorre atividade → papel/artefato, busca, documentação, troca de versão, tema, reprodução e navegação entre módulos. O percurso roda por HTTP local; o gate de abertura usa dois pares representativos (desktop claro e mobile escuro); a matriz completa de quatro pares continua na regressão complementar. Use diretório de saída novo. O CLI admite base vazia em prévia local, que não valida imutabilidade histórica; não utilizar essa opção para publicar.

Para a regressão complementar, instalar os browsers declarados por cada grupo, compartilhar o diretório do build crítico e executar:

```bash
python tools/ci_pipeline.py plan --base "$LAST_VALIDATED_SHA" --full
python tools/ci_pipeline.py build-historical /tmp/living-studio-site-historical
python tools/ci_pipeline.py run contracts /tmp/living-studio-site
# Repetir run para os grupos do plano, em paralelo quando adequado.
```

Um único job faz as validações críticas; um job agregador leve, sem checkout nem instalação, consolida o resultado e impede merge/publicação caso uma regressão aplicável falhe. O gate de PR não precisa transferir um artefato quando não há regressão. O push usa o SHA do último push aprovado como base; se não há histórico de execuções, exige o commit anterior e o plano completo. Uma base ausente ou não ancestral bloqueia PR/push. Nunca substituir a base validada por uma base mais recente desconhecida. O deploy só usa o próprio artefato do gate e aguarda os grupos aplicáveis. No Jenkins manter o mesmo contrato usando os passos Python, o armazenamento de artefatos e um executor isolado previamente preparado.

## Transição e medição (#170)

Por padrão, `LIVING_STUDIO_CRITICAL_GATE` ausente/falso mantém o plano legado junto do novo (modo sombra). O build público alimenta ambos; o build separado de fixtures históricas só atende às regressões e nunca é publicado. O resumo registra o perfil e os grupos complementares e os logs registram `Critical duration` (contratos + build + smoke, sem setup). O tempo de job do Actions inclui checkout, preparação e uploads; tempo desde o disparo inclui fila. Não confundir as métricas.

1. Comparar pelo menos dez execuções representativas (dados, UI local, mudanças mistas e alto risco); registrar conclusões, mediana e p95 de gate e job, cache frio/quente e custos de runner.
2. Demonstrar falhas controladas: JSON inválido, referência de papel/atividade/artefato inválida, transição indevida, alteração em revisão publicada, saída ausente, erro JS de abertura e seletor de versão inoperante. Testes negativos existentes permanecem ativos. Não modificar goldens para obter aprovação.
3. Após revisão, ajustar os required checks para o check estável `Quality gate`, que consolida build e regressão aplicável; conferir as regras reais de proteção da branch (o conector da análise não pôde lê-las). Remover a exigência de nomes de jobs opcionais/antigos, inclusive `plan`, se configurada.
4. Definir a variável de repositório `LIVING_STUDIO_CRITICAL_GATE=true` para ativar o gate único em PRs comuns. Para reverter, remover a variável ou definir false. Nenhuma configuração de proteção ou variável é alterada automaticamente por este PR.

Não apagar os testes complementares durante a comparação. Depois de evidência de equivalência, retirar checagens cosméticas redundantes e refatorar as compilações auxiliares (prioridade: versões, avisos, navegação, relevância e integração); preservar cobertura semântica e acessibilidade. Os 22 arquivos de testes do kit congelado não são alvo.

O baseline observado no PR #158 foi 42,6s de build/publicação e 9,2s de smoke Chromium, além de ~35s de preparação do build. A meta de 60s requer medir o novo percurso, preparar o ambiente e reduzir overhead, não simplesmente desativar verificações. Usar ambiente imutável e isolado com dependências pré-instaladas quando viável; não executar código de PR público não confiável em runner persistente privilegiado. Sem build incremental ou cache de compiladores nesta etapa.

Validação seletiva, publicação e aceite visual são distintos. Informar resultados efetivos e limitações; não declarar homologação antes de cumprir os critérios.

### Homologação da autoria formal (#189)

O grupo complementar `process-author` gera uma prévia isolada da fixture
de oficina de bicicletas junto do catálogo real, sem promovê-la. Reutiliza
um build para os checks de rotas, vínculos exatos e exportações e para
Chromium/WebKit (desktop/mobile, temas, fichas, busca via teclado, retorno
e versões). O relatório e site de prévia nunca são artefatos de deploy.
Os testes unitários de autoria também integram o gate crítico.

### Seleção por módulo e custo (#170)

- Alterações locais do renderer executam contratos, testes de UI e regressão da revisão vigente Chromium, sem repetir os quatro shards históricos. Motor, contratos compartilhados, novas revisões, caminhos desconhecidos e CI continuam com regressão integral. O plano candidato é registrado em modo sombra.
- Dados de fluxos de artefatos executam a regressão da publicação atual; o perfil integral preserva o trace arquivado. O build histórico só é feito se grupos selecionados o consomem. A matriz noturna/manual preserva casos de pixels, geometria, temas e acessibilidade.
- O gate crítico compila o Create (Node 22, lockfile) uma única vez e inclui o bundle na rota `/create/` do artefato oficial. O smoke verifica a ausência do atalho no portal, abre o editor diretamente pela rota `/create/` e verifica o retorno à versão publicada; o grupo complementar Create usa os mesmos arquivos para testes Node e Chromium, sem recompilar o bundle. Alterações no módulo e o perfil integral selecionam esse grupo. Falhas bloqueiam o Quality gate.
- Chromium tenta usar dependências nativas já disponíveis, com fallback para instalação completa e verificação real de lançamento. WebKit mantém instalação integral.
- A ativação definitiva permanece condicionada à homologação #170. Registrar grupos candidatos e medir tempo fim a fim; não confundir a amostra recente de PRs de alto risco com dez mudanças representativas.

### Homologação instrumental (#170)

O workflow separado `ci-homologation.yml` executa dez gates reais e não publica nada. Em checkouts descartáveis, commits locais de whitespace simulam documentação, UI, dados, mudanças mistas e alto risco; o diff real seleciona perfis candidato/sombra. O resumo separa gate, preparação e tempo até o gate, registra mediana/p95 (nearest rank) e não confunde tempo da regressão complementar com o gate. A configuração é intencionalmente sintética: não substitui evidência de equivalência em mudanças semânticas e a regressão normal do PR. Não ativa a variável global automaticamente. O build registra tempos parciais com `LIVING_STUDIO_BUILD_TIMINGS=1`.

### Renderização concorrente e preparação do Chromium (#170)

A compilação continua integral: o CI usa dois processos de renderização
(`LIVING_STUDIO_RENDER_WORKERS=2`), após carregar/validar todas as versões e
resolver as referências de jornadas. As comparações históricas e seus HTMLs
são calculados uma única vez por par de versões; o pai verifica colisões,
aplica os avisos históricos e grava o artefato completo. Não há cache de
site em disco, nem reuso entre commits. Links relativos usam memoização
limitada ao processo Python. A contenção de links clássicos compara componentes
de caminhos normalizados com raízes pré-calculadas, sem reconstruir ancestrais
para cada link; as regras de navegação permanecem as mesmas. O modo sequencial permanece padrão e é usado
em plataformas sem `fork`; os workers só são ativados no CLI de build
isolado. Erros de renderização continuam bloqueantes.

O preparo Chromium tenta abrir o browser já disponível antes de reinstalar;
em caso de falha mantém o fallback completo. WebKit conserva o preparo
integral. O resumo da homologação registra seis fases do build, mediana/p95
e quantas amostras ficaram em até 60 s, tanto do gate preparado quanto do
tempo desde o primeiro passo (checkout + setup + gate, sem fila). O modo
sombra, required checks e regressão complementar não mudam.

A comparação serial/paralela inclui as rotas e conteúdos (ZIP por entradas,
ignorando timestamps) e referências semânticas entre duas famílias
fictícias. As dez simulações de whitespace continuam medindo seleção e
custo, não equivalência semântica nem a duração da pipeline completa.
