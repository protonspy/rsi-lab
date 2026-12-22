#!/usr/bin/env bash
# Prepares the rsi-lab distribution. Run as root: bash /mnt/d/rsi-lab/scripts/setup_wsl.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq bubblewrap build-essential python3-dev python3-venv python3-numpy >/dev/null
id lab &>/dev/null || useradd -m -s /bin/bash lab
printf '[boot]\nsystemd=true\n[user]\ndefault=lab\n' > /etc/wsl.conf
sudo -u lab -H bash -euo pipefail <<'U'
cd ~
[ -x ~/.local/bin/uv ] || curl -LsSf https://astral.sh/uv/0.11.29/install.sh | sh
export PATH=$HOME/.local/bin:$PATH UV_PROJECT_ENVIRONMENT=$HOME/venv UV_LINK_MODE=hardlink
mkdir -p ~/data ~/runs
cd /mnt/d/rsi-lab
uv sync --extra gpu --python 3.12
U
