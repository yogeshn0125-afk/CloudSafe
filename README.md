# CloudSafe — Cloud Disaster Recovery Prototype

A full-stack B.Tech Cloud Computing practical prototype demonstrating primary storage, snapshot backups, primary failure, restore, data-loss accounting and measured recovery duration.

## Stack
- React + Vite, Recharts, Lucide icons
- Python Flask REST API
- Modular storage adapter: local JSON simulation by default; optional Boto3 S3-compatible adapter for Floci
- pytest API and recovery tests

> **Important:** Default mode is a local storage simulation, not production AWS. Floci is not bundled or started automatically. No production AWS account is contacted. The S3 adapter uses dummy credentials and a configurable local endpoint.

## Requirements
- Python 3.10+
- Node.js 18+
- npm

## Run locally

Terminal 1 — backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Backend: http://localhost:5000. Health check: http://localhost:5000/api/health.

Terminal 2 — frontend:
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in terminal (normally http://localhost:5173).

## Optional Floci / S3-compatible mode
1. Start a local S3-compatible emulator that exposes an S3 API endpoint. Floci deployments differ; use the endpoint and port from your Floci setup.
2. Install backend requirements (includes boto3).
3. Set environment variables before starting Flask:
```bash
# macOS/Linux
export CLOUDSAFE_STORAGE=s3
export S3_ENDPOINT_URL=http://localhost:4566
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
python app.py
```
```powershell
# Windows PowerShell
$env:CLOUDSAFE_STORAGE='s3'
$env:S3_ENDPOINT_URL='http://localhost:4566'
$env:AWS_ACCESS_KEY_ID='test'
$env:AWS_SECRET_ACCESS_KEY='test'
$env:AWS_DEFAULT_REGION='us-east-1'
python app.py
```
The adapter creates `primary-storage` and `backup-storage` buckets and uses `records.json` and `latest-backup.json` objects. If emulator configuration fails, startup fails clearly; switch to `CLOUDSAFE_STORAGE=local` for the labelled local simulation. The exact Floci image/launch command depends on the Floci distribution used in your lab, so no unsupported command is assumed.

## Disaster recovery demonstration
1. Add five records.
2. Create Backup; verify five records in Backup Management.
3. Add three more records.
4. Open Disaster Recovery and simulate failure.
5. Attempting to add a record is blocked by the API with HTTP 503.
6. Restore from Backup. The application replaces primary records with the saved snapshot, calculates the three post-backup records that were lost, and measures elapsed restore duration with `time.perf_counter()`.
7. Open Analytics and System Logs to inspect results.

Expected demonstration values: 5 at backup, 8 at failure, 5 recovered, 3 missing. Recovery milliseconds are measured and will vary by machine/storage backend.

## API reference
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API health and storage mode |
| GET | `/api/records` | List primary records (503 during failure) |
| POST | `/api/records` | Create `{name, description, category}` |
| DELETE | `/api/records/<id>` | Delete a primary record |
| POST | `/api/backup` | Snapshot current primary records |
| GET | `/api/backup` | Latest backup contents and in-memory history |
| POST | `/api/failure` | Mark primary unavailable |
| POST | `/api/restore` | Restore latest snapshot and report loss/time |
| POST | `/api/reset` | Clear records, backup and session statistics |
| GET | `/api/status` | Storage health and counts |
| GET | `/api/analytics` | Recovery and backup statistics |
| GET | `/api/logs` | System operation log |

## Tests
From the project root:
```bash
pip install -r backend/requirements.txt
pytest -q
```
Tests use isolated data directories and verify CRUD validation, backup snapshot, 5 → 8 → 5 recovery, three missing records and blocked writes during failure. See `documentation/test_results.md` for recorded execution.

## Project structure
```text
cloudsafe/
├── backend/                 # Flask API and storage/recovery logic
├── frontend/                # React dashboard
│   └── src/{components,pages,services}/
├── tests/                   # API and recovery tests
├── documentation/           # Architecture and test evidence
├── screenshots/             # Capture evidence after running locally
├── data/                    # Local JSON storage (created/used at runtime)
└── README.md
```

## Design notes / limitations
- Primary and backup are logically separated; local mode stores them in separate JSON files. The S3 adapter uses separate buckets.
- Failure is an application-level availability flag. It does not physically power off an emulator or destroy the local primary file; this makes the failure scenario repeatable and safe for a student demo.
- In local mode the failed primary file remains readable internally for loss accounting, while API record access is blocked. The restore writes only the backed-up snapshot to primary storage.
- Backup history and event logs are in-memory for this prototype; latest backup and primary records persist in storage. Restarting Flask clears session analytics/history.
- Recovery time measures the restore operation (read snapshot, compare IDs, write restored records, mark available), not human click latency or infrastructure boot time.
