Multi-Tenant User Directory
A B2B SaaS platform demonstrating multi-tenant database architecture with
application-level sharding, primary-replica replication via WAL streaming,
and Redis-based session and profile caching.
---
Project Structure
```
multitenant\_directory/
├── config/
│   ├── \_\_init\_\_.py
│   └── database.py             # connection config — primary, replica, shard mapping
├── sharding/
│   ├── \_\_init\_\_.py
│   └── shard\_router.py         # routes tenant queries to correct shard
├── replication/
│   ├── \_\_init\_\_.py
│   └── db\_router.py            # routes writes to primary, reads to replica
├── services/
│   ├── \_\_init\_\_.py
│   ├── billing\_service.py      # ACID billing transaction demo
│   ├── analytics\_service.py    # read replica analytics report demo
│   ├── session\_service.py      # Redis session management
│   └── profile\_service.py      # Redis profile cache management
├── __pg/
│   ├── pg_master/
|   |   ├── pg_hba.conf         # PSQL WAL configuration file for the replica db (for reference, should be created locally)
|   |   └── postgresql.conf     # PSQL WAL configuration file for the replica db (for reference, should be created locally)
|   ├── pg_replica/
|   |   └── postgresql.conf     # PSQL WAL configuration file for the replica db (for reference, should be created locally)
│   └── profile\_service.py     # Redis profile cache management
├── schema.sql                  # PostgreSQL schema — all 4 tables, ENUMs, indexes
└── main.py                     # end-to-end demo runner
```
---
Prerequisites
Tool	Version	Download
Python	3.11+	https://python.org
PostgreSQL	18+	https://postgresql.org
Redis (Windows)	5+	https://github.com/tporadowski/redis/releases
---
Installation
1. Install Python dependencies
```bash
pip install psycopg2-binary redis
```
2. Install and verify Redis
After installing Redis, verify it is running:
```bash
redis-cli ping
```
Expected output: `PONG`
---
Database Setup
Step 1 — Initialize the master PostgreSQL server
```bash
mkdir C:\\pg\_master
mkdir C:\\pg\_replica
initdb -D C:\\pg\_master --encoding=UTF8 --username=postgres
```
Step 2 — Configure the master
Open `C:\\pg\_master\\postgresql.conf` and set:
```
listen\_addresses = 'localhost'
port = 5432
wal\_level = replica
max\_wal\_senders = 10
wal\_keep\_size = 64
```
Open `C:\\pg\_master\\pg\_hba.conf` and add at the bottom:
```
host replication replicator 127.0.0.1/32 md5
```
Step 3 — Start the master
```bash
pg\_ctl -D C:\\pg\_master start
```
Step 4 — Create replication user and shard databases
```bash
psql -p 5432 -U postgres
```
Then run:
```sql
CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD 'repl123';
CREATE DATABASE multitenant\_shard\_0;
CREATE DATABASE multitenant\_shard\_1;
CREATE DATABASE multitenant\_shard\_2;
```
Step 5 — Run schema.sql in each shard database
```sql
\\c multitenant\_shard\_0
-- paste contents of schema.sql and run

\\c multitenant\_shard\_1
-- paste contents of schema.sql and run

\\c multitenant\_shard\_2
-- paste contents of schema.sql and run
```
Step 6 — Create the replica using pg_basebackup
```bash
pg\_basebackup -D C:\\pg\_replica -h localhost -p 5432 -U replicator -Fp -Xs -P -R
```
Enter password `repl123` when prompted.
Step 7 — Configure the replica port
Open `C:\\pg\_replica\\postgresql.conf` and change:
```
port = 5433
```
Step 8 — Start the replica
```bash
pg\_ctl -D C:\\pg\_replica start
```
You should see:
```
started streaming WAL from primary at 0/... on timeline 1
```
This confirms WAL streaming replication is active.
---
Configuration
Open `config/database.py` and set your PostgreSQL password:
```python
DB\_PASSWORD = "YOUR\_PASSWORD"   # replace with your postgres password
```
---
Running the Demo
```bash
cd C:\\path\\to\\multitenant\_directory
py main.py
```
