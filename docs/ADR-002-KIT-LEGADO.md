# ADR 002 — Separação do kit legado

Estado: proposta em implementação incremental (#45).

## Inventário e decisões

- Publicação: `tools/build_journey_site.py` extrai `kit` do commit `5c8c8b14563a28debb5a5d414252a1e588889fe4` para o contrato 1.0. O workflow recupera requisitos e fixture comercial do mesmo commit. Manter esse caminho histórico imutável, com checkout completo.
- Player ativo: `tools/journey_player/` e `design-system/` aplicam apresentação ao HTML compilado. O catálogo também extrai capas do HTML, não de um catálogo de assets atual.
- Autoria: `skills/soft-glass-journey-author/assets/kit/` é um pacote autocontido. Não mover ou apagar sem testar instalação independente. As seis skills possuem snapshots compartilhados com hashes; preservar até estabelecer processo de distribuição reproduzível.
- Personagens: `skills/soft-glass-character-studio/assets/canonical/` é referência de autoria, não fonte de renderização do contrato 1.0 publicado. Alterar imagens ali não altera automaticamente o site.
- Proveniência: `docs/CONTRACTS_MANIFEST.json`, README e hashes congelados devem permanecer rastreáveis.

## Destinos propostos

`engine/`: registro de compiladores e código de versões novas; `contracts/`: fonte de contratos novos; `assets/`: fonte de assets novos com manifesto; `tests/`: regressões do produto. Não criar cópias do kit inteiro como suposta arquitetura ativa. O kit histórico continua recuperável pelo Git; snapshots distribuíveis são derivados e explicitamente versionados. A migração da apresentação ativa deve preservar conteúdo byte a byte antes de qualquer evolução.

## Gates

1. CI do PR #46 verde antes de remover a árvore raiz.
2. Auditar referências externas à árvore `kit/`, incluindo links relativos e verificadores de hashes; distinguir caminhos internos de skills e referências históricas.
3. Migrar em PRs pequenos, preservar os goldens, testar compilação das duas jornadas, conversa, tema e smoke comercial. Comparar visualmente as jornadas.
4. Só remover `kit/` da raiz após verificar dependências e documentar como recuperar o snapshot. Nenhum contrato antigo deve apontar implicitamente para arquivos novos.

Não há neste ADR declaração de aceite visual ou de conclusão da migração.
