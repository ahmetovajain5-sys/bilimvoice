#!/bin/bash

# Wait for database connection
echo "Waiting for postgres..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "PostgreSQL started"

# Run migrations
echo "Running migrations..."
alembic upgrade head

# Start application
echo "Starting uvicorn..."
exec "$@"
