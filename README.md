# Store KPI API

Store performance analytics and KPI reporting API built with **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, **SQLite**, and **Uvicorn**.

- **Version:** `0.1.0`
- **OpenAPI Spec:** `http://127.0.0.1:8000/openapi.json`
- **Interactive Docs (Swagger UI):** `http://127.0.0.1:8000/docs`

---

## Project Structure

```text
store-kpi/
├── alembic/                 # Database migration environment
├── api/
│   └── routes/              # FastAPI route handlers (admin, main, regions, stores)
├── catalogue/               # KPI catalogue logic
├── comparison/              # Store format comparison logic
├── data/
│   └── synthetic/           # Synthetic CSV datasets (stores.csv, store_daily_input.csv)
├── db/
│   └── migrations/          # SQL migration scripts (001–005)
├── metrics/                 # KPI metric calculations
├── pipeline/                # Data ingestion & processing pipeline
├── postman/
│   └── Store KPI API.postman_collection.json
├── scripts/                 # Helper scripts
├── tests/                   # Automated pytest test suites
├── web/                     # Web assets
├── .env.example             # Environment variable template
├── alembic.ini              # Alembic configuration
├── config.py                # Application configuration
└── store_kpi.db             # Local SQLite database