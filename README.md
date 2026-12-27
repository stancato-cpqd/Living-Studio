# Living Studio

Fonte de projeto do Living Studio. O kit v2.5.5 é uma referência congelada, não uma implementação aprovada para produção. As skills em `skills/` são candidatas de projeto e ainda não estão instaladas. Consulte [BACKLOG.md](docs/BACKLOG.md) e [SKILLS_CHECKLIST.md](docs/SKILLS_CHECKLIST.md) antes de alterar.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `archive/kit-v2.5.5/` | Conteúdo expandido de `living-studio-codex-kit-v2.5.5.zip` da pasta Drive `Living Studio`. O ZIP interno da distribuição está expandido em `archive/kit-v2.5.5/dist/skill-expanded/`; o arquivo ZIP não é publicado no Git. Os hashes originais permanecem registrados para conferência contra o download de origem. |
| [`skills/`](skills/README.md) | Visão geral, modo de uso e fontes das oito skills candidatas (Process Author e Journey Author como coordenadoras), com detalhes em cada `SKILL.md`. |
| `archive/drive-uploaded-skill/` | Conteúdo expandido do `skill.zip` enviado separadamente ao Drive, preservado como referência histórica. Esta cópia tem uma diferença em `SKILL.md` em relação ao ZIP interno do kit. |
| `docs/` | Backlog, checklist, contrato editorial, manifesto e adendos. |
| `examples/` | Plano de expressões e imagem de auditoria enviados ao Drive. |

Os arquivos do Drive são uma fotografia inicial, sem sincronização automática. A partir da publicação do repositório, novas alterações devem ser versionadas aqui, mantendo as referências congeladas separadas de implementações candidatas. A autoria não exige API externa; a compilação e importação reais dependem do ambiente de execução do produto.

## Proveniência

- Pasta de origem: [Living Studio no Drive](https://drive.google.com/drive/folders/1vmnFEXUc-Zhm2RxHM9-xRcYWfSG2VpZm).
- Kit expandido: `living-studio-codex-kit-v2.5.5.zip` (Drive ID `1VlJdIKvU8uBJohQkoRDl2i2MjlAildCw`); SHA-256 do ZIP original registrado em `docs/CONTRACTS_MANIFEST.json`.
- Skill histórica expandida: `skill.zip` (Drive ID `1zTavMI3uZ14Ar93OkYRgwYdy52-U_F9z`); as candidatas r2 estão em `skills/`.
- `docs/EXPRESSIONS_CONTRACT.md` (Drive ID `1p_Rkck1cxPm5ei-QDhhno_4c9lyf9vZ_`), `examples/planejamento.expressions.draft.json` (Drive ID `1OgHhDD5Nog6VAeMT_UjZSCvXHJnqqGc_`) e `examples/architect-expression-audit.png` (Drive ID `10pE_5TnhD21292BAXVa-yggYSfmNf8oa`).

Os cinco downloads foram comparados byte a byte (SHA-256) às cópias de trabalho antes da preparação deste repositório: kit `7653b48fa8a520cd70810c7c4f76193ae431243e14a6151483bff4cdd7945f8f`, skill histórica `12754ab73f62473838e748f5f3e21122715b11a34c62cda2f31fe171bd6eb1ed`, contrato `b71aadd6e8c2e6045dbb2cb329aae1152a36ead55b0fb071c1e1034c8932c295`, plano `cf56fc0c1d37aa3ad7389a5d63005958706c7a28d1be6c1234bd89fceed63ef4` e imagem `f6c9a06faff3ae098ac99263ec95080907fde7f5aa45cdbb7cdbb49bc6c99a42`.

## Design system ativo

Consulte [`design-system/`](design-system/) para qualquer mudança visual. `archive/kit-v2.5.5/design-system/` é somente a referência congelada. A apresentação publicada usa a versão ativa, independentemente do contrato da jornada.

## Arquitetura de publicação

O Living Studio usa um build estático em `tools/build_journey_site.py`. A aplicação reúne o módulo de jornadas e a fronteira para o futuro módulo de processos. Consulte o [ADR 003](docs/ADR-003-PLATAFORMA.md) e o [plano de integração de Process Studio](tools/process_studio/README.md).

- [`engine/`](engine/README.md): seleção e preparação dos compiladores versionados.
- `assets/v1/`: biblioteca visual da versão publicada, verificada contra o snapshot original.
- [`assets/v2/`](assets/v2/): biblioteca de personagens para a autoria de novas cenas e a apresentação no site.
- `contracts/v1/`: contratos originais verificados antes da compilação.
- `journeys/`: pacotes declarativos publicados.
- `tools/journey_player/`: compilação do catálogo, apresentação complementar e regressões do Journey Studio.

As skills mantêm snapshots autocontidos para instalação independente; não são a fonte de renderização do site.
