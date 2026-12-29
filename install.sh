#!/usr/bin/env bash
# Install the /realistic skill for WorkBuddy, opencode, and Codex.
# Usage: ./install.sh [--workbuddy] [--agents] [--all]
#   --agents installs to ~/.agents/skills/realistic (read by opencode and Codex).
# Default: --all.

set -euo pipefail

SKILL_NAME="realistic"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_WORKBUDDY=0
INSTALL_AGENTS=0

if [ "$#" -eq 0 ]; then
  INSTALL_WORKBUDDY=1
  INSTALL_AGENTS=1
fi

for arg in "$@"; do
  case "$arg" in
    --all) INSTALL_WORKBUDDY=1; INSTALL_AGENTS=1 ;;
    --workbuddy) INSTALL_WORKBUDDY=1 ;;
    --agents|--opencode|--codex) INSTALL_AGENTS=1 ;;
    -h|--help)
      echo "Usage: ./install.sh [--all] [--workbuddy] [--agents]"
      echo "  --workbuddy  Install to ~/.workbuddy-ai/skills/realistic"
      echo "  --agents     Install to ~/.agents/skills/realistic (opencode + Codex)"
      exit 0
      ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

copy_skill() {
  local dest_parent="$1"
  local dest="$dest_parent/$SKILL_NAME"
  local src_real dest_real
  src_real="$(cd "$SRC_DIR" && pwd -P)"
  mkdir -p "$dest_parent"
  if [ -d "$dest" ]; then
    dest_real="$(cd "$dest" && pwd -P)"
    if [ "$src_real" = "$dest_real" ]; then
      echo "Already installed at $dest (source directory); skipping."
      return 0
    fi
  fi
  local tmp
  tmp="$(mktemp -d "${dest_parent}/.${SKILL_NAME}.XXXXXX")"
  cp "$SRC_DIR/SKILL.md" "$tmp/SKILL.md"
  cp -R "$SRC_DIR/references" "$tmp/references"
  cp -R "$SRC_DIR/scripts" "$tmp/scripts"
  cp -R "$SRC_DIR/assets" "$tmp/assets"
  cp -R "$SRC_DIR/agents" "$tmp/agents"
  cp "$SRC_DIR/README.md" "$tmp/README.md"
  cp "$SRC_DIR/LICENSE" "$tmp/LICENSE"
  rm -rf "$dest"
  mv "$tmp" "$dest"
  echo "Installed $SKILL_NAME -> $dest"
}

if [ "$INSTALL_WORKBUDDY" -eq 1 ]; then
  copy_skill "$HOME/.workbuddy-ai/skills"
fi

if [ "$INSTALL_AGENTS" -eq 1 ]; then
  copy_skill "$HOME/.agents/skills"
fi

echo ""
echo "Done. Invoke it with:"
echo "  WorkBuddy: /realistic"
echo "  Codex:     \$realistic  (or /skills)"
echo "  opencode:  ask for the 'realistic' skill"
echo "Restart the host if the skill does not appear immediately."
