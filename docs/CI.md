# CI e publicação — Living Studio

Objetivo: reduzir o tempo de feedback sem criar uma arquitetura incremental específica do GitHub Actions antes da migração ao Jenkins. O build permanece completo e utiliza o compilador histórico autorizado. Não há modificação de conteúdo, contrato ou golden.

## Perfis

| Perfil | Seleção | Validação |
| --- | --- | --- |
| quick (rápido) | Apenas documentação Markdown e instruções das skills explicitamente permitidas | Contratos + smoke Chromium/WebKit de todas as versões e jornadas |
| targeted (direcionado) | Perfis editoriais, relevância e fluxo de artefatos ou respectivos arquivos específicos | Base + união dos grupos pertinentes |
| complete (completo) | Motores, contratos, design-system, novas versões/jornadas, CI, demais caminhos ou impacto desconhecido | Base + todos os grupos existentes, quatro shards de versões (navegador × tema) |

A lista de caminhos é deliberadamente conservadora; ampliar somente com comprovação de cobertura. Alterações mistas recebem a união dos grupos ou completo quando necessário. Não usar marcadores de commit para dispensar testes. O perfil completo roda diariamente às 03h de Brasília (06h UTC), e em execução manual; a execução noturna não publica. As verificações visuais específicas preservam a matriz existente (inclusive 320/768/1440 em Chromium e 320/390/1440 em WebKit, onde aplicável). Smoke em 390/1440 com ambos os temas e navegadores é obrigatório em todos os perfis.

## Comandos portáveis

A partir da raiz, com Python 3.13, histórico Git acessível e dependências do kit congelado:

```bash
git show 5c8c8b14563a28debb5a5d414252a1e588889fe4:kit/requirements.txt > .ci-requirements-journey.txt
python -m pip install -r .ci-requirements-journey.txt
python -m playwright install --with-deps chromium webkit
export CHROMIUM_PATH="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')"
python tools/ci_pipeline.py plan --base "$LAST_VALIDATED_SHA"
python tools/ci_pipeline.py build /tmp/living-studio-site --base "$LAST_VALIDATED_SHA"
python tools/ci_pipeline.py run contracts /tmp/living-studio-site
python tools/ci_pipeline.py plan --full
```

Para executar os grupos do plano, distribua os itens de `matrix.include` entre executores. Cada um instala somente os browsers declarados e recebe o mesmo diretório do build. Use uma pasta de saída nova. A opção `--full` não dispensa a verificação histórica quando há base disponível.

No Jenkins, substituir apenas a orquestração YAML: usar SHA da última execução aprovada/publicada como base, armazenar o artefato (stash/unstash ou equivalente), executar os grupos em paralelo, publicar somente com todos os resultados bem-sucedidos. Manter isolamento por execução. Caso base ou diff não sejam confiáveis, executar completo. No GitHub, a base de push é o último push aprovado do workflow; se não encontrada, usa-se o commit anterior para integridade quando disponível mas executa-se integral. PR usa a base da integração. Pushes superados são cancelados; a regressão noturna tem fila independente.

## Ambiente e publicação

O Actions compartilha o build como artefato por execução e usa cache de pip e dos binários Playwright por arquitetura, versão efetiva e navegadores. Bibliotecas nativas são instaladas com a rotina oficial do Playwright; Chromium é necessário para Mermaid na compilação. O deploy no Pages só ocorre após o build e todos os jobs da matriz passarem; o artefato publicado vem da mesma pasta que foi compartilhada com os testes. A CI imprime tempos por grupo/comando e resumo do perfil. A aprovação de um perfil seletivo não é aceite visual integral. Validação de contrato, publicação e aceite visual são distintos.

Não implementar cache de compiladores, build incremental, deduplicação extensiva ou dependências específicas do Jenkins agora. Medir os tempos reais e o consumo de runners antes de expandir otimizações.
