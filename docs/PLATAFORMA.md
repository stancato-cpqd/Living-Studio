# Living Studio

O Living Studio é uma plataforma web para consultar processos de trabalho e entender como eles podem ser aplicados na prática. Reúne a documentação formal dos processos e jornadas interativas que mostram, em situações simuladas, como uma equipe atua, toma decisões e produz artefatos ao longo do trabalho.

Equipes de execução podem usá-la para consultar responsabilidades, entradas e resultados de uma atividade. Pessoas em integração ou treinamento podem acompanhar um caso do início ao fim. Quem mantém o processo pode consultar versões publicadas, comparar mudanças e usar as jornadas para ilustrar recortes específicos.

## Process Studio

O Process Studio apresenta a definição formal de um processo como um playbook navegável. O mapa interativo permite explorar macroatividades e atividades, consultar quando se aplicam, identificar quem executa, revisa ou decide e entender quais artefatos são usados ou produzidos. A busca, o glossário e as fichas de papéis, artefatos e habilitadores ajudam a localizar orientações no contexto do trabalho.

**Desenvolver Software** é o processo publicado no repositório. A plataforma oferece acesso à versão vigente, ao histórico e à comparação entre versões. Cada revisão publicada tem sua própria documentação, com leitura no site e exportações em Markdown e BPMN. Guias e técnicas podem ser consultados nas atividades às quais se aplicam, quando disponíveis na revisão. [Documentação do Process Studio](../tools/process_studio/README.md) · [Registro de versões](../process-content/releases.json)

## Journey Studio

O Journey Studio reúne um catálogo e um player de jornadas. Cada jornada apresenta um caso roteirizado em capítulos e cenas, com personagens, diálogos e, conforme o cenário, narração em texto, documentos e movimentações em um quadro Jira simulado. A pessoa pode acompanhar a história em sequência ou navegar até o trecho que deseja rever. [Catálogo e publicação de jornadas](../journeys/README.md)

## Como processos e jornadas se conectam

Uma jornada pode indicar qual versão do processo está ilustrando e vincular cenas a atividades e artefatos dessa revisão. Em uma cena vinculada, a pessoa pode abrir o contexto formal. A partir da atividade, pode voltar ao trecho correspondente da jornada. O vínculo guarda a versão exata para que o exemplo continue apontando para a revisão que lhe deu origem.

Por exemplo, ao acompanhar uma cena em que a equipe elabora um Design Doc, a pessoa pode abrir a atividade relacionada para consultar as responsabilidades e operações previstas no processo e depois retomar a cena. Nos cenários com rastreabilidade detalhada, o player também mostra os eventos simulados de cada instância de artefato à medida que a reprodução avança. [Vínculos entre cenas e processos](../journeys/README.md#vínculos-entre-cenas-e-processos) · [Contrato de jornadas orientadas pelo processo](../contracts/PROCESS_DRIVEN_JOURNEYS.md)

## Autoria e publicação

O repositório versiona as definições formais em JSON, os pacotes declarativos de jornadas, os contratos e a biblioteca visual. A autoria assistida por agentes é organizada por seis skills candidatas, da definição do caso à preparação do pacote, passando por roteiro, workflow, personagens e cenas. A preparação editorial, a validação do pacote e o aceite da experiência no player são etapas distintas. [Guia das skills](../skills/README.md)

Um build estático integra os dois módulos, que compartilham o design system e os temas claro e escuro. O build seleciona o compilador compatível com o contrato de cada jornada e usa o registro de processos para determinar quais revisões entram no site. Quando o deploy está habilitado, o GitHub Pages recebe o mesmo artefato aprovado nas verificações da CI. [Arquitetura da plataforma](ADR-003-PLATAFORMA.md) · [Política de CI e publicação](CI.md)
