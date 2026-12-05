import sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ['CLOUDSAFE_DATA_DIR']=str(Path(__file__).resolve().parents[1]/'test-data-api')
import app as api

def setup_function(): api.reset()
def test_crud_and_failed_write():
    c=api.app.test_client()
    for i in range(5): assert c.post('/api/records',json={'name':f'Record {i+1}'}).status_code==201
    assert len(c.get('/api/records').json)==5
    assert c.post('/api/backup').json['record_count']==5
    for i in range(3): assert c.post('/api/records',json={'name':f'Late {i+1}'}).status_code==201
    assert c.post('/api/failure').status_code==200
    assert c.post('/api/records',json={'name':'Blocked'}).status_code==503
    result=c.post('/api/restore').json
    assert result['recovered_records']==5 and result['missing_records']==3
    assert len(c.get('/api/records').json)==5

def test_validation_and_missing_backup():
    c=api.app.test_client()
    assert c.post('/api/records',json={'name':' '}).status_code==400
    assert c.post('/api/restore').status_code==400
