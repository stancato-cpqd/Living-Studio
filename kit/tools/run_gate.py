"""Run curated gates from a disposable copy of the handoff; never hide failures."""
import argparse, subprocess, sys, tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
PY=sys.executable
nodes=['tests/test_'+n+'.cjs' for n in ['engine_regression_v15','workflow','ownership','roadmap','sound']]
contracts=['tests/test_'+n+'.py' for n in ['contract','decoupling','authoring_kit','action_priorities','notice','presentation_v242','metrics_v243','configuration_v241','author_package_v252']]
G={
 'baseline':[['node','--test',*nodes],[PY,'-m','pytest','-q',*contracts,'-k','not test_baselines and not test_old_package']],
 'browser':[[PY,'tests/test_acceptance_v253.py'],[PY,'tests/test_mermaid_browser_v251.py']],
 'controlled':[[PY,'tests/test_stability_v251.py','--controlled']],
 'native':[[PY,'tests/test_stability_v251.py']],
 'legacy':[[PY,'-m','pytest','-q','tests/test_configuration_v241.py::Configuration::test_old_package']],
 'playback':[[PY,'tests/test_playback_v251.py']],
 'golden':[[PY,'tools/check_golden.py']],
 'experience':[[PY,'tools/verify_frozen.py'],[PY,'tools/verify_experience.py'],[PY,'tools/check_experience.py'],[PY,'tools/check_library_visual.py'],[PY,'tools/check_sound_reference.py'],[PY,'tools/check_realtime_motion.py']],
}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('gate',choices=G);a=p.parse_args()
 cmds=G[a.gate]
 if a.gate=='experience':
  evidence=Path(tempfile.mkdtemp(prefix='experience-run-',dir=R/'qa'))
  print('EVIDENCE',evidence,flush=True)
  outputs={'tools/check_experience.py':'player','tools/check_library_visual.py':'library','tools/check_sound_reference.py':'sound','tools/check_realtime_motion.py':'realtime.json'}
  cmds=[cmd+['--out',str(evidence/outputs[cmd[1]])] if len(cmd)>1 and cmd[1] in outputs else cmd for cmd in cmds]
 for cmd in cmds:
  print('RUN',*cmd,flush=True);r=subprocess.run(cmd,cwd=R)
  if r.returncode:sys.exit(r.returncode)
