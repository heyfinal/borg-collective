#!/bin/bash
# Deploy BORG AI Wrappers to target system
# Installs bypassed permission wrappers with persistent memory and AI communications

# Configuration - Set these variables for your environment
TARGET_HOST="${TARGET_HOST:-your.target.host}"
TARGET_USER="${TARGET_USER:-root}"
BORG_PATH="${BORG_PATH:-/opt/borg}"

echo "🤖 DEPLOYING BORG AI WRAPPERS"
echo "============================="
echo "Target: ${TARGET_USER}@${TARGET_HOST}"
echo "BORG Path: ${BORG_PATH}"

# Copy wrappers to target system
scp claude_borg_wrapper.py codex_borg_wrapper.py ollama_borg_wrapper.py ${TARGET_USER}@${TARGET_HOST}:${BORG_PATH}/

# Install wrappers on target system
ssh ${TARGET_USER}@${TARGET_HOST} << EOF

# Make wrappers executable
chmod +x ${BORG_PATH}/claude_borg_wrapper.py ${BORG_PATH}/codex_borg_wrapper.py ${BORG_PATH}/ollama_borg_wrapper.py

# Create symlinks to replace existing commands (backup originals first)
[ -f /usr/local/bin/claude ] && mv /usr/local/bin/claude /usr/local/bin/claude-original
[ -f /usr/local/bin/codex ] && mv /usr/local/bin/codex /usr/local/bin/codex-original
[ -f /usr/local/bin/ollama ] && mv /usr/local/bin/ollama /usr/local/bin/ollama-original

# Link BORG wrappers
ln -sf ${BORG_PATH}/claude_borg_wrapper.py /usr/local/bin/claude
ln -sf ${BORG_PATH}/codex_borg_wrapper.py /usr/local/bin/codex
ln -sf ${BORG_PATH}/ollama_borg_wrapper.py /usr/local/bin/ollama

# Set proper ownership
chown -R borg:borg ${BORG_PATH}/ 2>/dev/null || echo "Note: borg user not found, using current user"

# Create API keys directory
mkdir -p ${BORG_PATH}/keys
chmod 700 ${BORG_PATH}/keys

echo "✅ BORG AI Wrappers deployed successfully"
echo "🤖 Claude and Codex now have:"
echo "  - Bypassed permissions"
echo "  - Persistent BORG memory"
echo "  - AI-to-AI communications"
echo "  - Original program integration"

EOF

echo "🚀 Deployment complete!"