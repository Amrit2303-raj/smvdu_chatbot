"""Build the React frontend, downloading portable Node.js if npm is absent."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

NODE_VERSION = "v20.18.1"
ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


def _node_arch() -> str:
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        return "x64"
    if machine in ("aarch64", "arm64"):
        return "arm64"
    raise RuntimeError(f"Unsupported architecture for portable Node.js: {machine}")


def _install_portable_node(dest_dir: Path) -> Path:
    system = platform.system().lower()
    if system != "linux":
        raise RuntimeError(
            f"npm not found on {system}. Please install Node.js locally and re-run."
        )

    arch = _node_arch()
    archive_name = f"node-{NODE_VERSION}-linux-{arch}.tar.gz"
    url = f"https://nodejs.org/dist/{NODE_VERSION}/{archive_name}"
    archive_path = dest_dir / archive_name

    print(f"npm not found; downloading {url} ...")
    urllib.request.urlretrieve(url, archive_path)

    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(path=dest_dir)

    bin_dir = dest_dir / f"node-{NODE_VERSION}-linux-{arch}" / "bin"
    if not (bin_dir / "npm").exists():
        raise RuntimeError(f"Failed to locate npm inside extracted archive at {bin_dir}")
    return bin_dir


def main() -> None:
    if not (FRONTEND_DIR / "package.json").exists():
        raise FileNotFoundError(f"Missing {FRONTEND_DIR / 'package.json'}")

    env = os.environ.copy()
    temp_dir: Path | None = None

    try:
        if shutil.which("npm") is None:
            temp_dir = Path(tempfile.mkdtemp(prefix="smvdu-node-"))
            node_bin = _install_portable_node(temp_dir)
            env["PATH"] = f"{node_bin}{os.pathsep}{env.get('PATH', '')}"

        install_cmd = "ci" if (FRONTEND_DIR / "package-lock.json").exists() else "install"
        subprocess.run(
            ["npm", "--prefix", str(FRONTEND_DIR), install_cmd],
            env=env,
            check=True,
        )
        subprocess.run(
            ["npm", "--prefix", str(FRONTEND_DIR), "run", "build"],
            env=env,
            check=True,
        )

        dist_index = FRONTEND_DIR / "dist" / "index.html"
        if not dist_index.exists():
            raise RuntimeError(f"Frontend build finished without creating {dist_index}")
        print(f"Frontend build succeeded: {dist_index}")
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
