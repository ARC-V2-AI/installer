# ARCI — ARC V2 Installer

ARCI bootstraps **ARC V2 Core** on Linux and then offers the official service catalog published by the ARC Registry. It deliberately does not maintain a second hard-coded list of service repositories.

## Quick installation

The bootstrap script downloads the installer over HTTPS and runs it locally:

```bash
curl -fsSL https://raw.githubusercontent.com/ARC-V2-AI/installer/main/install.sh | bash
```

> **Security note:** Piping a remote script directly to a shell means you execute the code served by that repository at that moment. For a more inspectable setup, download the script first, review it, and then run it:
>
> ```bash
> curl -fsSLo install.sh https://raw.githubusercontent.com/ARC-V2-AI/installer/main/install.sh
> less install.sh
> bash install.sh
> ```

The bootstrap downloads `arci.py` over HTTPS with curl's HTTPS-only protocol restriction, TLS 1.2 minimum, connection timeout and retry settings. The downloaded Python file is checked for non-empty content before execution. This is transport protection, not a cryptographic signature or checksum verification; use reviewed commits/releases for high-assurance deployments.

## Installation modes

The interactive bootstrap offers:

1. **User / Production** — install ARC Core as a `uv` tool.
2. **Development** — clone ARC Core into the current working directory and install its development dependencies.

The default installation includes the ARC system tray and its Qt dependency. Other optional Core extras remain excluded unless explicitly selected by the user. Use `--minimal` to skip all optional Core extras, including the tray. This can be useful on headless servers.

It also asks whether missing system dependencies should be installed automatically. This can require `sudo`.

```bash
# Production (default)
bash install.sh

# Development checkout
bash install.sh --development

# Install missing system dependencies automatically
bash install.sh --automatic-deps

# Minimal install (no tray or optional Core extras)
bash install.sh --minimal

# Direct Python installer equivalent
python arci.py --minimal

# Non-interactive minimal installation
bash install.sh --automatic-deps --minimal --yes
```

## Requirements

- Linux (the currently supported platform)
- Python 3.11 or newer
- Bash, curl and Python 3 for the bootstrap
- Git and uv for ARCI/Core
- One supported package manager for automatic system dependency installation:
  - apt-get
  - dnf
  - pacman
  - zypper

ARCI can install missing `uv` when `--automatic-deps` is enabled. Package installation may require administrator privileges.

## Official ARC service catalog

After installing Core, ARCI opens the official service catalog through Core's Forge CLI:

```bash
arc list --native
arc install <service-id>
```

The catalog comes from [ARC-V2-AI/registry](https://github.com/ARC-V2-AI/registry). Forge validates each catalog entry against the service's `[tool.arc.service]` metadata, resolves declared ARC-service dependencies, asks for approval before installing missing dependencies, and records the resolved source commit in `~/arc/arc.lock`.

The installer does not duplicate service IDs, repository URLs or descriptions. Newly published Registry entries become discoverable through Core without an installer code change.

The catalog selection requires an interactive terminal. In non-interactive mode ARCI installs Core and skips optional service selection. Inference models and their model-specific configuration are installed/configured separately; ARCI does not download model weights.

## Initial setup

ARCI runs Core's first-start setup after installation:

```bash
arc --autofix
```

In development mode:

```bash
uv run arc --autofix
```

## Development

```bash
git clone https://github.com/ARC-V2-AI/installer.git
cd installer
python arci.py --help
python arci.py --version
```

ARCI currently reports version `0.1.2`. The bootstrap and Python installer should be changed together when their options, download source, or handoff contract changes.

## Related projects

- [ARC V2 Core](https://github.com/ARC-V2-AI/core) — system boot, Forge, Pulse and service lifecycle.
- [Service Runner](https://github.com/ARC-V2-AI/service-runner) — common service runtime contract.
- [Registry](https://github.com/ARC-V2-AI/registry) — official service catalog and metadata schemas.
- [ARC V2 Documentation](https://arc-v2-ai.github.io/ARC-V2-Docs/) — architecture, setup, operations and developer guides.

## Status

ARCI is under active development. Review the repository README and release history before using it on a machine whose configuration or data must remain unchanged.
