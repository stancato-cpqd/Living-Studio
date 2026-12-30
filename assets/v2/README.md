# Biblioteca visual v2

Use `assets/v2/asset-manifest.json` como catálogo de referência na autoria de novas cenas. A pasta de personagens contém 14 IDs e dois arquivos canônicos por ID: `avatar.webp` para identificação do falante e `full-body.webp` para referência de corpo inteiro. O catálogo é autocontido, com os mesmos ambientes e catálogos complementares da v1.

```sh
python skills/soft-glass-journey-author/scripts/prepare_scene_generation.py jornada.json plano.json --catalog assets/v2/asset-manifest.json
```

A v2 é o padrão de autoria no repositório e fornece as imagens do elenco no site. O site aplica os avatares e corpos inteiros após a compilação. O [compilador versionado](../../engine/README.md) mantém a base v1 verificada, e as cenas completas já geradas continuam associadas aos mesmos arquivos.

## Referências entre módulos

Compartilhe a referência pelo ID do personagem e pela versão da biblioteca. Um papel de processo tem ID próprio. Uma associação com personagem expressa uma escolha de representação visual. Participantes são definidos no contexto de cada jornada. Use os arquivos resolvidos pelo manifesto e preserve a biblioteca selecionada pelo contrato da jornada.

## Arquiteto

O conjunto v1 mostra cachos fechados e camisa com crachá. A nova referência segue o Arquiteto que o usuário indicou na imagem de cena: cabelo castanho ondulado, óculos azul-escuros, barba curta, blazer azul índigo e camiseta lilás. Calça grafite e tênis brancos completam o corpo inteiro. O enquadramento do avatar e o acabamento 3D seguem as referências do restante do elenco. A ficha visual v2 está pendente de aceite.

As duas imagens foram produzidas com a ferramenta integrada de geração de imagens:

- Corpo inteiro: usar a imagem indicada pelo usuário como referência de identidade e o corpo inteiro da Líder de Produto como referência de acabamento 3D. Mostrar o Arquiteto de pé em ângulo 3/4, com expressão amigável e fundo transparente.
- Avatar: usar o novo corpo inteiro como referência de identidade e o avatar da Líder de Produto como guia de enquadramento. Mostrar rosto e ombros com margem para a máscara circular do player e fundo transparente.

Trabalho relacionado às issues [#28](https://github.com/stancato-cpqd/Living-Studio/issues/28) e [#29](https://github.com/stancato-cpqd/Living-Studio/issues/29).


## Papéis do Process Studio (Desenvolver Software — revisão vigente)

O [mapa versionado](../../process-content/26.12.22/role-map.json) associa os IDs de papel aos IDs do manifesto. O Process Studio usa os avatares desse catálogo; Desenvolvedor oferece Front-end e Back-end. Revisor Técnico usa Arquiteto, Release usa DevOps (QA apoia a validação) e Implantação usa SRE como representação individual da interface externa. A associação é visual, não altera responsabilidade formal nem transforma a jornada em norma. A IA permanece personagem disponível fora dos papéis formais. Para outros processos/versões, não inferir associações.

O Especialista em Segurança (`security-specialist`) e SRE (`sre`) tiveram avatar e corpo inteiro aprovados em 18/12/2026. As fichas em cada pasta registram origens, hashes e decisões. A biblioteca v1 e os snapshots autocontidos das skills continuam congelados. No site, a presença explícita de um novo ID no cenário seleciona a inclusão desses assets na cópia temporária do compilador; as jornadas antigas preservam seus assets e contratos. Novas cenas precisam de imagens e âncoras próprias ou balões destacados compatíveis; o cadastro não cria cenas.

## Jataí

`jatai-bee` representa visualmente o habilitador Jataí, não um papel formal. O corpo inteiro preserva a referência aprovada; o avatar é derivado da mesma identidade. A ficha registra as vistas frontal (repouso/atenção) e lateral (voo) como referências estáticas. O Process Studio usa essas imagens e o personagem `ai-agent` numa camada de apresentação animada, independente dos contratos de jornada e dos mapas de papéis. Os percursos são derivados das relações do habilitador em cada revisão; BMAD continua sendo um método de IA-assisted, não um papel nem um habilitador adicional.
