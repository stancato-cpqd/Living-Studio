# Living Studio — roteiro de aceite v2.5.3

**Status: candidato ao aceite funcional; não é um release de produção.**

## 1. Abertura
Abra `examples/journey-library-v2.5.3.html` em um navegador convencional. O HTML contém as três jornadas e o Workflow Studio; não precisa de internet, servidor, instalação de skill ou Codex para explorar o conteúdo embarcado. A prévia do aplicativo de chat pode restringir scripts; se isso ocorrer, use o arquivo local no navegador. Para importação real, siga a seção 4.

## 2. Roteiro essencial (cerca de 10–15 minutos, amostragem)

| ID | Ação | Resultado esperado | Aceite |
|---|---|---|---|
| A1 | Abrir biblioteca, pesquisar Antifraude e limpar a busca; experimentar filtros e detalhes | Catálogo compreensível, três jornadas, navegação clara | Pendente |
| A2 | Abrir Antifraude, experimentar próximo/anterior, pausa, velocidade e capítulos | Diálogos legíveis, personagens e transições coerentes, controle intuitivo | Pendente |
| A3 | Em Antifraude, observar ações, Kanban/Plano e indicadores; abrir um artefato e fechar | Relação clara entre narrativa, tickets, artefatos e resultados; sem confundir o conteúdo ilustrativo com processo oficial | Pendente |
| A4 | Voltar à biblioteca, abrir Planejamento de pessoas e avançar algumas falas | Jornada menor reutiliza os componentes e mantém identidade visual | Pendente |
| A5 | Abrir Do lead ao contrato, avançar até o resumo final | Terminologia comercial, pipeline e resultados adequados ao domínio | Pendente |
| A6 | Abrir Workflow Studio e retornar à biblioteca | Navegação clara entre módulos | Pendente |
| A7 | Repetir o trecho preferido no celular (ou janela estreita) | Controles acessíveis, leitura e rolagem adequadas | Pendente |
| A8 | Comparar os perfis de apresentação nos exemplos opcionais | A composição se adapta ao propósito sem perder a identidade visual | Pendente |

Não é necessário assistir às três jornadas integralmente, nem validar a correção factual dos cenários fictícios. Se houver ajuste, descreva o que aconteceu, em qual tela/jornada e, se possível, envie captura. Indique aprovação, aprovação com ajustes ou necessidade de revisão. Aceite visual não equivale a aceite técnico de produção.

## 3. Exemplos opcionais
- `examples/presentation-complete-v2.4.2.html`
- `examples/presentation-narrative-v2.4.2.html`
- `examples/presentation-operational-v2.4.2.html`
- `examples/artifact-recompiled-v2.4.3.html`: artefatos com diagramas Mermaid.

## 4. Importação/gerenciamento — teste técnico separado
Em computador com Python, Node e dependências de `requirements.txt`, extraia o kit e execute na raiz:

```bash
python -m pip install -r requirements.txt
python library/build.py
python library/serve.py
```

Abra `http://127.0.0.1:8765`. O serviço e a biblioteca usam a versão funcional 2.5.1; o kit de aceitação é 2.5.3. Importe `library/samples/commercial.journey.json`; teste duplicata, edição, revisão, retomada e exclusão com `tests/test_stability_v251.py`. Para persistência definitiva, repita o teste após fechar e reabrir completamente o navegador na mesma origem. O modo de testes controlado não substitui este teste. A skill em `dist/skill.zip` está pronta para instalação manual; não foi instalada nem exercitada em uma nova conversa. O autor canônico está em `authoring/README.md`.

## 5. Gates antes do aceite técnico de implementação
- IndexedDB/localStorage nativos após reload e reinício completo do navegador (bloqueio HTTP no ambiente anterior).
- Compilação lenta de pacote legado com Mermaid (`test_old_package`).
- Reprodução contínua integral das duas jornadas longas e qualidade de áudio em dispositivos físicos.
- Instalar e testar a skill numa conversa separada, da autoria ao pacote e importação; a compilação autocontida e API real já foram testadas.
- Não confundir prévia HTML/QA controlado com teste de produção.

## 6. Fora do escopo
Voice System (PoC separada), capacitação, prática guiada e Learning Analytics, administração avançada. Aprendizagem e prática ficam em 3.x; voz sem versão definida. A implementação de produção será realizada no Codex após o aceite funcional e a preparação do handoff.
