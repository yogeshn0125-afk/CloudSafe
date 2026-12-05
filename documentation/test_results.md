# CloudSafe Test Results

Environment: Python 3.13.5, Node.js 22.16.0, npm 10.9.2. Network access to package registries was unavailable during this build.

| Test | Expected | Actual | Status |
|---|---|---|---|
| Core normal operation | 5 records saved and read | 5 records saved and read in local storage adapter | PASS |
| Backup creation | Snapshot contains 5 records | Snapshot stored with 5 records | PASS |
| Failure simulation | Primary marked unavailable | Controller marked primary unavailable with 8 records at failure | PASS |
| Disaster recovery | 5 recovered, 3 missing | 5 restored; 3 post-backup records identified as missing | PASS |
| Recovery timing | Real elapsed time | `perf_counter()` measured 0.23 ms in this execution (varies by run) | PASS |
| Python syntax | All backend/test files compile | `py_compile` completed without errors | PASS |
| Flask API tests | CRUD, validation, HTTP 503 and restore routes | Not executable: Flask and flask-cors are absent, and pip could not reach package index | BLOCKED |
| React build | Vite production build | Not executable: npm install timed out because package registry was unreachable | BLOCKED |
| Browser screenshots | Dashboard, failure and recovery captures | Not captured: frontend dependencies could not be installed/launched in this environment | BLOCKED |

## Core recovery execution

The storage/recovery integration was executed directly against the local JSON adapter:
- Created five initial records.
- Created a backup containing five records.
- Added three more records.
- Simulated primary failure with eight records present.
- Restored the five-record snapshot.
- Identified all three post-backup records as missing.
- Verified that primary storage contained exactly five records after restore.

The reported recovery duration is measured, not a fixed demonstration value. Full API and UI verification should be rerun after installing dependencies on a machine with package registry access.
