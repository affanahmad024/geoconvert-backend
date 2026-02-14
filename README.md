# Running GeoConvert Backend

## Prerequisites
- Python 3.10+
- PostgreSQL
- Dependencies installed (`pip install -r requirements.txt`)

## Configuration
1.  Update `.env` with your PostgreSQL credentials:
    ```env
    POSTGRES_USER=postgres
    POSTGRES_PASSWORD=your_password
    POSTGRES_DB=geoconvert
    ```
2.  Update `alembic.ini` with the same credentials in `sqlalchemy.url`:
    ```ini
    sqlalchemy.url = postgresql://postgres:your_password@localhost:5432/geoconvert
    ```

## Database Setup
Run migrations to create tables:
```bash
python -m alembic revision --autogenerate -m "Initial migration"
python -m alembic upgrade head
```

## Running the Server
```bash
uvicorn app.main:app --reload
```
Access documentation at http://localhost:8000/docs
