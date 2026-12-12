import copy,sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'runtime'))
import configuration as c

def test_default():assert c.resolve()['metrics'] is None

def test_profile():assert c.resolve({'metrics':'service@1'})['metrics']['cards'][0]['source']=='wip'

def test_unknown():
 with pytest.raises(ValueError):c.resolve({'metrics':'../../unknown'})

@pytest.mark.parametrize('field,value',[('source','eval(1)'),('tone','red;display:none'),('target',0),('precision',3)])
def test_invalid(field,value):
 p=copy.deepcopy(c.resolve({'metrics':'service@1'})['metrics']);p['cards'][0][field]=value
 with pytest.raises(Exception):c.validate('metrics-profile',p)
