from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timezone
from uuid import uuid4
from storage import create_storage
from disaster_recovery import DisasterRecovery

app=Flask(__name__); CORS(app)
storage=create_storage(); dr=DisasterRecovery(storage)

def error(message, code=400): return jsonify({'error':message}),code

def ensure_primary():
    if not dr.primary_available: raise RuntimeError('Primary storage is unavailable. Record operations are blocked until recovery.')

@app.get('/api/health')
def health(): return jsonify({'ok':True,'storage_mode':storage.mode})
@app.get('/api/records')
def get_records():
    if not dr.primary_available: return error('Primary storage is unavailable.',503)
    return jsonify(storage.get_primary())
@app.post('/api/records')
def create_record():
    try:
        ensure_primary(); data=request.get_json(silent=True) or {}; name=str(data.get('name','')).strip(); description=str(data.get('description','')).strip(); category=str(data.get('category','General')).strip()
        if not name: return error('Record name is required.')
        if len(name)>120 or len(description)>1000 or len(category)>60: return error('Input exceeds allowed length.')
        records=storage.get_primary(); record={'id':f'REC-{uuid4().hex[:8].upper()}','name':name,'description':description,'category':category or 'General','created_at':datetime.now(timezone.utc).isoformat()}
        records.append(record); storage.put_primary(records); dr.log(f'Record created: {record["id"]}'); return jsonify(record),201
    except RuntimeError as e: return error(str(e),503)
@app.delete('/api/records/<record_id>')
def delete_record(record_id):
    try:
        ensure_primary(); records=storage.get_primary(); updated=[r for r in records if r['id']!=record_id]
        if len(updated)==len(records): return error('Record not found.',404)
        storage.put_primary(updated); dr.log(f'Record deleted: {record_id}'); return jsonify({'deleted':record_id,'remaining':len(updated)})
    except RuntimeError as e: return error(str(e),503)
@app.post('/api/backup')
def backup():
    try: snap=dr.create_backup(); return jsonify({'message':'Backup created','created_at':snap['created_at'],'record_count':snap['record_count']})
    except RuntimeError as e: return error(str(e),503)
@app.get('/api/backup')
def get_backup():
    snap=storage.get_backup()
    return jsonify({'available':bool(snap),'created_at':snap.get('created_at') if snap else None,'record_count':len(snap.get('records',[])) if snap else 0,'history':dr.history,'records':snap.get('records',[]) if snap else []})
@app.post('/api/failure')
def failure():
    try: return jsonify(dr.simulate_failure())
    except RuntimeError as e: return error(str(e),409)
@app.post('/api/restore')
def restore():
    try: return jsonify(dr.restore())
    except RuntimeError as e: return error(str(e),400)
@app.post('/api/reset')
def reset():
    storage.reset(); dr.primary_available=True; dr.backup_meta=None; dr.history=[]; dr.last_recovery_ms=None; dr.last_missing=[]; dr.pre_failure_count=None; dr.last_recovered_count=None; dr.logs=[]; dr.log('System reset'); return jsonify({'message':'System reset completed'})
@app.get('/api/status')
def status():
    primary_count=len(storage.get_primary()) if dr.primary_available else 0; backup=storage.get_backup()
    return jsonify({'primary':{'name':'Primary Storage','available':dr.primary_available,'status':'Available' if dr.primary_available else 'Failed','record_count':primary_count},'backup':{'name':'Backup Storage','available':bool(backup),'status':'Available' if backup else 'No backup','record_count':len(backup.get('records',[])) if backup else 0,'last_backup':backup.get('created_at') if backup else None},'storage_mode':storage.mode,'last_recovery_ms':dr.last_recovery_ms})
@app.get('/api/analytics')
def analytics():
    backup=storage.get_backup(); current=len(storage.get_primary()) if dr.primary_available else 0
    return jsonify({'records_before_failure':dr.pre_failure_count,'records_after_recovery':dr.last_recovered_count,'current_records':current,'missing_records':len(dr.last_missing),'missing_record_details':dr.last_missing,'recovery_time_ms':dr.last_recovery_ms,'backup_history':dr.history,'system_logs':dr.logs})
@app.get('/api/logs')
def logs(): return jsonify(dr.logs)
@app.errorhandler(404)
def not_found(_): return error('API route not found.',404)
if __name__=='__main__': app.run(host='0.0.0.0',port=5000,debug=True)
