#!/bin/bash

# Lenden Backend Quick Start Script

echo "🚀 Starting Lenden Backend..."

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✅ Please edit .env file with your settings"
fi

# Run migrations
echo "📦 Running migrations..."
python manage.py migrate

# Create superuser if needed (optional)
echo ""
read -p "Do you want to create a superuser? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python manage.py createsuperuser
fi

# Start server
echo ""
echo "✅ Starting development server..."
echo "🌐 API will be available at http://localhost:8000/api/"
echo "🔧 Admin panel at http://localhost:8000/admin/"
echo ""
python manage.py runserver
