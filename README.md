# LaunchLine (Rust)

> [!IMPORTANT]
> **This repository is archived.** LaunchLine's Rust implementation now lives in
> [`rust/`](https://github.com/mikejhill/launchline/tree/main/rust) of the
> [launchline monorepo](https://github.com/mikejhill/launchline), with its full
> history. The crates.io package `launchline` is published from there (tags
> `rust-vX.Y.Z`). File issues and pull requests in that repository.

[![CI](https://github.com/mikejhill/launchline-rust/actions/workflows/ci.yml/badge.svg)](https://github.com/mikejhill/launchline-rust/actions/workflows/ci.yml)
[![Release](https://github.com/mikejhill/launchline-rust/actions/workflows/release.yml/badge.svg)](https://github.com/mikejhill/launchline-rust/actions/workflows/release.yml)

> **Rust rewrite of [LaunchLine](https://github.com/mikejhill/launchline)** —
> shared configuration and keyboard contract. See the
> [Python version](https://github.com/mikejhill/launchline) for the original.

A lightweight terminal launcher for interactive CLI tools. Define your frequently
used commands in a TOML config file, then pick them from a fuzzy-searchable menu
instead of remembering flags and paths.

![LaunchLine Rust: colored launcher, fuzzy search and keyboard navigation](docs/images/launcher.gif)

Captured from the Rust application in its own isolated terminal.
[Capture procedure and raw output](docs/images/captures/README.md).

## Why

Switching between CLI tools — AI assistants, shells, dev utilities — means
remembering commands, flags, working directories, and environment variables.
LaunchLine puts them all in one menu so you press a number or type a few letters
instead.

## Features

- **Nested and dynamic menus** - organize tools into submenus or generate them on demand
- **Fuzzy search** — type matching characters to narrow the list instantly
- **Numbered shortcuts** — press a digit to launch directly
- **Per-entry environment and working directory** — set once, forget forever
- **Auto-restart or exit** — configurable behavior after a tool exits
- **Near-instant startup** — native binary, ~14ms cold start
- **Single binary** — no runtime dependencies, nothing extra to install
- **Auto-generated starter config** — creates `~/.config/launchline/config.toml`
  on first run if no config exists
- **Cross-platform** — source builds validated on Windows x64, Linux x64 and macOS ARM64

### Nested and generated menus

![Static submenu, Back navigation and generated project tools](docs/images/menus.gif)

[Static submenu](docs/images/nested.png) · [Dynamic provider](docs/images/dynamic.png) ·
[Visual comparison and capture evidence](docs/images/captures/visual-review.md)

Images open at full resolution; each animation uses a single column to retain
readability on narrower screens.

## Installation

### Install the native Rust application

Rust releases are published only to crates.io as crate `launchline`:

```sh
cargo install launchline --locked
```

Cargo builds the native executable. The CI-validated build toolchain is Rust 1.99.1;
the installed application does not require Python. Source version tags identify
published crates. GitHub Releases provide release notes, the exact Cargo archive,
checksums and signed provenance; standalone native binary bundles are not produced.

### Build a checkout

```sh
git clone https://github.com/mikejhill/launchline-rust.git
cd launchline-rust
cargo build --release --locked
# Binary: target/release/launchline (launchline.exe on Windows)
```

The separate [Python implementation](https://github.com/mikejhill/launchline) is
installed from PyPI with `pip install launchline`. The former Rust Python-download
wrapper is retained as historical source/test tooling and is not published.
See [release process and registry setup](docs/releasing.md).

## Quick Start

1. Run `launchline`. If no config exists, a starter config is created at
   `~/.config/launchline/config.toml`.
2. Edit the config to add your tools.
3. Run `launchline` again.

Override the config path:

```sh
# CLI flag (highest priority)
launchline --config ~/my-config.toml

# Environment variable
export LAUNCHLINE_CONFIG=~/my-config.toml
launchline
```

Resolution order: `--config` flag > `LAUNCHLINE_CONFIG` env var > default path.

## Configuration Reference

Config file format is [TOML](https://toml.io). The file has an optional
`[settings]` table and either nonempty `[[entries]]` or a root `[provider]`.

### `[settings]`

| Key               | Type   | Default        | Description                                                       |
| ----------------- | ------ | -------------- | ----------------------------------------------------------------- |
| `title`           | string | `"LaunchLine"` | Window/tab title shown while the launcher is active               |
| `banner`          | string | `""`           | Right-aligned header label, also added to the window title        |
| `banner_color`    | string | `"cyan"`       | `red` `green` `yellow` `blue` `magenta` `cyan` `white` `gray`     |
| `on_exit`         | string | `"restart"`    | Behavior after a launched tool exits: `restart` or `exit`         |
| `show_exit`       | bool   | `true`         | Show **Exit** (`0`) at root; submenus always show **Back** (`0`)                |
| `clear_on_launch` | bool   | `true`         | Clear terminal before launching an entry                          |
| `ghost_text`      | bool   | `true`         | Show the highlighted entry name as an autocomplete hint on prompt |
| `numeric_trigger` | bool   | `true`         | Pressing a digit immediately launches the matching entry          |

`refresh_on_return` (boolean, default `false`) in `[settings]` refreshes a
dynamic root when returning from a child menu.

### `[[entries]]`

Each `[[entries]]` table defines a command or a submenu:

| Key                 | Type            | Required | Default | Description                                                    |
| ------------------- | --------------- | -------- | ------- | -------------------------------------------------------------- |
| `name`              | string          | yes      | —       | Display name shown in the menu                                 |
| `command`           | string          | leaf only | —       | Executable to run                                              |
| `args`              | list of strings | no       | `[]`    | Arguments passed to the command                                |
| `description`       | string          | no       | `""`    | Short description shown next to the name                       |
| `working_directory` | string          | no       | —       | Working directory for the subprocess                           |
| `env`               | table           | no       | `{}`    | Extra environment variables (`KEY = "value"`)                  |
| `id`                | string          | no       | `""`    | Stable per-menu identity for refreshed selection |
| `menu`              | table           | no       | -       | Submenu declaration, exclusive with command fields |

### Validation Rules

- A root requires nonempty `[[entries]]` or a `[provider]` declaration.
- Every entry needs `name` and either `command` or `menu`.
- `on_exit` must be `"restart"` or `"exit"`.
- `banner_color` must be one of the eight listed colors.
- `args` must be a list (not a bare string).
- `env` must be a TOML table (not a string or list).
- If `working_directory` does not exist at load time, it is silently reset to
  `None` (a warning is logged).

### Example Config

```toml
[settings]
title = "My Tools"
banner = "MHILL-X1"
banner_color = "yellow"
on_exit = "restart"
show_exit = true
clear_on_launch = true
ghost_text = true
numeric_trigger = true

[[entries]]
name = "GitHub Copilot CLI"
command = "copilot"

[[entries]]
name = "Claude Code"
command = "claude"
description = "Anthropic coding agent"
working_directory = "~/projects"

[[entries]]
name = "PowerShell"
command = "pwsh"
args = ["-NoProfile"]
env = { TERM = "xterm-256color" }
```

### Nested and dynamic menus

Run the checked-in example from the repository root:

```sh
launchline --config examples/menu-demo.toml
```

The provider example uses `python`; set its `command` to your Python executable
if needed. Both implementations accept this same configuration:

```toml
[settings]
title = "LaunchLine menus"

[[entries]]
name = "Development"
description = "Static submenu"
[entries.menu]
title = "Development tools"
[[entries.menu.entries]]
name = "Git version"
command = "git"
args = ["--version"]

[[entries]]
id = "projects"
name = "Projects"
description = "Generated on first visit"
[entries.menu]
title = "Project tools"
refresh_on_return = true
[entries.menu.provider]
command = "python"
args = ["examples/menu_provider.py"]
timeout_seconds = 10
```

The [example provider](examples/menu_provider.py) prints UTF-8 JSON such as:

```json
{"entries":[{"id":"git","name":"Git status","command":"git","args":["status"]}]}
```

Providers run only when their menu is first opened or refreshed. `Ctrl+R` or the
Refresh/Retry row regenerates the current dynamic menu. `refresh_on_return`
refreshes that menu when returning from a child submenu, not from a command.
Back preserves the parent query and selection. `Escape` clears a query first,
then returns to the parent (or exits at root). In every submenu, `0` returns
exactly one level, even during search; no numbered row quits the launcher.
At root, `0` remains Exit when `show_exit` is enabled. `Ctrl+C` quits immediately
from any depth.

A submenu entry cannot also declare `command`, `args`, `env` or
`working_directory`. Each menu has either `entries` or `provider`. For a dynamic
root, replace the root entries with `[provider]` using the same fields.
Providers are trusted executables, invoked with literal argv and closed stdin;
`--check-config` validates declarations without running them. See the
[full contract](docs/menus.md) for provider environment/working directory,
timeouts, caching, limits and failure/retry behavior.

## Usage

| Key           | Action                                    |
| ------------- | ----------------------------------------- |
| `1`–`9`       | Launch entry by number                    |
| `0`           | Back one level in submenus; Exit at root when enabled |
| Type any text | Fuzzy-filter the entry list               |
| `Up` / `Down` | Move highlight                            |
| `Enter`       | Launch highlighted entry                  |
| `Escape`      | Clear filter, then Back (exit at root)     |
| `Ctrl+R`      | Refresh the current dynamic menu           |
| `Backspace`   | Delete last character from filter         |
| `Ctrl+U`      | Clear filter                              |

## Windows Terminal Integration

Add LaunchLine as a Windows Terminal profile to use it as your default launcher.
The `--icon-path` flag prints a usable icon path. If no icon sits beside the
executable, the Cargo-installed application extracts its embedded icon into a
versioned user cache. Paste the printed path into the profile:

```jsonc
// In your Windows Terminal settings.json → profiles.list
{
  "name": "LaunchLine",
  "commandline": "launchline",
  "startingDirectory": "%USERPROFILE%",
  // Run: launchline --icon-path
  "icon": "C:/path/to/launchline/assets/launchline.ico"
}
```

Set it as the default profile to see the launcher every time you open a terminal.

## Development

Mutation campaigns run asynchronously on the default branch. See
[mutation policy, results and durable alerts](docs/mutation-testing.md).

Requires the pinned [Rust](https://rustup.rs/) 1.99.1 toolchain.

```sh
cargo build            # debug build
cargo test             # run tests
cargo fmt --check      # formatting check
cargo clippy -- -D warnings  # lint
```

### Release build (optimized)

```sh
cargo build --release
```

The release profile enables LTO, single codegen unit, and symbol stripping for
optimized native execution. Measured scorer results are recorded below.

## License

MIT

## See Also

- **[LaunchLine (Python)](https://github.com/mikejhill/launchline)** — the
  original Python version. Installable via `pip install launchline`.
  See the compatibility matrix for verified behavior and runtime differences.

## Compatibility and validation

Use `launchline --check-config` to validate configuration without opening the menu.
Set `NO_COLOR` for a selection marker without ANSI color. See the
[compatibility matrix](docs/compatibility.md), [reproducible test and performance
results](docs/validation/report.md), and [release readiness](docs/releasing.md).

Nested menus and optional dynamic providers are described in the
[menu lifecycle and provider contract](docs/menus.md), including Back navigation,
refresh policies, caching, limits and error/retry behavior.

### `[provider]`

The same table is accepted under `entries.menu.provider`. See the
[menu lifecycle and provider contract](docs/menus.md) for nesting, caching,
refresh/back behavior, limits, errors and examples.

| Field               | Type         | Default   | Description                          |
| ------------------- | ------------ | --------- | ------------------------------------ |
| `command`           | string       | required  | Explicit trusted provider executable |
| `args`              | string array | `[]`      | Literal argv                         |
| `env`               | string table | `{}`      | Environment overlay                  |
| `working_directory` | string       | inherited | Provider working directory           |
| `timeout_seconds`   | integer      | `10`      | Deadline from 1 to 300 seconds       |
