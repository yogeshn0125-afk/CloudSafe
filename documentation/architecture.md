# CloudSafe Architecture

```mermaid
flowchart LR
  U[User] --> UI[React Dashboard]
  UI -->|REST / JSON| API[Flask API]
  API --> DR[Disaster Recovery Controller]
  DR --> PS[Primary Storage Adapter]
  DR --> BS[Backup Storage Adapter]
  PS --> LOCAL1[(primary.json)]
  BS --> LOCAL2[(backup.json)]
  PS -. optional Boto3 .-> S3P[(Floci S3: primary-storage)]
  BS -. optional Boto3 .-> S3B[(Floci S3: backup-storage)]
  API --> LOG[Event log + analytics]
```

## Request and data flow
1. React calls Flask endpoints through `src/services/api.js`.
2. Flask validates input and asks the storage adapter for primary records.
3. Backup captures a timestamped snapshot with the full record array.
4. Failure changes the controller availability state; API read/write routes reject primary operations.
5. Restore loads the latest snapshot, compares the current primary record IDs to backup IDs, records post-backup records as missing, writes the snapshot, and measures the operation using a monotonic performance clock.

## Core components
- `backend/storage.py`: `LocalStorage` and `S3Storage` implement the same interface. `create_storage()` selects the adapter from environment configuration.
- `backend/disaster_recovery.py`: backup, failure, restore, analytics inputs and event logs.
- `backend/app.py`: REST routes, validation, HTTP status codes and CORS.
- `frontend/src/App.jsx`: dashboard, storage views, record form, recovery actions and confirmation dialogs.
- `frontend/src/services/api.js`: central API client.

## State model
- Primary availability: available / failed.
- Backup: latest snapshot or none.
- Recovery: recovered count, missing record details and measured duration.
- Local JSON is a lab simulation; optional S3 mode expects a running S3-compatible Floci endpoint.
