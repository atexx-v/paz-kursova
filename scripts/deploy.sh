#!/bin/bash
DIR="$(cd "$(dirname "$0")/.." && pwd)"
KEY="${VM_KEY:-$HOME/.ssh/lab_vm_key}"
HOST="${VM_HOST:-vishnevskiy@127.0.0.1}"
PORT="${VM_PORT:-2222}"
SSH=(ssh -i "$KEY" -p "$PORT" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
rsync -a --delete --exclude 'build' --exclude 'install' --exclude 'log' --exclude 'runs' --exclude 'logs' --exclude 'run' --exclude '.git' \
    --exclude '__pycache__' --exclude '.pytest_cache' --exclude '.coverage' \
    -e "${SSH[*]}" "$DIR/" "$HOST:paz/"
"${SSH[@]}" "$HOST" 'chmod +x ~/paz/scripts/*.sh'
