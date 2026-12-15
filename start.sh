#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if ! tmux has-session -t '=dex-rua' 2>/dev/null; then
    tmux new-session -d -s dex-rua -c "$PWD" './run.sh'
fi
for attempt in {1..60}; do
    if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:8765/state -o /dev/null 2>/dev/null; then
        echo "Dex RUA ready at http://127.0.0.1:8765/"
        exit 0
    fi
    sleep 0.5
done
echo 'Server unavailable. Run ./run.sh in the foreground to inspect errors.' >&2
exit 1
