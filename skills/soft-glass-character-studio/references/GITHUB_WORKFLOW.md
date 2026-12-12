# Fluxo de autoria visual no ChatGPT e GitHub

## Inventário e seleção
Consultar a main do repositório stancato-cpqd/Living-Studio, AGENTS.md, issues #20, #28 e #29 e o catálogo assets/canonical-catalog.json da skill. O catálogo inicial é referência, não prova de instalação no runtime. Registrar commit consultado, ID do personagem e caminhos das imagens reais. Verificar variantes já existentes antes de propor novas.

## Produção e aprovação
1. Receber pedido direto (ex.: Arquiteto, reação de alívio após revisão de risco). Identificar expressão, pose, enquadramento, orientação e finalidade. Selecionar apenas variantes necessárias.
2. Carregar a referência visual canônica efetivamente na ferramenta de imagem. Não substituir por imagem genérica da internet ou descrição. Se não for possível, interromper geração fiel e comunicar a limitação.
3. Gerar candidatos individuais, comparar com canônico, revisar identidade, anatomia, recorte, alpha, dimensões e âncora. Aplicar PACKAGE.md e check_package.py quando houver arquivos reais.
4. Apresentar candidatos e solicitar aceite explícito por variante. Revisar rejeitados sem mudar os originais. Registrar decisão e data.
5. Somente após aceite e acesso aos bytes reais, preparar branch e PR. Não usar URLs temporárias como assets nem declarar upload sem verificar arquivos.

## Cadastro editorial (estrutura proposta para o piloto)
Usar assets/visual-library/characters/<id>/r<revision>/ no repositório, contendo o pacote validado de imagens, character.json, identity.md, qa.md e evidência separada de aceite. Manter manifesto de rascunho com status candidate conforme schema vigente. A evidência de aceite deve identificar arquivos e SHA-256, referência de origem e revisão, data e decisão. Não sobrescrever revisões; não duplicar imagens canônicas apenas para inventário. Verificar hashes dos arquivos no destino e registrar PR/commit na issue. O catálogo editorial definitivo será tratado na #28; não confundir este diretório proposto com registro executável.

## Reutilização
Scene Studio poderá consultar os assets aprovados como referências para novas imagens integradas. Uso de IDs pelo player exige cadastro executável, versão de contrato quando aplicável e compilação real. Não alterar kit congelado, contratos compartilhados ou jornadas publicadas nesta etapa.

## Sem acesso a ferramentas
Se o conector só aceitar texto, não simular commit binário. Entregar arquivos verificáveis quando possível e registrar a etapa pendente. Nunca considerar uma imagem aprovada ou instalada por existir em uma conversa.
