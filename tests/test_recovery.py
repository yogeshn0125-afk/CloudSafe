import sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ['CLOUDSAFE_DATA_DIR']=str(Path(__file__).resolve().parents[1]/'test-data-recovery')
from storage import create_storage
from disaster_recovery import DisasterRecovery

def test_five_eight_five_recovery():
    s=create_storage(); s.reset(); d=DisasterRecovery(s)
    for i in range(5):
        rows=s.get_primary(); rows.append({'id':str(i),'name':f'R{i}'}); s.put_primary(rows)
    d.create_backup()
    for i in range(5,8):
        rows=s.get_primary(); rows.append({'id':str(i),'name':f'R{i}'}); s.put_primary(rows)
    assert d.simulate_failure()['records_at_failure']==8
    result=d.restore()
    assert result['recovered_records']==5
    assert result['missing_records']==3
    assert result['recovery_time_ms']>=0
