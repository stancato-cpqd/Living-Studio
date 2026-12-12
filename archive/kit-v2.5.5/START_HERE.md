# Living Studio — Codex Handoff v2.5.5

**Objetivo:** transformar a referência executável congelada em uma aplicação sustentável, sem reconstruir nem descaracterizar a experiência. Este é o pacote de implementação vigente, não uma nova versão funcional. Distribuição 2.5.5; serviço/biblioteca 2.5.1; autoria 2.5.2; envelope `soft-glass.journey/1` e perfis versionados permanecem intactos. O usuário autorizou avançar confiando nos testes; não realizou o roteiro de aceite pessoal. Gate técnico de produção continua aberto.

## Leia nesta ordem
1. `AGENTS.md` (única instrução vigente ao agente) e `docs/EXPERIENCE_PRESERVATION.md` e `docs/EXPERIENCE_LOCK.md`.
2. `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_GUIDE.md`, `docs/ACCEPTANCE_CRITERIA.md` e `docs/SECURITY_AND_PERSISTENCE.md`.
3. `contracts/` (schemas + semântica), `configuration/registry.json`, `presentation/`, `workflows/`, `runtime/src/` e `library/`.
4. `design-system/`, `motion-system/`, `runtime/assets/` e as referências executáveis listadas abaixo. A documentação interna dessas pastas pode conter notas de versões anteriores; use-as somente para a descrição do componente, nunca como roadmap ou instrução de integração que contradiga este handoff.
5. `authoring/README.md`, `dist/skill.zip`, `qa/QA-v2.5.1.md`, `qa/QA-v2.5.2.md`, `qa/QA-v2.5.3.md`, `qa/QA-v2.5.4.md`, `qa/QA-v2.5.5.md` e `backlog/ROADMAP.md`.

## Execute antes de alterar
```bash
python tools/verify_frozen.py
python tools/verify_experience.py
python -m pip install -r requirements.txt
python -m pip install -r requirements-experience.txt
python -m pip install pytest
python tools/run_gate.py baseline
python tools/run_gate.py experience
python library/build.py --out /tmp/living-studio-library.html
python library/serve.py
```
Abra http://127.0.0.1:8765 em navegador normal. O HTML independente funciona offline para as jornadas incluídas; importação/persistência requerem serviço local. `tools/run_gate.py` mantém gates separados. Não declare aprovado um teste bloqueado, não executado ou controlado. Para Mermaid, instalar as dependências descritas em `requirements.txt` e Chromium. O ambiente de referência usou Python 3.13.5, Node 22.16.0 e Chromium 144.0.7559.96; browser scripts antigos pressupõem `/usr/bin/chromium`.

## Referências normativas
- `examples/journey-library-v2.5.3.html`: biblioteca de aceite; a cópia `journey-library-v2.5.1.html` é usada pelo serviço.
- `examples/journey-v1.9.12.html`: Antifraude, 118 eventos.
- `examples/planejamento-pessoas.authoring.html`: 32 eventos.
- `examples/commercial-v2.4.4.html`: 18 eventos.
- `examples/workflow-studio.html`: editor de workflow independente.
- `examples/presentation-{complete,narrative,operational}-v2.4.2.html`, `metrics-v2.4.3.html`, `artifact-recompiled-v2.4.3.html`: fixtures de funcionalidades específicas, não alternativas ao shell vigente.
- `examples/preview-*.png`: evidência visual, com prioridade para capturas de aceite e de componentes pertinentes.

Os HTMLs são golden references, não arquivos a editar nem a replicar manualmente. O código novo deve operar a partir dos contratos, assets e fontes. Se houver divergência, registrar evidência e decisão: não alterar silenciosamente uma referência para fazer o teste passar. O manifesto `FROZEN_SHA256.json` autentica por integridade local os bytes congelados; não é assinatura de origem. Guardar a distribuição original fora da árvore de trabalho.

## Primeiro comando ao Codex
Use o texto integral de `CODEX_PROMPT.md`. Não iniciar reescrita, migração de framework ou expansão de escopo por conveniência. Fazer diagnóstico do repositório e executar a referência antes do primeiro incremento.

## Proteção de experiência v2.5.5
Leia `docs/EXPERIENCE_LOCK.md` e `qa/QA-v2.5.5.md`. Os oráculos de pixel, tempo e som estão em `experience-protection/`; `EXPERIENCE_SHA256.json` protege as referências adicionais. G13–G16 complementam G00–G12. Nenhuma alteração perceptível sem aceite explícito. O resultado do gate no baseline não comprova conformidade do código candidato: rodar o harness contra o artefato realmente produzido.
