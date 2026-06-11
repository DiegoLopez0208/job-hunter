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

echo ""
echo -e "  ${RED}${BOLD}Stopping AI Job Hunter...${RESET}"
echo ""

systemctl --user stop job-hunter-backend.service 2>/dev/null && echo -e "  ${GREEN}▸${RESET} Backend stopped" || true
systemctl --user stop job-hunter-frontend.service 2>/dev/null && echo -e "  ${GREEN}▸${RESET} Frontend stopped" || true
fuser -k 8000/tcp 2>/dev/null && echo -e "  ${GREEN}▸${RESET} Port 8000 freed" || true
fuser -k 3000/tcp 2>/dev/null && echo -e "  ${GREEN}▸${RESET} Port 3000 freed" || true

kill $(jobs -p) 2>/dev/null || true

echo ""
echo -e "  ${DIM}Done.${RESET}"
echo ""
