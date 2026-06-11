#!/bin/bash
set -m

cd /home/diego/job-hunter/backend
.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/backend.log 2>&1 &

cd /home/diego/job-hunter/frontend
npx next dev --port 3000 > /tmp/frontend.log 2>&1 &

sleep 8

echo "=== Backend check ==="
curl -s --max-time 3 http://localhost:8000/api/health || echo "Backend not ready"
echo ""
echo "=== Frontend check ==="
curl -s --max-time 3 -o /dev/null -w "HTTP %{http_code}" http://localhost:3000 || echo "Frontend not ready"
echo ""
echo "=== Processes ==="
ps aux | grep -E "uvicorn|next dev" | grep -v grep
