# Testes de referência

Use `python tools/run_gate.py baseline` para as suítes selecionadas e `python tools/run_gate.py browser`, `native`, `legacy`, `controlled` ou `playback` para gates específicos. Não executar `pytest` indiscriminadamente: vários scripts antigos executam navegador em importação e alguns regeneram fixtures. `test_contract.py::test_baselines` verifica ZIPs históricos que foram separados do kit ativo; execute no pacote 2.5.3 completo, não no handoff. A exclusão é de escopo, não uma aprovação desse teste. `test_old_package` roda em gate legacy separado devido à compilação Mermaid lenta. Os demais arquivos de fixture legada foram preservados apenas para testes. Os scripts de browser que escrevem capturas/HTMLs devem rodar em cópia descartável. Nunca sobrescrever referências congeladas.

## Experience Protection v2.5.5
`python tools/run_gate.py experience` executa os novos gates de referência em diretórios novos. Para implementação candidata, seguir docs/EXPERIENCE_LOCK.md; preservar os goldens e emitir relatório em pasta separada.
