# Arquitetura vigente — referência e produto

A referência executável já tem biblioteca, importação local, compilador canônico e player. Não partir do pressuposto antigo de que importação ainda não existe. O objetivo do Codex é integrá-la e tornar o produto robusto. Não prescrever framework novo sem inspecionar o repositório.

```mermaid
flowchart TD
 A[Autoria colaborativa / skill] --> P[Journey Package 1: JSON e Markdown]
 P --> V[Validação estrutural e semântica canônica]
 C[Registro confiável: workflows, terminologia, apresentação, métricas, assets] --> V
 V --> R[Reducer: replay determinístico]
 V --> T[Adapter: frames e dimensões]
 V --> S[Persistência por família e revisão]
 S --> L[Journey Library]
 L --> J[Journey Player]
 R --> J
 T --> J
 M[Virtual Clock / Motion / Sound] --> J
 D[Design System / Asset Library] --> J
 W[Workflow Studio] --> L
```

## Mapeamento de autoridade
| Módulo | Implementação existente | Fronteira |
|---|---|---|
| Domínio | `runtime/src/engine.js` | Estado e políticas por eventos, sem UI/I/O |
| Configuração | `runtime/configuration.py`, `presentation_assets.py`, `configuration/registry.json` | Resolução de referências versionadas confiáveis, sem novos perfis vindos de autores |
| Validação/adapter | `runtime/build.py`, `library/package.py` | Schema, semântica, âncoras, replay, documentos, DATA seguro |
| Tempo/narrativa | `clock.js`, `narrative.js`, `onboarding.js`, `sound.js` | Relógio virtual e comportamento, não dias de negócio |
| Projeção | `app.js`, `roadmap.js`, CSS/tokens | Renderizar sem mutar diretamente o domínio |
| Catálogo | `library/build.py`, `app.js`, `management.js`, `import.js` | Navegação, revisão, metadados e progresso |
| Serviço | `library/serve.py` | HTTP loopback, compilação isolada por subprocesso; referência apenas |
| Artefatos | Markdown e `mermaid_render.py` | Fonte textual, render seguro, acesso por cursor |
| Autoria | `authoring/author_package.py`, `dist/skill.zip` | Mesmo compilador; não depende de API de IA nem de acesso ao repositório de produção |
| Editor workflow | `runtime/build_workflow_studio.py`, HTML | Edição/exportação de configuração; não instala perfis automaticamente |

O pacote usa `soft-glass.journey/1`, scenario e documents, options opcional. IDs de família e versão de revisão não são versões do player, distribuição ou perfil. Preservar versões de perfil e snapshot da configuração resolvida por revisão, sem reinterpretar uma jornada histórica quando defaults mudarem. Implementar digest estável e migração explícita no produto. A referência mantém pacote+HTML compilado por revisão no IndexedDB, progresso/metadados dos exemplos em localStorage; não confundir com durabilidade em servidor. Manter adapter de persistência isolado. No produto, resolver se o alvo é local ou multiusuário antes de alterar o modelo. Se houver backend, autenticação, autorização por recurso, backups e isolamento são requisitos de produção. Não expor o serviço loopback atual à rede.

## Evolução sem implementação antecipada
Journey é o módulo atual. Learning e Practice poderão reutilizar apresentação, assets, workflow, métricas e persistência por interfaces; dados pedagógicos/decisões ramificadas em contratos separados, não no envelope 1. Voice System futuro usa interface de áudio e relógio, não altera estado de negócio. Não construir módulos vazios ou abstrações especulativas para antecipar 3.x. Preservar fronteiras e contratos extensíveis.
