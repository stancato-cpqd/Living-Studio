# CI e publicação — Living Studio

Política vigente (#170): simplificar o tempo de feedback e estabilizar a publicação sem apagar as suítes de regressão. A aprovação rotineira não equivale à regressão integral nem a aceite visual.

## Perfis

| Perfil | Gatilho | Verificações |
| --- | --- | --- |
| Rotineiro | PR e push | Contratos críticos, integridade histórica e publicação, build único, smoke funcional e abertura de jornadas/versões em Chromium desktop (1440 px), tema claro. Grupos desktop selecionados pelo diff. |
| Integral | Execução manual ou noturna (03h Brasília / 06h UTC) | Todas as suítes existentes, fixtures históricas isoladas, Chromium e WebKit, desktop/mobile, claro/escuro e acessibilidade. Não publica. |
| Homologação instrumental | Manual no workflow separado ci-homologation.yml | Medições sintéticas dos perfis anteriores; não publica nem bloqueia o fluxo rotineiro. |

O perfil rotineiro substitui o modo sombra (a variável LIVING_STUDIO_CRITICAL_GATE deixa de governar o workflow). A regressão integral permanece obrigatória quando explicitamente solicitada e recomendada antes do aceite de mudanças que afetem Safari, mobile ou tema escuro. A publicação rotineira não aguarda a integral; riscos específicos desses ambientes podem ser detectados posteriormente. A seleção não depende de mensagem de commit. Caminhos desconhecidos ativam todos os grupos desktop rotineiros (versões, artefatos, relevância e Create), sem promover a execução automática para WebKit/mobile/escuro. Alterações conhecidas selecionam apenas grupos pertinentes. Os testes especializados de pacote de autoria mantêm seus gatilhos.

## Pipeline

Um runner prepara Python, Node e Playwright uma única vez, compila o site, roda o gate crítico e os grupos selecionados sobre o mesmo artefato. Chromium usa cache e tenta iniciar antes de qualquer instalação nativa; mantém fallback de instalação se necessário. A rotina não usa WebKit. A execução integral prepara os dois navegadores uma vez e percorre os grupos em sequência, com timeout separado (60 min, contra 10 min na rotina). Fixtures arquivadas são compiladas somente para a integral e jamais publicadas. A homologação manual é excepcional e mantém seus runners de medição isolados.

O Quality gate estável exige sucesso de todo o job de build/validação; falha/cancelamento impede o deploy. O push usa a base do último push bem-sucedido; na ausência, o commit anterior. Uma base ausente ou não ancestral bloqueia PR/push. O artefato Pages é empacotado somente após os checks selecionados e o deploy não recompila. A publicação exige push na main, autorização via variável JOURNEY_PAGES_ENABLED e gate aprovado. Execuções integrais, manuais e noturnas usam concorrência separada dos pushes.

## Comandos portáveis (GitHub Actions / Jenkins)

Preparar Python 3.13, Node 22, Git com histórico e dependências do compilador:
    
```bash
git show 5c8c8b14563a28debb5a5d414252a1e588889fe4:kit/requirements.txt > .ci-requirements-journey.txt
python -m pip install -r .ci-requirements-journey.txt
python -m playwright install chromium
export CHROMIUM_PATH="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
python tools/ci_pipeline.py plan --base "$LAST_VALIDATED_SHA" --routine > plan.json
python tools/ci_pipeline.py critical /tmp/living-studio-site --base "$LAST_VALIDATED_SHA"
python tools/ci_pipeline.py run-plan plan.json /tmp/living-studio-site
```

Em executor sem bibliotecas nativas necessárias, preparar Chromium com dependências e verificar o lançamento. Na integral, preparar ambos os browsers e executar:

```bash
python -m playwright install --with-deps chromium webkit
python tools/ci_pipeline.py plan --full > plan.json
python tools/ci_pipeline.py critical /tmp/living-studio-site --full
python tools/ci_pipeline.py build-historical /tmp/living-studio-site-historical
python tools/ci_pipeline.py run-plan plan.json /tmp/living-studio-site
```

Usar diretórios de saída novos. Base vazia é aceita apenas para prévia/validação não publicável. O gate crítico inclui CRITICAL_TESTS (rejeições e invariantes), build canônico com check_publication, validação de referências reais e smoke de abertura e navegação, incluindo atividade, papéis/artefatos, busca, documentação, versões e replay. O perfil integral preserva troca de tema, entrada mobile e matriz completa. O smoke verifica a ausência do atalho do Create na entrada institucional, abre o editor diretamente em `/create/` e verifica o retorno à versão publicada. A regressão reutiliza o bundle publicado.

## Medição e evolução (#170)

Registrar perfil, grupos efetivamente executados, Critical duration (sem setup), tempo de job (checkout, setup, validações e uploads) e tempo de ponta a ponta (inclui fila). A meta histórica de 60 s de gate preparado e a meta operacional de 1–3 min de publicação rotineira são objetivos, não resultados homologados. Manter testes negativos e evidências de equivalência, sem modificar goldens para aprovar. A homologação de dez mudanças representativas, mediana/p95 e falhas controladas permanece acompanhamento da issue #170; o modo sombra não bloqueia a política rotineira autorizada. Não confundir benchmark sintético com aceite de uma mudança semântica.

Adicionar testes somente para contratos, regras de negócio, integridade, segurança, compatibilidade, acessibilidade ou comportamentos essenciais. Preferir fixtures pequenas e testes proporcionais. Os testes e fontes do kit congelado não são alvo. No Jenkins, usar ambiente isolado com dependências já preparadas, sem executar código não confiável em runner persistente privilegiado.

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

