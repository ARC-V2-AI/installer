__version__ = "0.1.3"

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

def attach_terminal_input() -> None:
    """Use the controlling terminal when stdin is occupied by a pipe."""
    if sys.stdin.isatty():
        return

    try:
        sys.stdin = open("/dev/tty", "r", encoding="utf-8")
    except OSError:
        pass

CORE_REPOSITORY = "https://github.com/ARC-V2-AI/core.git"
CORE_PACKAGE_NAME = "arc-v2-core"
CORE_DIRECTORY = "ARC-V2-Core"

INSTALL_COMMANDS = {
    "apt-get": ["sudo", "apt-get", "install", "-y"],
    "dnf": ["sudo", "dnf", "install", "-y"],
    "pacman": ["sudo", "pacman", "-S", "--needed", "--noconfirm"],
    "zypper": ["sudo", "zypper", "install", "-y"],
}

# ---------------------------------------------------------------------------
# Terminal interface
# ---------------------------------------------------------------------------

USE_COLOR = False
RESET = "\033[0m"

COLORS = {
    "accent": "\033[96m",
    "purple": "\033[95m",
    "muted": "\033[90m",
    "success": "\033[92m",
    "warning": "\033[93m",
    "error": "\033[91m",
    "bold": "\033[1m",
}


def paint(message: str, *styles: str) -> str:
    if not USE_COLOR:
        return message

    prefix = "".join(COLORS[style] for style in styles)
    return f"{prefix}{message}{RESET}"


def banner() -> None:
    print()
    print(
        f"{paint('ARC-V2', 'accent', 'bold')}  "
        f"{paint('SYSTEM INSTALLER', 'purple', 'bold')}"
    )
    print(paint("Local-first · service-oriented · persistent by design", "muted"))
    print(paint("─" * 58, "muted"))


def section(message: str) -> None:
    print(f"\n{paint('›', 'accent', 'bold')} {paint(message, 'bold')}")


def info(message: str) -> None:
    print(f"{paint('[INFO]', 'accent', 'bold')}    {message}")


def success(message: str) -> None:
    print(f"{paint('[ OK ]', 'success', 'bold')}    {message}")


def warning(message: str) -> None:
    print(f"{paint('[WARN]', 'warning', 'bold')}    {message}")


def error(message: str) -> None:
    print(f"{paint('[FAIL]', 'error', 'bold')}    {message}", file=sys.stderr)

# ---------------------------------------------------------------------------
# System utilities
# ---------------------------------------------------------------------------

def is_installed(program: str) -> bool:
    return shutil.which(program) is not None


def add_to_path(directory: str | Path) -> None:
    path = str(Path(directory).expanduser())
    current = os.environ.get("PATH", "").split(os.pathsep)

    if path not in current:
        os.environ["PATH"] = os.pathsep.join([path, *current])


def run_command(
    command: list[str],
    cwd: str | Path | None = None,
    show_output: bool = False,
) -> str:
    try:
        result = subprocess.run(
            command,
            capture_output=not show_output,
            text=True,
            cwd=cwd,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required command not found: {command[0]}") from exc

    if result.returncode != 0:
        if not show_output:
            details = (result.stderr or result.stdout or "").strip()
            if details:
                error(details)

        error(f"Command failed with exit code {result.returncode}: {command[0]}")

        raise subprocess.CalledProcessError(
            result.returncode,
            command,
            output=result.stdout,
            stderr=result.stderr,
        )

    return result.stdout or ""


# ---------------------------------------------------------------------------
# Dependency management
# ---------------------------------------------------------------------------

def get_manager() -> str:
    for manager in INSTALL_COMMANDS:
        if is_installed(manager):
            return manager

    raise RuntimeError(
        "No supported package manager found "
        "(apt-get, dnf, pacman, zypper)."
    )


def install_package(package: str) -> None:
    manager = get_manager()

    info(f"Using package manager: {manager}")

    if manager == "apt-get":
        info("Refreshing package lists...")
        run_command(["sudo", "apt-get", "update"], show_output=True)

    info(f"Installing system dependency: {package}")

    run_command(
        [*INSTALL_COMMANDS[manager], package],
        show_output=True,
    )

    success(f"Installed {package}")


def ensure_dependency(program: str, automatic_deps: bool) -> None:
    if is_installed(program):
        success(f"Found {program}")
        return

    warning(f"{program} is not installed")

    if not automatic_deps:
        raise RuntimeError(
            f"{program} is required. "
            "Re-run with --automatic-deps to install it automatically."
        )

    install_package(program)

    if not is_installed(program):
        raise RuntimeError(
            f"{program} installation completed, "
            "but the executable was not found."
        )


def install_uv(automatic_deps: bool) -> None:
    section("Installing uv")

    ensure_dependency("curl", automatic_deps)

    info("Downloading the official uv installer over HTTPS...")

    with tempfile.TemporaryDirectory(prefix="arc-uv-installer-") as directory:
        installer = Path(directory) / "uv-install.sh"
        run_command(
            [
                "curl",
                "--fail",
                "--silent",
                "--show-error",
                "--location",
                "--retry",
                "3",
                "--connect-timeout",
                "15",
                "--proto",
                "=https",
                "--tlsv1.2",
                "--output",
                str(installer),
                "https://astral.sh/uv/install.sh",
            ],
            show_output=True,
        )
        if not installer.is_file() or installer.stat().st_size == 0:
            raise RuntimeError("The downloaded uv installer is empty or missing.")

        info("Running the downloaded uv installer...")
        run_command(["sh", str(installer)], show_output=True)

    # The installer normally places uv in ~/.local/bin.
    add_to_path(Path.home() / ".local" / "bin")

    if not is_installed("uv"):
        raise RuntimeError(
            "uv was installed, but could not be found in ~/.local/bin or PATH."
        )

    success("uv is ready")


def install_registry_services(
    development: bool,
    cwd: str | Path | None = None,
) -> None:
    """Offer the services published in the official ARC Registry.

    The registry is the single source of truth for available services. Core
    owns discovery, dependency resolution, metadata validation and installation.
    """
    section("Official ARC Service Catalog")
    info("Loading services from the official ARC Registry...")

    arc_command = ["uv", "run", "arc"] if development else ["arc"]
    run_command(
        [*arc_command, "list", "--native", "--autofix"],
        cwd=cwd,
        show_output=True,
    )



# ---------------------------------------------------------------------------
# ARC Core installation
# ---------------------------------------------------------------------------

def run_first_start(cwd: str | Path | None = None) -> None:
    section("Starting ARC Core for first-time setup")

    info("ARC Core will now run its first-start setup.")
    info("Press Ctrl+C to stop the process.")

    command = (
        ["uv", "run", "arc", "--autofix"]
        if cwd
        else ["arc", "--autofix"]
    )

    run_command(command, cwd=cwd, show_output=True)


def dev_install_core(*, minimal: bool = False) -> None:
    target = Path.cwd() / CORE_DIRECTORY

    if target.exists() or target.is_symlink():
        raise FileExistsError(
            f"Installation directory already exists: {target}"
        )

    section("Cloning ARC Core")

    info(f"Destination: {target}")

    run_command(
        ["git", "clone", CORE_REPOSITORY, str(target)],
        show_output=True,
    )

    success("ARC Core repository cloned")

    section("Installing project dependencies")

    sync_command = ["uv", "sync"]
    if not minimal:
        sync_command.extend(["--extra", "tray"])
    run_command(
        sync_command,
        cwd=target,
        show_output=True,
    )

    success("Project dependencies installed")
    success("Development installation completed")


def production_install_core(*, minimal: bool = False) -> None:
    section("Installing ARC Core")

    install_command = ["uv", "tool", "install"]
    if minimal:
        package_requirement = f"git+{CORE_REPOSITORY}"
    else:
        # uv tool install does not support --extra. Request the project's
        # optional dependency using a PEP 508 direct-reference requirement.
        package_requirement = (
            f"{CORE_PACKAGE_NAME}[tray] @ git+{CORE_REPOSITORY}"
        )
    install_command.append(package_requirement)
    run_command(install_command, show_output=True)

    success("ARC Core installed as a uv tool")

    # Resolve uv's configured executable directory.
    tool_bin = run_command(["uv", "tool", "dir", "--bin"]).strip()

    if tool_bin:
        add_to_path(tool_bin)

    if not is_installed("arc"):
        raise RuntimeError(
            "ARC Core was installed, but the 'arc' command "
            "is not available on PATH."
        )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def confirm(message: str, assume_yes: bool) -> bool:
    if assume_yes:
        info("Confirmation skipped (--yes)")
        return True

    try:
        answer = input(
            f"\n{paint('[CONFIRM]', 'warning', 'bold')} "
            f"{message} [y/N] "
        ).strip().lower()
    except EOFError as exc:
        raise RuntimeError(
            "Interactive confirmation unavailable. "
            "Re-run with --yes to proceed."
        ) from exc

    return answer in {"y", "yes"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arci",
        description="Install ARC-V2 Core for development or as a system tool.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python arci.py                  Install ARC Core as a uv tool\n"
            "  python arci.py --development    Development installation\n"
            "  python arci.py --automatic-deps --yes\n"
        ),
    )

    parser.add_argument(
    "-V", "--version",
    action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "-d", "-dev", "--development",
        action="store_true",
        help="Clone ARC Core and install its development dependencies.",
    )

    parser.add_argument(
        "-a", "-auto", "--automaticdeps", "--automatic-deps",
        dest="automatic_deps",
        action="store_true",
        help="Automatically install missing system dependencies.",
    )

    parser.add_argument(
        "--minimal",
        action="store_true",
        help="Skip optional ARC Core features, including the desktop tray.",
    )

    parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Skip interactive confirmation prompts.",
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored terminal output.",
    )

    return parser


def main() -> int:
    global USE_COLOR

    parser = build_parser()
    args = parser.parse_args()
    
    attach_terminal_input()

    USE_COLOR = (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and not args.no_color
    )

    banner()

    if sys.platform != "linux":
        raise RuntimeError("The ARC-V2 installer currently supports Linux only.")

    section("Checking system dependencies")

    if is_installed("uv"):
        success("Found uv")
    else:
        warning("uv is not installed")

        if not args.automatic_deps:
            raise RuntimeError(
                "uv is required. Re-run with --automatic-deps to install it."
            )

        install_uv(args.automatic_deps)

    ensure_dependency("git", args.automatic_deps)

    if args.minimal:
        info("Minimal mode: optional Core features will be skipped.")
    else:
        info("Default mode: installing ARC Core with the desktop tray.")

    if args.development:
        target = Path.cwd() / CORE_DIRECTORY

        info(f"Development installation target: {target}")

        if not confirm(
            "Proceed with ARC Core development installation?",
            args.yes,
        ):
            warning("Installation cancelled")
            return 0

        dev_install_core(minimal=args.minimal)

    else:
        production_install_core(minimal=args.minimal)


    # Discover and optionally install every service published in the
    # official Registry. The catalogue is owned by Core, not duplicated here.
    core_directory = Path.cwd() / CORE_DIRECTORY if args.development else None
    install_registry_services(
        development=args.development,
        cwd=core_directory,
    )

    # First ARC Core startup
    run_first_start(cwd=core_directory)


if __name__ == "__main__":
    try:
        raise SystemExit(main())

    except KeyboardInterrupt:
        error("Operation interrupted by user")
        raise SystemExit(130)

    except subprocess.CalledProcessError:
        raise SystemExit(1)

    except (RuntimeError, OSError) as exc:
        error(str(exc))
        raise SystemExit(1)
