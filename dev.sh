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

PORT_BE=8000
PORT_FE=3000
DIR="$(pwd)"
LLM_SOCK="/tmp/job-hunter-llm.sock"

banner() {
echo ""
echo -e " ${ORANGE}${BOLD}╔══════════════════════════════════════╗${RESET}"
echo -e " ${ORANGE}${BOLD}║${RESET} ${BOLD}AI Job Hunter${RESET} ${DIM}v2.0${RESET} ${ORANGE}${BOLD}║${RESET}"
echo -e " ${ORANGE}${BOLD}║${RESET} ${DIM}Powered by GLM-5.1 (NVIDIA NIM)${RESET} ${ORANGE}${BOLD}║${RESET}"
echo -e " ${ORANGE}${BOLD}╚══════════════════════════════════════╝${RESET}"
echo ""
}

cleanup() {
echo ""
echo -e " ${DIM}Shutting down...${RESET}"
jobs -p | xargs -r kill 2>/dev/null
# Kill LLM proxy daemon
if [ -f /tmp/job-hunter-llm-proxy.pid ]; then
    kill $(cat /tmp/job-hunter-llm-proxy.pid) 2>/dev/null || true
    rm -f /tmp/job-hunter-llm-proxy.pid
fi
rm -f "$LLM_SOCK"
wait 2>/dev/null
echo -e " ${GREEN}Stopped.${RESET}"
exit 0
}
trap cleanup SIGINT SIGTERM

port_free() {
fuser -k "$1/tcp" 2>/dev/null || true
}

wait_for() {
local url="$1" name="$2" max="$3" i=0
printf " ${CYAN}▸${RESET} %-12s " "$name"
while [ $i -lt $max ]; do
if curl -s -m1 -o /dev/null "$url" 2>/dev/null; then
echo -e "${GREEN}ready${RESET} ${DIM}($url)${RESET}"
return 0
fi
printf "${ORANGE}.${RESET}"
sleep 1
i=$((i + 1))
done
echo -e " ${RED}timeout${RESET}"
return 1
}

wait_for_socket() {
local name="$1" max="$2" i=0
printf " ${CYAN}▸${RESET} %-12s " "$name"
while [ $i -lt $max ]; do
if [ -S "$LLM_SOCK" ]; then
echo -e "${GREEN}ready${RESET} ${DIM}($LLM_SOCK)${RESET}"
return 0
fi
printf "${ORANGE}.${RESET}"
sleep 1
i=$((i + 1))
done
echo -e " ${RED}timeout${RESET}"
return 1
}

# ─── START ────────────────────────────────────────────────────
banner

port_free $PORT_BE
port_free $PORT_FE
rm -f "$LLM_SOCK"
sleep 0.5

# LLM Proxy Daemon (separate process for network I/O)
echo -e " ${CYAN}▸${RESET} Starting LLM proxy daemon..."
(
cd "$DIR/backend"
HF_HUB_OFFLINE=1 .venv/bin/python app/agents/llm_proxy_daemon.py
) &>/tmp/job-hunter-llm-proxy.log &
echo $! > /tmp/job-hunter-llm-proxy.pid
wait_for_socket "LLM Proxy" 10

# Backend — gunicorn with uvicorn workers
echo -e " ${CYAN}▸${RESET} Starting backend..."
(
cd "$DIR/backend"
HF_HUB_OFFLINE=1 .venv/bin/gunicorn app.main:app \
    -b 0.0.0.0:$PORT_BE \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    --timeout 300 \
    --graceful-timeout 30 \
    --log-level info
) &> /tmp/job-hunter-backend.log &
BE_PID=$!

# Frontend
echo -e " ${CYAN}▸${RESET} Starting frontend..."
(
cd "$DIR/frontend"
exec npx next dev --port $PORT_FE
) &> /tmp/job-hunter-frontend.log &
FE_PID=$!

wait_for "http://localhost:$PORT_BE/api/health" "Backend" 30
wait_for "http://localhost:$PORT_FE" "Frontend" 20

echo ""
echo -e " ${GREEN}${BOLD}Ready!${RESET}"
echo ""
echo -e " ${DIM}Frontend${RESET} http://localhost:$PORT_FE"
echo -e " ${DIM}Backend${RESET} http://localhost:$PORT_BE"
echo -e " ${DIM}API docs${RESET} http://localhost:$PORT_BE/docs"
echo ""
echo -e " ${DIM}Logs:${RESET} tail -f /tmp/job-hunter-backend.log"
echo -e " tail -f /tmp/job-hunter-frontend.log"
echo -e " tail -f /tmp/job-hunter-llm-proxy.log"
echo ""
echo -e " ${DIM}Ctrl+C to stop${RESET}"
echo ""

wait
