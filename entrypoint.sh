#!/bin/bash

# Exit on any error
set -e

# Get the port from Railway environment or default to 8000
PORT=${PORT:-8000}

echo "Starting Sylva Health Backend on port $PORT..."

# Trap signals to ensure graceful shutdown
trap 'exit 0' SIGTERM SIGINT

# Run database migrations
echo "Running database migrations..."
uv run alembic upgrade head

# Verify database connection
uv run python -c "
import os
import sys
import sqlalchemy

database_url = os.getenv('DATABASE_URL')
if not database_url:
    print('Error: DATABASE_URL not set')
    sys.exit(1)

try:
    engine = sqlalchemy.create_engine(database_url)
    with engine.connect():
        print('Database connected')
except Exception as e:
    print(f'Database connection failed: {e}')
    sys.exit(1)
"

# Start application server
echo "Starting server on port $PORT..."
exec uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1