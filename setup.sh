#!/bin/bash
set -e
echo "🔧 Setting up MCP SQLite Server..."
python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
echo "✅ Setup complete!"

echo "📦 Creating sample database..."
python seed_data.py --db-path /tmp/sample.db
echo ""
echo "Read-only mode:   python sqlite_server.py --db-path /tmp/sample.db"
echo "Read-write mode:  python sqlite_server.py --db-path /tmp/sample.db --allow-write"
echo "HTTP mode:        python sqlite_server.py --db-path /tmp/sample.db --transport streamable-http --port 8001"
