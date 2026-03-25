#!/bin/bash
set -e

echo "=================================="
echo "  Finance Contract Platform"
echo "  Starting up..."
echo "=================================="

# Copy .env if it doesn't exist
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example"
fi

# Start services
echo ""
echo "🐳 Starting Docker services..."
docker-compose up --build -d

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 10

echo ""
echo "=================================="
echo "  ✅ Platform is ready!"
echo "=================================="
echo ""
echo "  Frontend:  http://localhost:3000"
echo "  API Docs:  http://localhost:8000/api/docs"
echo ""
echo "  To see OTP codes (if SMTP not configured):"
echo "  docker-compose logs -f backend | grep OTP"
echo ""
echo "  To stop:  docker-compose down"
echo "=================================="
