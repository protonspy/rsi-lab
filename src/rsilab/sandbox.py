"""Runs untrusted code in bubblewrap: no network, no writes to the host, bounded resources."""

import os
import resource
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

SCRATCH = "/dev/shm" if os.path.isdir("/dev/shm") else None
MAX_OUTPUT = 32 * 1024 * 1024

BWRAP = [
    "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
    "--uid", "65534", "--gid", "65534", "--hostname", "sandbox", "--clearenv",
    "--setenv", "PATH", "/usr/bin", "--setenv", "OPENBLAS_NUM_THREADS", "1",
    "--setenv", "PYTHONHASHSEED", "0", "--setenv", "HOME", "/tmp",
    "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc/alternatives", "/etc/alternatives",
    "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
    "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
    "--size", str(64 * 1024 * 1024), "--tmpfs", "/tmp", "--chdir", "/tmp",
]  # fmt: skip


@dataclass(frozen=True)
class Run:
    """status: ok, error (non-zero exit), timeout or output (too much output)."""

    status: str
    stdout: str
    stderr: str
    seconds: float


def _limits(cpu_seconds: int, memory_mb: int):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (memory_mb * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_OUTPUT,) * 2)
        # 1, not 0: the kernel still pipes a crash to WSL's dump handler when the limit is 0.
        core = 1 if resource.getrlimit(resource.RLIMIT_CORE)[1] else 0
        resource.setrlimit(resource.RLIMIT_CORE, (core, core))

    return apply


def run(
    argv: list[str],
    files: dict[str, str | Path],
    stdin: str = "",
    cpu_seconds: int = 6,
    memory_mb: int = 1024,
) -> Run:
    """Runs argv with `files` mounted read-only in /box (str is content, Path is a host file)."""
    with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
        root = Path(tmp)
        binds: list[str] = []
        for name, content in files.items():
            if isinstance(content, Path):
                source = content
            else:
                source = root / f"file_{name}"
                source.write_text(content, encoding="utf-8", errors="surrogatepass")
            binds += ["--ro-bind", str(source), f"/box/{name}"]
        (root / "in").write_text(stdin, encoding="utf-8", errors="replace")
        command = [*BWRAP, *binds, "prlimit", "--nproc=64", *argv]
        start = time.monotonic()
        with (
            open(root / "in", "rb") as fin,
            open(root / "out", "wb") as fout,
            open(root / "err", "wb") as ferr,
        ):
            process = subprocess.Popen(
                command, stdin=fin, stdout=fout, stderr=ferr, start_new_session=True,
                preexec_fn=_limits(cpu_seconds, memory_mb),
            )  # fmt: skip
            try:
                code = process.wait(timeout=2 * cpu_seconds + 2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                code = None
        seconds = time.monotonic() - start
        size = (root / "out").stat().st_size
        with open(root / "out", "rb") as f:
            stdout = f.read(MAX_OUTPUT).decode("utf-8", errors="replace")
        with open(root / "err", "rb") as f:
            stderr = f.read(4000).decode("utf-8", errors="replace")
    if code is None or code in (128 + signal.SIGXCPU, 128 + signal.SIGKILL):
        status = "timeout"
    elif size >= MAX_OUTPUT:
        status = "output"
    else:
        status = "ok" if code == 0 else "error"
    return Run(status, stdout, stderr, seconds)


def run_python(code: str, stdin: str = "", cpu_seconds: int = 6, memory_mb: int = 1024) -> Run:
    return run(["python3", "/box/main.py"], {"main.py": code}, stdin, cpu_seconds, memory_mb)
