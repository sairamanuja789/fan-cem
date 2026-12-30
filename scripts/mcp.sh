#!/usr/bin/env bash
# Starts one of the project's MCP servers for an AI agent such as Claude Code (see .mcp.json). Everything runs on this computer.
# usage: scripts/mcp.sh agentcad | freecad | openfoam
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; V="$ROOT/tools/venvs"; RUNS="$ROOT/simulation/runs"
IMAGE=opencfd/openfoam-default@sha256:33fb575aa9980d2bc42fd58c75ae698c489293ba30c991380fe3f899c622f319      # v2512
case "${1:-}" in
  agentcad)      # has its own folder: agentcad writes pictures and history beside whatever it opens, so give it copies, never mechanical/
    mkdir -p "$RUNS/agentcad"; cd "$RUNS/agentcad"
    [ -f agentcad.json ] || [ -f agentcad.toml ] || "$V/agentcad/bin/agentcad" init --name fan >&2
    # agentcad also has cloud and feedback tools. Point them at a dead local address and no account, so no design data can leave this computer
    export AGENTCAD_FEEDBACK_URL=http://127.0.0.1:9 AGENTCAD_SUBSCRIBE_URL=http://127.0.0.1:9 AGENTCAD_ACCOUNT_URL=https://127.0.0.1:9 AGENTCAD_ACCOUNT_STATE=/dev/null/none
    unset AGENTCAD_API_URL AGENTCAD_API_KEY AGENTCAD_KEY_ID AGENTCAD_KEY_SECRET
    exec "$V/agentcad/bin/python" -m agentcad.mcp ;;
  freecad)       # headless tools work at once; the others need FreeCAD open with its MCP server started
    exec "$V/freecad-mcp/bin/freecad-mcp" --freecadcmd "${FREECAD_HOME:-$HOME/.local/opt/freecad-26.3}/usr/bin/freecadcmd" ;;
  openfoam)      # OpenFOAM runs in a container with no network and fixed limits, which is removed when the session ends
    W="$RUNS/openfoam-mcp"; mkdir -p "$W"; N="fan-openfoam-$$"
    docker run -d --rm --init --name "$N" --network none --cpus "${FAN_CPUS:-6}" --memory "${FAN_MEMORY:-6g}" -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$W:$W" --entrypoint sleep "$IMAGE" infinity > /dev/null
    trap 'docker stop -t 2 "$N" > /dev/null 2>&1 || true' EXIT
    "$V/openfoam-mcp/bin/openfoam-mcp" serve --workspace "$W" --container "$N" --no-scripts ;;
  *) echo "usage: scripts/mcp.sh agentcad | freecad | openfoam" >&2; exit 2 ;;
esac
