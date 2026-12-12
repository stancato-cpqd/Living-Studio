# AI Authoring Kit 2.5.2 — Living Studio

Autoria colaborativa de jornadas declarativas, sem editar a plataforma. Compatível com o importador 2.5.1 e envelope `soft-glass.journey/1`. Esta revisão altera somente a autoria, não o player ou a API.

## Modos de trabalho
- **Journey Discovery:** para novas jornadas sem briefing suficiente, conduzir entrevista progressiva conforme `references/JOURNEY_DISCOVERY.md` na raiz da skill. Independente do domínio e do processo; verificar compatibilidade antes de compilar.
- **Discussão:** explorar objetivo, público, fontes, limites e alternativas. Não gerar arquivos automaticamente.
- **Roteirização:** construir/revisar capítulos, cenas, falas, eventos, decisões e artefatos; distinguir narrativa de processo. Trabalhar incrementalmente e registrar premissas, sem exigir aceite a cada fala.
- **Compilação:** quando solicitada, gerar/validar o pacote declarativo, relatório real e prévia HTML opcional. A aprovação factual cabe ao dono do processo.
- **Revisão:** recuperar o pacote original; preservar ID da jornada, IDs e conteúdo não afetados, e opções. O importador cria a revisão ao receber conteúdo diferente para o mesmo ID. Não sobrescrever versões originais. Para uma jornada independente, escolher novo ID.

## Fluxo
1. Usar `templates/brief.md` e `PROMPT.md`. Ler `contracts/JOURNEY_PACKAGE.md`, `SCENARIO_AUTHORING.md`, `EVENT_CATALOG.md`, schemas e workflow selecionado. Exemplos são fictícios.
2. Consultar `asset-catalog.json`, gerado de `configuration/registry.json` e manifests/âncoras reais. Cada perfil tem seu próprio catálogo. Selecionar apenas referências cadastradas. Perfis novos precisam de cadastro confiável pela equipe da plataforma.
3. Escrever cenário em `scenarios/` e Markdown em `scenarios/documents/`, com IDs de eventos correspondentes. Criar opções JSON separadas quando usar perfis não padrão. Guardar premissas em Markdown fora do envelope.
4. Executar o CLI canônico abaixo (Python, Node, requirements.txt; Mermaid precisa Gradio 6.5.1 e Chromium local). Não alterar runtime, schemas ou políticas para fazer o cenário passar.

```bash
python authoring/author_package.py scenarios/commercial.demo.json --options library/samples/commercial.options.json --package output/commercial.journey.json --report output/validation.json --preview output/commercial.html
```

Também é possível validar um pacote existente ou revisado:

```bash
python authoring/author_package.py library/samples/commercial.journey.json --package output/reviewed.journey.json --report output/reviewed-validation.json
```

Use novos caminhos de saída a cada execução. O comando reutiliza `library/package.py` e executa o mesmo compilador da API. Não publica, não importa automaticamente e não usa tokens. Em erro, não entrega pacote validado; fornece relatório. A prévia HTML é opcional para o usuário, mas a compilação sempre acontece. Se não houver dependências, reportar como não validado; não inventar resultados. `author.py` continua disponível para compatibilidade, mas o novo CLI é a referência para exportar.

## Entrega
Entregar `.journey.json` validado, premissas e relatório, além de HTML opcional. O arquivo JSON é o único aceito pelo importador. Para importar, abrir biblioteca através de `python library/serve.py` no ambiente local. Não enviar HTML para importação. Não afirmar persistência real antes de testar. Não executar Jira, CRM ou outros sistemas. O modo AI-Assisted é o suportado; Voice System, capacitação e prática ficam no backlog.
