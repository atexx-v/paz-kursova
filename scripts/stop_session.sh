#!/bin/bash
PIDFILE="$1"
QUIET="${2:-}"
log() { [ "$QUIET" = quiet ] || echo "$@"; }

if [ ! -f "$PIDFILE" ]; then
    exit 0
fi
SID="$(cat "$PIDFILE")"
rm -f "$PIDFILE"

members() {
    ps -eo pid=,sid= | awk -v s="$SID" '$2 == s {print $1}'
}

PIDS="$(members)"
if [ -n "$PIDS" ]; then
    log "SIGINT для сесії $SID: $(echo $PIDS | wc -w) процесів"
    kill -INT $PIDS 2>/dev/null
    sleep 4
fi
PIDS="$(members)"
if [ -n "$PIDS" ]; then
    kill -TERM $PIDS 2>/dev/null
    sleep 3
fi
PIDS="$(members)"
if [ -n "$PIDS" ]; then
    kill -KILL $PIDS 2>/dev/null
fi
exit 0
