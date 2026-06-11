#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

RED='\033[0;31m'
GREEN='\033[0;32m'
ORANGE='\033[0;38;5;208m'
CYAN='\033[0;36m'
DIM='\033[0;2m'
BOLD='\033[1m'
RESET='\033[0m'

banner() {
  echo ""
  echo -e "  ${ORANGE}${BOLD}╔══════════════════════════════════════╗${RESET}"
  echo -e "  ${ORANGE}${BOLD}║${RESET}  ${BOLD}AI Job Hunter${RESET}  ${DIM}v2.0${RESET}              ${ORANGE}${BOLD}║${RESET}"
  echo -e "  ${ORANGE}${BOLD}║${RESET}  ${DIM}Production mode (systemd)${RESET}          ${ORANGE}${BOLD}║${RESET}"
  echo -e "  ${ORANGE}${BOLD}╚══════════════════════════════════════╝${RESET}"
  echo ""
}

DIR="$(pwd)"

banner

systemctl --user stop job-hunter-backend 2>/dev/null
systemctl --user stop job-hunter-frontend 2>/dev/null
systemctl --user reset-failed job-hunter-backend 2>/dev/null
systemctl --user reset-failed job-hunter-frontend 2>/dev/null
rm -f /run/user/${UID}/systemd/transient/job-hunter-backend.service 2>/dev/null
rm -f /run/user/${UID}/systemd/transient/job-hunter-frontend.service 2>/dev/null
systemctl --user daemon-reload 2>/dev/null
fuser -k 8000/tcp 2>/dev/null || true
fuser -k 3000/tcp 2>/dev/null || true
sleep 1

echo -e "  ${CYAN}▸${RESET} Starting backend (systemd)..."
systemd-run --user --unit=job-hunter-backend --remain-after-exit \
  bash -c "cd $DIR/backend && HF_HUB_OFFLINE=1 .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000" >/dev/null 2>&1

echo -e "  ${CYAN}▸${RESET} Starting frontend (systemd)..."
systemd-run --user --unit=job-hunter-frontend --remain-after-exit \
  bash -c "cd $DIR/frontend && exec node node_modules/.bin/next start --port 3000" >/dev/null 2>&1

printf "  ${CYAN}▸${RESET} %-12s " "Backend"
for i in $(seq 1 25); do curl -s -m1 http://localhost:8000/api/health >/dev/null 2>&1 && echo -e "${GREEN}ready${RESET}" && break; sleep 1; done

printf "  ${CYAN}▸${RESET} %-12s " "Frontend"
for i in $(seq 1 15); do curl -s -m1 -o /dev/null http://localhost:3000 2>/dev/null && echo -e "${GREEN}ready${RESET}" && break; sleep 1; done

echo ""
echo -e "  ${GREEN}${BOLD}Ready!${RESET}"
echo ""
echo -e "  ${DIM}Frontend${RESET}  http://localhost:3000"
echo -e "  ${DIM}Backend${RESET}   http://localhost:8000"
echo -e "  ${DIM}API docs${RESET}  http://localhost:8000/docs"
echo ""
echo -e "  ${DIM}Logs:${RESET}    journalctl --user -u job-hunter-backend -f"
echo -e "           journalctl --user -u job-hunter-frontend -f"
echo ""
echo -e "  ${DIM}Stop:${RESET}    bash stop.sh"
echo ""
