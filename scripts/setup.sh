#!/usr/bin/env bash
# Prepares a machine for the lab. Run as root from the repository, in WSL or in a rented GPU pod:
#   bash scripts/setup.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
repo=$(cd "$(dirname "$0")/.." && pwd)
apt-get update -qq
apt-get install -y -qq bubblewrap build-essential curl sudo python3-dev python3-venv python3-numpy >/dev/null
# Pods keep only /workspace, so the lab user lives there when it exists.
if [ -d /workspace ]; then home=/workspace/lab; else home=/home/lab; fi
id lab &>/dev/null || useradd -m -d "$home" -s /bin/bash lab
if grep -qi microsoft /proc/version; then
  printf '[boot]\nsystemd=true\n[user]\ndefault=lab\n' > /etc/wsl.conf
fi
sudo -u lab -H REPO="$repo" bash -euo pipefail <<'U'
cd ~
[ -x ~/.local/bin/uv ] || curl -LsSf https://astral.sh/uv/0.11.29/install.sh | sh
export PATH=$HOME/.local/bin:$PATH UV_PROJECT_ENVIRONMENT=$HOME/venv UV_LINK_MODE=hardlink
mkdir -p ~/data ~/runs
cd "$REPO"
uv sync --extra gpu --python 3.12
bash scripts/lab.sh vllm download-kernels
# Model-written code never runs without the sandbox, so a machine that cannot isolate stops here.
bash scripts/lab.sh python - <<'P'
from rsilab import sandbox
result = sandbox.run_python("print('ok')")
if result.stdout.strip() != "ok":
    raise SystemExit(f"the sandbox does not work here: {result.stderr}\n"
                     "Generate and train on this machine, and run rsilab.evaluate elsewhere.")
print("sandbox ok")
P
U
