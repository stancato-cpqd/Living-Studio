# Estratégia de implementação incremental

| Fase | Entrega | Gate de saída |
|---|---|---|
| 0 Inventário | Branch/commit, stack e dados preservados, referência executada, mapa de dependências/arquivos | Hashes íntegros e baseline reportada; bloqueios explícitos |
| 1 Paridade vertical | Biblioteca → player → retorno; importação canônica → revisão → replay; sem redesign | Três jornadas e perfis alternativos; testes golden e smoke passam |
| 2 Persistência e segurança | Adapter durável, identidade de revisão, migração, tratamento de falhas, validação e isolamento | Native reload/restart, backup/restauração, testes negativos e threat model |
| 3 Integração sustentável | Modularizar apenas pontos necessários; reutilizar assets; performance, acessibilidade e Mermaid offline | Comparações de frames, screenshots, teclado/mobile, playback integral; dependências auditadas |
| 4 Autoria e release | Skill instalada/testada em nova conversa, pacote criado e importado, documentação de operação e rollback | Todos os gates técnicos, relatório de conformidade e aceite das diferenças perceptíveis |

Não criar UI alternativa só para acelerar. Não importar histórico inteiro na árvore ativa. Se o repositório já tiver elementos úteis, conservar e integrar com adaptadores. Cada fase pode ser entregue em PR pequeno e reversível. Não fazer migração de framework sem ADR e justificativa. Para um loader de runtime, preservar as mesmas validações, snapshots e semântica; o compilador está disponível e pode continuar sendo usado até a alternativa demonstrar equivalência. Um loader não pode trocar parcialmente a sessão em caso de erro. Preserve a interface de QA ou forneça adaptador funcionalmente equivalente.

## Artefatos esperados do Codex
- Mapa de equivalência módulo/arquivo, ADRs (contexto, alternativas, decisão, consequências, rollback), matriz de conformidade por gate.
- Código, fixtures, testes automatizados, evidência de paridade e relatório de divergências com capturas; CI que falha para regressão real.
- Instruções de instalação, desenvolvimento, build, execução, backup/restauração e migração; inventário de dependências e assets.
- Relatório final sem somar testes de gerações diferentes como uma nova execução; diferenciar golden, controlled, native, físico, instalado e não executado.

## Gate de experiência v2.5.5
Antes de refatorar, verifique os manifestos e execute o harness de experiência; após cada incremento relevante, compare o candidato efetivo. Siga [EXPERIENCE_LOCK.md](EXPERIENCE_LOCK.md) e não recapture goldens.
