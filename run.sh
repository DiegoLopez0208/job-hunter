#!/bin/bash
# AI Job Hunter - Start with systemd (persistent)
# Usage: bash /home/diego/job-hunter/run.sh

echo "╔════════════════════════════════╗"
echo "║   AI Job Hunter v2             ║"
echo "╚════════════════════════════════╝"

# Clean up existing units
systemctl --user stop job-hunter-backend 2>/dev/null
systemctl --user stop job-hunter-frontend 2>/dev/null
systemctl --user reset-failed job-hunter-backend 2>/dev/null
systemctl --user reset-failed job-hunter-frontend 2>/dev/null
fuser -k 8000/tcp 2>/dev/null
fuser -k 3000/tcp 2>/dev/null
sleep 1

# Clear transient unit fragments
rm -f /run/user/${UID}/systemd/transient/job-hunter-backend.service 2>/dev/null
rm -f /run/user/${UID}/systemd/transient/job-hunter-frontend.service 2>/dev/null
systemctl --user daemon-reload 2>/dev/null

# Start backend
systemd-run --user --unit=job-hunter-backend --remain-after-exit \
    bash -c 'cd /home/diego/job-hunter/backend && HF_HUB_OFFLINE=1 .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000' >/dev/null 2>&1

# Start frontend
systemd-run --user --unit=job-hunter-frontend --remain-after-exit \
    bash -c 'cd /home/diego/job-hunter/frontend && exec node node_modules/.bin/next start --port 3000' >/dev/null 2>&1

echo -n "Backend..."
for i in $(seq 1 25); do curl -s -m1 http://localhost:8000/api/health >/dev/null 2>&1 && echo " ✓" && break; sleep 1; done

echo -n "Frontend..."
for i in $(seq 1 15); do curl -s -m1 -o /dev/null http://localhost:3000 2>/dev/null && echo " ✓" && break; sleep 1; done

echo ""
echo "  http://localhost:8000  (backend)"
echo "  http://localhost:3000  (frontend)"
echo "  bash stop.sh          (stop all)"
echo ""
