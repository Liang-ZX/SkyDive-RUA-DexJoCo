#!/bin/bash
# macOS / Linux launcher. Run on the laptop that operates the browser.
set -eu
host="${1:-}"
if [ -z "$host" ]; then
    read -r -p "Server SSH alias (or user@host): " host
fi
[[ -n "$host" && "$host" != -* ]] || exit 1
# The default clone lives under the remote user's home directory.
if [ -n "${2:-}" ]; then
    [[ "$2" =~ ^/[a-zA-Z0-9_./-]+$ ]] || { echo "Use an absolute remote path without spaces." >&2; exit 1; }
    ssh "$host" "cd '$2' && ./start.sh"
else
    ssh "$host" 'cd "$HOME/SkyDive-RUA-DexJoCo" && ./start.sh'
fi
ssh -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -N -L 127.0.0.1:8765:127.0.0.1:8765 "$host" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for attempt in {1..90}; do
    kill -0 "$pid" 2>/dev/null || exit 1
    if curl --noproxy '*' -fs --max-time 2 http://127.0.0.1:8765/state -o /dev/null; then
        echo "Keep this window open. Press Ctrl+C to disconnect."
        if [[ "$(uname)" == Darwin ]]; then
            open http://127.0.0.1:8765/
        else
            xdg-open http://127.0.0.1:8765/
        fi
        wait "$pid"
        exit
    fi
    sleep 1
done
echo "Could not connect to the app." >&2
exit 1
