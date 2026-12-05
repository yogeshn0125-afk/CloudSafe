"""Storage adapters for CloudSafe. Local JSON is the default; S3/Floci is optional."""
import json, os
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv('CLOUDSAFE_DATA_DIR', ROOT / 'data'))
DATA_DIR.mkdir(parents=True, exist_ok=True)

class LocalStorage:
    mode = 'LOCAL SIMULATION'
    def __init__(self):
        self.primary_file = DATA_DIR / 'primary.json'
        self.backup_file = DATA_DIR / 'backup.json'
        self.primary_file.touch(exist_ok=True)
        if self.primary_file.stat().st_size == 0: self._write(self.primary_file, [])
    def _read(self, path, default):
        try:
            with open(path, encoding='utf-8') as f: return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError): return default
    def _write(self, path, value):
        tmp = path.with_suffix(path.suffix + '.tmp')
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(value, f, indent=2)
        tmp.replace(path)
    def get_primary(self): return self._read(self.primary_file, [])
    def put_primary(self, records): self._write(self.primary_file, records)
    def put_backup(self, snapshot): self._write(self.backup_file, snapshot)
    def get_backup(self): return self._read(self.backup_file, None)
    def reset(self):
        self.put_primary([])
        try: self.backup_file.unlink()
        except FileNotFoundError: pass

class S3Storage:
    """S3-compatible adapter. Configure CLOUDSAFE_STORAGE=s3 and a Floci endpoint."""
    mode = 'FLOCI / S3 EMULATOR'
    def __init__(self):
        import boto3
        from botocore.config import Config
        self.s3 = boto3.client('s3', endpoint_url=os.getenv('S3_ENDPOINT_URL','http://localhost:4566'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID','test'), aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY','test'),
            region_name=os.getenv('AWS_DEFAULT_REGION','us-east-1'), config=Config(s3={'addressing_style':'path'}))
        self.primary_bucket=os.getenv('PRIMARY_BUCKET','primary-storage'); self.backup_bucket=os.getenv('BACKUP_BUCKET','backup-storage')
        for bucket in (self.primary_bucket,self.backup_bucket):
            try: self.s3.create_bucket(Bucket=bucket)
            except Exception as exc:
                if 'BucketAlready' not in str(exc) and 'BucketExists' not in str(exc): raise
    def _get(self,bucket,key,default):
        try: return json.loads(self.s3.get_object(Bucket=bucket,Key=key)['Body'].read())
        except Exception: return default
    def _put(self,bucket,key,value): self.s3.put_object(Bucket=bucket,Key=key,Body=json.dumps(value).encode(),ContentType='application/json')
    def get_primary(self): return self._get(self.primary_bucket,'records.json',[])
    def put_primary(self,records): self._put(self.primary_bucket,'records.json',records)
    def put_backup(self,snapshot): self._put(self.backup_bucket,'latest-backup.json',snapshot)
    def get_backup(self): return self._get(self.backup_bucket,'latest-backup.json',None)
    def reset(self):
        self.put_primary([])
        try: self.s3.delete_object(Bucket=self.backup_bucket,Key='latest-backup.json')
        except Exception: pass

def create_storage():
    if os.getenv('CLOUDSAFE_STORAGE','local').lower() == 's3':
        try: return S3Storage()
        except Exception as exc:
            raise RuntimeError(f'S3/Floci storage requested but unavailable: {exc}. Set CLOUDSAFE_STORAGE=local for simulation.')
    return LocalStorage()
