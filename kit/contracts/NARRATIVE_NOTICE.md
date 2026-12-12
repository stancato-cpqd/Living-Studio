# Narrative Notice — contrato v1.6

Avisos são metadados opcionais em `scenario.notices`, não eventos de negócio nem atividades do processo. O schema canônico é `scenario.schema.json`; o exemplo é `scenarios/antifraude.notice.demo.json`.

```json
{"id":"NOTICE-ROLES","beforeBeat":"B-001","variant":"context","icon":"users","title":"Papéis, não necessariamente pessoas","text":"Os personagens representam papéis e competências.","duration":"auto","requireAcknowledgement":true,"cta":"Iniciar jornada"}
```

Campos obrigatórios: `id`, `beforeBeat`, `variant`, `title`, `text`. IDs únicos, sem colisão com IDs dos beats; referência deve existir. Variantes: `context`, `orientation`, `concept`, `attention`, `reflection`. Opcionais: `detail`, `label`, `icon` (users/info/compass/lightbulb/alert/flag), `duration` (auto ou 1500–60000 ms), `requireAcknowledgement`, `cta`. O schema controla tamanhos e rejeita campos desconhecidos. Duração automática usa comprimento de título, texto e detalhe a 16 caracteres/s, com margem de 1800 ms, limitada a 5–60 s.

O aviso entra antes da fala indicada e, quando aplicável, antes da abertura do capítulo. Mantém o cursor de negócio do beat anterior (zero na abertura); não altera métricas, eventos, tickets ou capítulo ativo. A interface usa texto seguro, fundo difuso, cartão acrílico e destaque de timeline. Não requer novos assets. A confirmação pausa a reprodução automática, inclusive ao avançar manualmente para o quadro durante playback; CTA avança e retoma se estava reproduzindo. Navegação manual/seek continua disponível: não é confirmação persistida ou mecanismo de compliance. O usuário pode revisitar o aviso. Em mobile, o palco tem largura limitada ao container e altura de 440 px; textos mais longos podem exigir rolagem interna.

## Compilar

```sh
python runtime/build.py --scenario scenarios/antifraude.notice.demo.json --workflow workflows/cpqd.json --out examples/narrative-notice.html
python runtime/build.py --scenario scenarios/antifraude.ownership.demo.json --workflow workflows/cpqd.json --out examples/simulation-lab.html
python tests/test_notice.py
python tests/test_notice_final.py
python tests/test_notice_mobile.py
```

O simulador base conserva 38 quadros sem avisos; o exemplo de 40 quadros tem os mesmos 118 eventos. Não é conteúdo homologado. Loader dinâmico do produto e aceite visual integrado continuam pendentes. Não inclui lessons, Idea Inbox nem ramificação de decisões.
