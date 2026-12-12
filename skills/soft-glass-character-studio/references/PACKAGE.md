# Pacote de personagem — proposta de entrega ao Codex

Não é um Journey Package nem formato aceito pelo importador atual. Cada pacote **com imagens** contém `character.json`, `identity.md`, `qa.md`, `images/` e, quando produzida, folha de contato. Preservar original e revisões; arquivo de imagem ausente não é estado suportado. Não incluir URLs, scripts de execução, fontes ou arquivos não necessários no pacote de assets. Uma proposta somente textual entrega ficha/QA e handoff editorial separado, sem `character.json` e sem alegar que passou na validação de imagens.

Manifesto mínimo (exemplo fictício, caminho só válido se arquivo existir):
```json
{
  "format": "soft-glass.character-draft/1",
  "id": "sales-consultant",
  "revision": 1,
  "role": "Consultor comercial",
  "assets": [
    {"kind":"avatar", "file":"images/avatar.png", "expression":"neutral", "pose":null, "framing":"close", "view":"front", "anchor": [0.5, 0.9], "status":"candidate"},
    {"kind":"body", "file":"images/full-body.png", "expression":"neutral", "pose":"neutral", "framing":"full-body", "view":"three-quarter", "anchor": [0.5, 0.97], "status":"candidate"}
  ]
}
```
`kind`: avatar, body, expression, pose, combined. `expression`/`pose`: ID do estado que realmente aparece, ou null se não aplicável. `framing`: close, half-body, medium-open, full-body, wide. `view`: front, three-quarter, side. `anchor`: coordenadas normalizadas relativas à imagem (0..1), não coordenadas do palco; para corpo inteiro, apoio no chão/pé; para avatar, referência visual consistente. `status`: somente `candidate` no manifesto de rascunho. Aceite humano fica em evidência separada e cadastro no registro confiável só após verificação real; editar o manifesto não aprova um asset. Usar somente nomes locais sob images/, PNG ou WebP, alpha real, até 5 MiB e 16 milhões de pixels por imagem. Evitar recorte justo; QA humano verifica margem e consistência de âncora.

O script `scripts/check_package.py` lê `character.json`, valida estrutura e decodifica arquivos; retorna hashes, dimensões e erros. Não converte arquivos nem aprova aparência. Registrar catálogo instalado separado após cadastro efetivo no Codex; IDs propostos só passam a ser usados na Journey Author depois da sincronização do registro e compilador.
