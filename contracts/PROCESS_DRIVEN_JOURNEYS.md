# Jornadas orientadas pelo processo — vínculo /2

A fonte é o JSON formal da versão selecionada em `process-content/<versão>/process.json`, não o mapa editorial nem o kit histórico. O vínculo é um arquivo separado `<id>.process-links.json` ou `journey.process-links.json` ao lado do pacote. O formato legado sem `format` continua válido e mantém sua apresentação. Jornadas ilustrativas/livres não precisam do arquivo. Nenhuma mudança no contrato de replay.

## Autoria

1. Journey Author identifica processo e versão exatos, verifica o release e a procedência, e pergunta apenas o objetivo, recorte e decisões materiais. Process Designer seleciona atividades pelo ID, com justificativas de escopo (representada, planejada, omitida). Atividades não selecionadas não são automaticamente não aplicáveis. Preserve paralelismo, retornos e condicionais; não imponha sequência artificial.
2. Story Director associa cada beat ao ID de atividade e papel formal (IA/narrador não é papel), ou a contexto externo com razão. O papel de quem fala não substitui o papel de quem realiza a ação. Use o mapa visual de papéis da versão. Separe instância concreta do tipo de artefato; documentos auxiliares sem equivalência formal têm justificativa em `contextualInstances`.
3. Relacione operações realmente executadas a eventos no intervalo do cursor daquele beat. `artifactIds` são referências de contexto, não afirmam execução. `actions` são ações observadas suportadas: C/A/V dos eventos conhecidos no validador; as demais operações podem exigir suporte adicional. Não converta mudança de status, solicitação ou revisão rotineira em operação formal. Consultas narradas sem evento continuam referências, não evidência de replay. Autoridade humana e condição são revisadas editorialmente; AI-Assisted exige solicitação humana quando a IA executa uma ação formal simulada.
4. Compile com o engine ativo e execute o build integrado. Para validação formal isolada:

```bash
python -m tools.journey_player.validate_process_links journeys/<id>/journey.json --process-source process-content/0.12/process.json
```

Um erro bloqueia a nova jornada formal. O piloto preexistente Jataí mantém dois desvios de atualização anteriormente roteirizados, explicitamente revisáveis, sem alterar replay; o build aceita somente esses dois avisos documentados. A validação estrita do piloto sinaliza as divergências; para relatório do piloto use `--pilot-review`. Não use esse modo em novas jornadas. A validação automatizada cobre IDs, versão, escopo, papéis/identidades, operações mapeadas, autoridade de decisões, delegação e cursores; não homologa o processo, aplicabilidade, intenção de texto ou exceções de negócio.

## Apresentação

A barra formal substitui visualmente a barra editorial somente para vínculos /2. O recorte deriva do processo formal (inclui grupos paralelos, ciclo por incremento e apoio condicional); a navegação por macro leva ao primeiro beat representado e acompanha reprodução, pausa e seek. Macrovisitada não significa concluída. A atividade atual abre o diálogo de referências existente; o mapa completo é acessível por link. Os links reversos continuam apontando para beats. Sem processo carregado ou com formato antigo, preserve a apresentação anterior. A coexistência de múltiplas versões formais no mesmo build e os painéis adicionais permanecem evolução posterior.
