from datetime import datetime, timezone
from time import perf_counter

class DisasterRecovery:
    def __init__(self, storage):
        self.storage=storage; self.primary_available=True; self.backup_meta=None; self.history=[]; self.logs=[]
        self.last_recovery_ms=None; self.last_missing=[]; self.pre_failure_count=None; self.last_recovered_count=None
    def log(self, message, level='INFO'):
        self.logs.insert(0, {'time':datetime.now(timezone.utc).isoformat(), 'level':level, 'message':message})
        self.logs=self.logs[:200]
    def create_backup(self):
        if not self.primary_available: raise RuntimeError('Primary storage is unavailable. Restore it before creating a backup.')
        records=self.storage.get_primary(); stamp=datetime.now(timezone.utc).isoformat()
        snapshot={'created_at':stamp,'records':records,'record_count':len(records)}
        self.storage.put_backup(snapshot); self.backup_meta={'created_at':stamp,'record_count':len(records)}
        self.history.insert(0, {'created_at':stamp,'record_count':len(records),'status':'completed'}); self.log(f'Backup completed: {len(records)} records')
        return snapshot
    def simulate_failure(self):
        if not self.primary_available: raise RuntimeError('Primary storage is already failed.')
        self.pre_failure_count=len(self.storage.get_primary()); self.primary_available=False
        self.log('Primary storage failure simulated','ERROR')
        return {'primary_available':False,'records_at_failure':self.pre_failure_count}
    def restore(self):
        snapshot=self.storage.get_backup()
        if not snapshot: raise RuntimeError('No backup is available. Create a backup before restoring.')
        start=perf_counter(); backup_records=snapshot.get('records',[])
        # Compare current durable contents to backup; records created since backup are data loss.
        current=self.storage.get_primary(); backup_ids={r['id'] for r in backup_records}
        missing=[r for r in current if r.get('id') not in backup_ids]
        self.storage.put_primary(backup_records); self.primary_available=True
        elapsed=(perf_counter()-start)*1000
        self.last_recovery_ms=round(elapsed,3); self.last_missing=missing
        self.last_recovered_count=len(backup_records); self.log(f'Restore completed: {len(backup_records)} records; {len(missing)} post-backup records lost')
        return {'recovered_records':len(backup_records),'missing_records':len(missing),'missing_record_details':missing,'recovery_time_ms':self.last_recovery_ms,'restored_from':snapshot.get('created_at')}
