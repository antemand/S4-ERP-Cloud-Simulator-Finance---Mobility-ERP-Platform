#!/usr/bin/env bash
# =============================================================================
# ERP S/4HANA Cloud Simulator - Local runner (no Docker)
# Run on Windows using Git Bash / WSL. On Linux/Mac just run directly.
# =============================================================================

set -e
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "============================================================"
echo "  ERP S/4HANA Cloud Simulator - local runner"
echo "  Root: $ROOT_DIR"
echo "============================================================"

# -----------------------------------------------------------------------------
# 1. Check prerequisites
# -----------------------------------------------------------------------------
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Node.js is required"; exit 1; }
command -v psql >/dev/null 2>&1 || echo "⚠️  PostgreSQL not found - make sure it's running on localhost:5432"

# -----------------------------------------------------------------------------
# 2. Start PostgreSQL via Docker (optional)
# -----------------------------------------------------------------------------
if command -v docker >/dev/null 2>&1; then
  if ! docker ps 2>/dev/null | grep -q "erp_postgres"; then
    echo "[+] Starting PostgreSQL container..."
    docker run -d --name erp_postgres \
      -e POSTGRES_DB=erp_s4 \
      -e POSTGRES_USER=erp_admin \
      -e POSTGRES_PASSWORD=erp_pwd_change_me \
      -p 5432:5432 \
      postgres:16-alpine 2>/dev/null || echo "Postgres already running or failed to start"
  fi
fi

# -----------------------------------------------------------------------------
# 3. Backend setup
# -----------------------------------------------------------------------------
cd "$ROOT_DIR/backend"
echo "[+] Setting up Python venv..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "[+] Creating .env if missing..."
if [ ! -f .env ]; then
  cp ../.env.example .env
fi

echo "[+] Seeding database..."
python ../scripts/seed_data.py

echo "[+] Starting FastAPI backend on :8000..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# -----------------------------------------------------------------------------
# 4. Frontend setup
# -----------------------------------------------------------------------------
cd "$ROOT_DIR/frontend"
echo "[+] Installing npm packages..."
npm install

echo "[+] Starting Vite dev server on :3000..."
npm run dev &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"

# -----------------------------------------------------------------------------
# 5. Done
# -----------------------------------------------------------------------------
echo ""
echo "============================================================"
echo "  ✅ ERP S/4HANA Cloud Simulator is running!"
echo "============================================================"
echo "  🌐 Frontend:    http://localhost:3000"
echo "  🔌 Backend API: http://localhost:8000"
echo "  📚 API docs:    http://localhost:8000/docs"
echo "  🗄️  PostgreSQL:  localhost:5432  (erp_s4 / erp_admin)"
echo "============================================================"
echo ""
echo "Default users:"
echo "  admin@erp.local   / Admin123!"
echo "  analyst@erp.local / Analyst123!"
echo "  viewer@erp.local  / Viewer123!"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT
wait
