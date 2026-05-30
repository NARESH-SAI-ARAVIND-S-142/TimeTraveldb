# TimeTravel.db ⚡

A high-performance temporal query engine built on PostgreSQL event sourcing that enables users to query their database state *as it was* at any point in the past using simple natural language.

---

## 🏗️ Architecture

```
                 ┌──────────────────────────────────────────────┐
                 │               React Frontend                 │
                 │   (Data Grid, Diff View, NL Time Query Bar)  │
                 └───────────────┬──────────────▲───────────────┘
                                 │ HTTP         │ HTTP
                                 │ POST         │ JSON
                                 ▼              │
                 ┌──────────────────────────────┴───────────────┐
                 │               FastAPI Backend                │
                 │    (Endpoints, CORS, Models, Controllers)    │
                 └──────┬───────────────────────▲───────────────┘
                        │                       │ Reconstructs State
                        │ Parse NL Time         │ by replaying log events
                        ▼                       │
                 ┌─────────────┐         ┌──────┴───────────────┐
   User/App Write│   Ollama    │         │  reconstructor.py    │
   ──(Insert/ ───►  (LLaMA3    │         │  (Replays log events)│
   Update/Delete)│  Local LLM) │         └──────▲───────────────┘
         │       └─────────────┘                │ Queries event_log table
         ▼                                      │ filtered <= timestamp
 ┌───────────────┐                       ┌──────┴───────────────┐
 │ tracked table │                       │      event_log       │
 │(users, orders)├──────────────────────►│    (Append-Only)     │
 └───────────────┘  AFTER Trigger fires  └──────────────────────┘
                    & captures OLD + NEW
                    row snapshots as JSONB
```

---

## ⚙️ How it Works

### 1. The Write Path (Continuous Logging)
Every write operation (`INSERT`, `UPDATE`, `DELETE`) on tracked tables (such as `users` or `orders`) triggers a PostgreSQL trigger automatically. The generic database trigger function captures the before and after state of the record, converting the rows into structured `JSONB` data. It writes an entry into the central `event_log` table containing the table name, operation type, the state snapshot, user details, and transaction timestamp. Because it executes as an `AFTER` trigger directly inside the database, it guarantees 100% logging reliability with zero application-level latency overhead or code modifications required.

### 2. Time Parsing (Local LLM or Fallback)
When a user inputs a query like `"3 weeks ago"`, `"yesterday at noon"`, or `"before the deploy"`, the FastAPI backend sends the input alongside the current datetime to a locally running **Ollama** instance serving **LLaMA3**. Ollama resolves the relative expression into an exact ISO 8601 timestamp string (`YYYY-MM-DDTHH:MM:SS`). If Ollama is offline or takes too long, a high-performance regex-based parser processes the string locally against common datetime patterns (such as `"yesterday"`, `"N days ago"`) and seamlessly returns the calculated time, ensuring the system remains responsive.

### 3. The Read & Replay Path (State Reconstruction)
To view a table at a target timestamp:
1. The backend performs a range query on the `event_log` table: `WHERE table_name = :table_name AND changed_at <= :target_timestamp ORDER BY changed_at ASC, id ASC`.
2. Utilizing a composite index on `(table_name, changed_at)`, this range search completes in sub-millisecond speeds.
3. The `reconstructor.py` engine iterates chronologically through the retrieved change logs. It projects the events into a memory map key-indexed by the row's primary key:
   - `INSERT` adds the row state.
   - `UPDATE` overwrites the row state.
   - `DELETE` removes the row state.
4. The resolved list of states is serialized and returned to the React frontend, rendering the table exactly as it existed at the target instant.

---

## 🚀 Setup Instructions

Follow these step-by-step instructions to get the application running locally in less than 5 minutes.

### 1. Database Setup via Docker
Spin up PostgreSQL and pgAdmin:
```bash
docker compose up -d
```
*Note: This will automatically load the schemas (`sql/01_create_tables.sql`), attach database triggers (`sql/02_create_triggers.sql`), build indexes (`sql/03_create_indexes.sql`), and seed more than 100+ realistic history events (`sql/04_seed_data.sql`).*

### 2. Start the Backend API
Navigate to the backend folder, install dependencies, and start the FastAPI dev server:
```bash
# Go to backend
cd backend

# Setup virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server
uvicorn main:app --reload --port 8000
```
API docs will be available at [http://localhost:8000/docs](http://localhost:8000/docs) and database connection status can be verified at `/health`.

### 3. Run the Frontend App
Open a separate terminal window, navigate to the frontend folder, install npm packages, and run Vite:
```bash
# Go to frontend
cd frontend

# Install packages
npm install

# Start Vite dev server
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 📡 API Endpoints & Curl Examples

### 1. List Tracked Tables
Returns a list of tables containing change history:
```bash
curl -X GET http://localhost:8000/tables
```

### 2. Natural Language Time Parser
Converts human time to ISO-8601:
```bash
curl -X POST http://localhost:8000/parse-time \
     -H "Content-Type: application/json" \
     -d '{"nl_input": "3 days ago"}'
```

### 3. Query Past Snapshot
Returns the reconstructed snapshot of the table at the designated time:
```bash
curl -X POST http://localhost:8000/query-past \
     -H "Content-Type: application/json" \
     -d '{"table": "users", "timestamp": "2026-05-27T10:00:00"}'
```

### 4. Compute State Diff
Compares table rows between two timestamps:
```bash
curl -X POST http://localhost:8000/diff \
     -H "Content-Type: application/json" \
     -d '{"table": "users", "from_time": "2026-05-27T10:00:00", "to_time": "2026-05-30T12:00:00"}'
```

---

## ⚖️ Trade-offs & 10x Scale Considerations

### Current Trade-offs:
- **Full History Replay**: In our current implementation, every snapshot query reads and replays the *entire* historical log up to the requested point in time. While this works well for logs up to 100K entries, it degrades to $O(N)$ lookup times as logs grow.
- **Trigger-based Latency**: While Postgres triggers execute in micro-seconds, they block the transaction write path. In high-throughput systems (thousands of writes per second), this would create a bottleneck on database lock duration.

### Scaling to 10x (1M+ events):
1. **Periodic State Snapshotting**: Instead of replaying logs from $T_0$, the system would take database snapshots (materialized views or Parquet logs) every midnight. To reconstruct state at $T_X$, the query engine would load the snapshot at $T_{nightly}$ and replay only the delta logs from $T_{nightly}$ to $T_X$, reducing reconstruction from $O(N)$ to a small, constant $O(\Delta)$.
2. **Asynchronous CDC (Change Data Capture)**: Move the write path out of Postgres synchronous triggers and use a tool like **Debezium** to tail the PostgreSQL Write-Ahead Log (WAL) asynchronously. The logged updates can be pushed to an event broker like **Apache Kafka** and streamed into a time-range optimized database (like **ClickHouse** or **Apache Cassandra**) for ultra-fast analytics.
