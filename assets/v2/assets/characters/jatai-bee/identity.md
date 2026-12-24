# Jataí — r1 — identidade visual escolhida em 23/12/2026

- ID: `jatai-bee`; representação do habilitador Jataí. Não é papel formal, agente de IA nem ator responsável pelo processo.
- Origem: primeira opção de abelha robótica apresentada e escolhida pelo usuário em 23/12/2026; PNG RGBA 1312×1199, SHA-256 `befd8e1a55ad1b102a084440cf583c990d56ee5413aedb73701393293a25d35a`.
- Estética: CGI 3D Soft Glass profissional, compatível com `ai-agent`; carcaça dourada, visor grafite com olhos em arco luminosos âmbar, aro inferior prata, abdômen grafite e dourado, antenas escuras com pontas luminosas, emblema hexagonal e asas foscas translúcidas. Sem membros humanos; silhueta flutuante compacta. A ponta do corpo é parte da silhueta robótica, não um ferrão funcional.
- Luz difusa, escala relativa inicial proposta 0,43 como o agente de IA; validar escala em contexto antes de animar.
- O corpo inteiro é a referência escolhida, redimensionada para distribuição WebP lossless e com correção mínima do máximo do canal alfa após redimensionamento; nenhum redesign. O avatar e as duas vistas adicionais foram gerados com a imagem original como referência; são derivados para revisão visual.
- A vista frontal pode servir para atenção/repouso ao abrir a ficha; a lateral é referência para voo. São imagens estáticas, não sprites articulados nem rig. O Process Studio usa as vistas com translação, flutuação e mudança de postura na camada do mapa; não há animação de asas articulada.
- Catálogo v2: apenas avatar e corpo inteiro são entradas executáveis, com `animation: none`. As vistas adicionais são referências usadas pelo mapa para voo e atenção, sem associação automática a papéis formais. A ligação de apresentação com Jataí é declarada no Process Studio. Biblioteca v1 e snapshots históricos preservados.
- QA: comparação visual em fundos claro e escuro e validação de transparência/dimensões; a aprovação humana refere-se à identidade original, as derivações aguardam revisão no PR.

| Arquivo | Dimensões | SHA-256 |
|---|---|---|
| full-body.webp | 800×731 | `bd0020d97d157d14765e83d33c5d39c9392235bc53df9ace44e05cbf2f86fd05` |
| avatar.webp | 512×512 | `6cbaa3d7668f99cd6c2861d56f153157901c35fa011c026c06477cfa876159b5` |
| front.webp | 800×731 | `7f598588c7596d7d2147200e75299fa82f297909c524a4c45d248d04d745f784` |
| flight-side.webp | 800×533 | `316113461290f892c1c30ab1a435d254a8108aaf0da7cdb1f7fdb5dc83718f5e` |

Relacionado a #103.
