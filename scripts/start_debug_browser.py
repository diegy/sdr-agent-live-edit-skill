#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path


def resolve_browser_executable(browser_name: str) -> str:
    key = browser_name.strip().lower()
    mapping = {
        "chrome": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "edge": "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    }
    if key not in mapping:
        raise ValueError(f"Unsupported browser '{browser_name}'. Supported: chrome, edge.")
    path = mapping[key]
    if not Path(path).exists():
        raise FileNotFoundError(f"Browser executable not found: {path}")
    return path


def executable_to_app_path(executable_path: str) -> str:
    executable = Path(executable_path)
    parts = executable.parts
    if ".app" not in executable_path:
        raise ValueError(f"Executable is not inside a macOS app bundle: {executable_path}")
    app_index = next(index for index, part in enumerate(parts) if part.endswith(".app"))
    return str(Path(*parts[: app_index + 1]))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start a browser with a remote debugging port.")
    parser.add_argument("--browser", default="chrome", help="Browser name: chrome or edge.")
    parser.add_argument("--port", type=int, default=9222, help="Remote debugging port.")
    parser.add_argument(
        "--user-data-dir",
        required=True,
        help="Browser user data directory to use for the debug session.",
    )
    parser.add_argument(
        "--profile-dir",
        default="",
        help="Optional browser profile directory name, for example Default.",
    )
    parser.add_argument(
        "--extra-arg",
        action="append",
        default=[],
        help="Additional browser arg. May be passed multiple times.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    executable = resolve_browser_executable(args.browser)
    user_data_dir = str(Path(os.path.expanduser(args.user_data_dir)).resolve())
    browser_args = [
        f"--remote-debugging-port={args.port}",
        f"--user-data-dir={user_data_dir}",
    ]
    if args.profile_dir:
        browser_args.append(f"--profile-directory={args.profile_dir}")
    browser_args.extend(args.extra_arg)

    app_path = executable_to_app_path(executable)
    command = ["open", "-na", app_path, "--args", *browser_args]
    subprocess.Popen(command)
    print(f"Started {args.browser} with remote debugging port {args.port}")
    print(f"user_data_dir={user_data_dir}")
    if args.profile_dir:
        print(f"profile_dir={args.profile_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
