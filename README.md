# lugtty

**A modern terminal multiplexer: persistent shells, discoverable modes, native floating panes, and an interface that stays out of your way.**

lugtty is a from-scratch terminal multiplexer. A small background server owns your shells and terminal state, while lightweight clients attach, detach, and reattach without stopping your work. Everything is reachable from the keyboard, the mouse, the unified Session Manager, the command palette, and a clean command-line interface.

> **Status:** pre-alpha, Linux/POSIX first. The runtime is functional end to end: real PTYs, VT emulation, tabs, splits, floating panes, themes, mouse support, notifications, and declarative layouts. Session persistence, tmux migration, plugins, and Windows are not implemented yet — see [Current limitations](#current-limitations).

## Why lugtty

- **Your shells survive detach.** The server keeps running; closing or losing a client does not kill your work.
- **Modes are visible.** `Alt+Space` opens Leader mode from every Lugtty-managed mode. The status bar is one restrained single line: mode, Git branch, working directory, flexible tab strip, running-process count, and session name, with small semantic icons and an ASCII fallback. There is no status-bar card, border, hint row, or log row.
- **Floating panes are first-class.** `Leader + f` toggles the active pane between tiled and floating, returning it to its previous split. Move it in Move mode or with the mouse, resize it in Resize mode or from its edges/corners, pin it, hide it, or make it modal — the process and terminal content stay intact.
- **Sessions are manageable.** One Session Manager brings sessions, tabs, panes, and layout files together with keyboard and mouse navigation.
- **Terminal UI that respects your terminal.** Transparent by default, borderless tiled panes on a one-cell shared divider grid, rounded cards only for floating panes and overlays, deterministic pane accent colors, a semantic palette, and restrained Nerd Font icons with an ASCII fallback.
- **Built for automation.** A searchable command palette and a stable JSON-RPC control plane drive the same live state as the UI: sessions, tabs, panes, shell selection, commands, capture, scrollback, search, selection, layouts, notifications, and state snapshots.

## Features

### Multiplexing

- Persistent sessions with multiple tabs and tiled panes.
- Vertical/horizontal splits, directional focus, zoom, resize mode, and pane swapping.
- Rectangulation-based tiled geometry with Zellij-style band propagation: each grid row/column segment resizes independently, and perpendicular resizes rebalance shared bands so the tiling stays hole-free, with the same one-cell divider model shared by rendering, mouse dragging, hit-testing, and PTY sizing.
- A process that exits with code 0 closes its pane automatically (tab/session follow the manual lifecycle); failing exits remain visible with their exit status. Closing the last session detaches clients cleanly and shuts the server down; `main` is not recreated automatically.
- Floating panes with z-order, pin, hide, modal, raise, unified toggle, keyboard movement, and mouse drag/resize.
- Declarative KDL layouts with nested splits, per-pane cwd, shell, commands, and floats.

### Shells and environment

- Uses your login shell: per-pane `shell` override → `default-shell` config → `$SHELL` → `/bin/sh`.
- Inherits the user's environment and runs interactive shells as login shells.
- Works with fish, bash, zsh, sh, and other POSIX shells.
- Per-pane shell overrides from the CLI, protocol, and layouts.

### Discoverable interactive UX

- `Alt+Space` Leader mode (configurable, with optional tmux-style prefix) is reachable directly from Resize, Move, Scroll, Search, Notifications, Session Manager, Palette, and Prompt without pressing Escape first. Locked mode keeps its pass-through contract: the Leader key unlocks to Normal.
- Leader mode keeps accepting actions; its inactivity timeout starts after the first successful action, resets on each subsequent action, and returns to Normal mode automatically. Default: **1200 ms**; set `0` to disable.
- Dedicated persistent **Resize** and **Move** modes.
- **Session Manager**, **Scroll** mode, **Search** mode, **Notifications** history, searchable command palette, command prompt, and locked pass-through mode.
- Full mouse support: click status items/tabs, focus panes, drag dividers, select and copy text, scroll history, drag/resize floats, and pass mouse events through to applications that request them.

### Visual design

- **Transparent by default**: no forced canvas, card, or status-bar background unless you opt in.
- Tiled panes are borderless full-cell terminals separated by the one-cell divider grid; there are no rounded cards around tiled panes. Floating panes and overlays use rounded cards. Pane title/name (rename with `Leader .`), index, and terminal icon remain visible in floating pane headers and in the Session Manager; active pane boundaries are emphasized in bold `border-active`.
- Configurable semantic palette: canvas, foreground, secondary/muted, accent, selection, search and current search match, borders (active/inactive), success/warning/error/info, cards, overlays, menus, notifications, and status bar.
- Dynamic pane accents: deterministic full-circle golden-angle hues derived from pane id, stable across layout/focus changes, distinct for adjacent panes even beyond 360 panes, and overridable with `theme { pane-color "#..." ... }`. Active pane dividers are bold and use `border-active`.
- Configurable border styles: `rounded`, `square`, `heavy`, `ascii`, `none`.
- Restrained single-line status bar: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`; mode/git/process/session carry small semantic icons. The working directory shortens `$HOME` to `~` and truncates from the front while preserving trailing path components. The tab strip uses the flexible middle region, highlights the active tab, and redistributes widths for narrow terminals.
- Centralized Nerd Font icons for semantic context: terminal/pane icon for pane headers and pane rows (not the layout grid icon), branch/dirty for Git, process for running commands, floating marker, selection arrow, notification warning/error/success/info, and action icons in the Session Manager. `icons "ascii"` or `LUGTTY_ICONS=ascii` switches to unambiguous printable ASCII tokens.

### Async context and notifications

- Git branch and dirty indicator for the active pane's working directory, probed asynchronously with caching, invalidation on directory/command changes, detached HEAD support, worktrees, nested repositories, and clean non-git handling.
- Accurate running-command count from PTY foreground process groups and OSC 133 shell marks; idle shells do not count, and shell/helper processes are excluded.
- Internal toast notifications (top-right by default) with configurable corner (`top-right`, `top-left`, `bottom-right`, `bottom-left`), stacking without overlap, auto-dismiss, manual click-to-dismiss, and persistent history open with `N` in Leader mode or the command palette.
- Optional system notifications via `notify-send` (Linux) or `osascript` (macOS).
- Program-completion notifications with command name, duration, exit status, session, tab, and pane context.

### Automation

- JSON-RPC control plane over the local Unix socket with stable error kinds.
- Commands for sessions, tabs, panes, splits, focus, float/tile/zoom, shell overrides, input, commands, capture, scroll, search, layouts, notifications, and full state snapshots.
- `pane.capture` drains pending PTY output before returning text; `--scrollback` includes history.

## Quickstart

Requirements for building: Blood 0.0.28 (`~/.blood/bin/blood`) and Clang 16+ (plus `lld` or `binutils`).

```sh
blood check
blood lint
blood test
blood build
```

Start using it:

```sh
./lugtty                         # auto-start the server and attach to 'main'
./lugtty new dev /tmp            # create a named session
./lugtty a dev                   # attach to 'dev', creating it if missing
./lugtty list                    # readable session list
./lugtty state                   # sessions, tabs, panes, geometry, clients
./lugtty attach dev              # attach interactively
./lugtty shutdown                # stop the background server
```

Common pane and tab commands:

```sh
./lugtty split columns           # split the active pane
./lugtty split --pane 3 rows --ratio 60 'cargo test'
./lugtty focus left
./lugtty float                   # float the active pane in place
./lugtty tile                    # return a floating pane to the tiled layout
./lugtty zoom
./lugtty run 'git status'        # type a command into the active pane
./lugtty send --enter 'echo hi'
./lugtty capture                 # readable pane text
./lugtty capture --scrollback --raw
./lugtty scroll up 5
./lugtty search NEEDLE
./lugtty tab new logs
./lugtty tab close
./lugtty layout apply examples/layouts/dev.kdl
./lugtty layout check examples/layouts/dev.kdl
./lugtty config check examples/lugtty.kdl
```

Short aliases: `a` attach-or-create, `at` attach, `n` new, `ls` list, `st` state, `k` kill, `sp` split, `fo` focus, `fl` float, `ti` tile, `zm` zoom, `se` send, `r` run, `cap` capture, `scr` scroll, `sr` search, `t` tab, `cfg` config, `lay` layout, `nt` notifications, `ntf` notify, `sd` shutdown, `v` version, `h` help.

CLI output is human-readable by default. Errors are written to stderr with non-zero exit status; usage errors return exit code 2.

## Arch Linux / CachyOS packaging

A `lugtty-git` package is provided under `packaging/aur/lugtty-git/`:

- `PKGBUILD` builds the current `main` branch with the pinned Blood 0.0.28 toolchain, installs `/usr/bin/lugtty` and the annotated system example `/etc/lugtty/lugtty.kdl` (tracked as a pacman `backup` file).
- `lugtty.install` prints first-run/upgrade guidance and never writes to user home directories.
- `scripts/setup_lugtty_git.sh` builds a package from the current working-tree snapshot, installs it with `pacman -U`, and resets any running lugtty server so the new binary is used.

```sh
./scripts/setup_lugtty_git.sh
```

The package installs only application files. On first run, `lugtty` creates `${XDG_CONFIG_HOME:-$HOME/.config}/lugtty/lugtty.kdl` from `/etc/lugtty/lugtty.kdl` only if the user config does not exist yet (exclusive create, never overwrite). Package upgrades and server restarts never modify, replace, reset, or delete files in `~/.config/lugtty`; existing layouts and custom configurations are preserved.

## Interactive controls

`Alt+Space` enters Leader mode. From there:

Default bindings mirror the leader-driven Zellij configuration (no default Alt/Ctrl chords are taken from applications; optional direct `bind` entries remain available):

| Key | Action |
|---|---|
| `v` / `s` | Split columns (right) / rows (down) |
| `h` `j` `k` `l` or arrows | Focus pane in direction |
| `Tab` / `;` | Last/previous pane / next pane |
| `z` | Zoom pane |
| `x` / `w` | Close pane / close tab |
| `f` or `e` | Toggle active pane tiled ↔ floating (repeating returns the previous split) |
| `i` / `u` | Pin floating pane / toggle mouse mode |
| `r` / `m` | Persistent Resize / Move mode |
| `.` / `,` | Rename pane / rename tab |
| `t` / `n` / `p` | New tab / next tab / previous tab |
| `[` / `]` | Move tab left / right |
| `1`–`9` | Select tab |
| `b` / `/` | Scroll mode / Search mode |
| `d` / `o` | Detach / Session Manager |
| `a` | Keybinding help |
| `N` / `:` / `?` | Notification history / command prompt / command palette |
| `Ctrl+q` | Quit current session |
| `L` | Lock keyboard pass-through (Leader unlocks) |
| `Esc` or `Enter` | Leave Leader mode |
| `|` / `-` | Legacy split aliases (still accepted) |

The configured Leader key works directly from Resize, Move, Scroll, Search, Notifications, Session Manager, Palette, and Prompt; no intermediate Escape is required. Persistent modes hand over the timeout lifecycle and remain active until `q`/`Esc`/`Enter` or another mode transition.

Persistent modes:

- **Resize mode:** arrows or `h/j/k/l` expand the active pane on that side by moving only the adjacent boundary segment; unrelated grid rows/columns keep their geometry. When a perpendicular resize would break the tiling, the other bands rebalance like Zellij's band solver so shared rows/columns realign and no holes or overlaps appear. At a viewport edge with no neighbor on that side, Increase inverts to shrinking the opposite edge (Zellij behavior); a neighbor blocked by the minimum size is a clean no-op. `=` expands all touching borders and `-` shrinks them. Floating panes grow the named edge, or invert at a viewport edge. `q`/`Esc`/`Enter` exits. Mouse divider dragging uses the same geometry model and gap-cell coordinates.
- **Move mode:** arrows or `h/j/k/l` move a floating pane or swap tiled panes with their neighbour in that direction; `n`/`Tab` and `p` rotate the active tiled pane to the next/previous layout slot. `q`/`Esc`/`Enter` exits.
- **Scroll mode:** arrows/`j/k` scroll history, `d`/`u` half page, `PgUp`/`PgDn` or `Ctrl-B`/`Ctrl-F` page, `g`/`G`/`Home`/`End` top/bottom, `v` start keyboard selection, arrows extend, `y`/`Enter` copy, `/` search, `q`/`Esc` exits.
- **Search mode:** type for incremental search; `Enter`/`Ctrl-N`/Down next match; `Ctrl-P`/Up/`Shift+Tab` previous; `Backspace` edit; `Ctrl-U` clear; `Esc` (or `q` with an empty query) exits.

Mouse:

- Click a tab in the status strip to switch to it; click the mode or session segment to open the Session Manager.
- Click a pane to focus it; drag to select text (copy on release via OSC 52).
- Drag tiled dividers to resize only that boundary segment using the same geometry model and gap-cell coordinates as Resize mode (a 2x2 grid row or column resizes independently, with perpendicular band propagation keeping the partition valid); drag a floating pane's title bar to move it; drag its edges or corners to resize.
- Scroll wheel scrolls history, or is forwarded to applications that enable mouse reporting.

## Command palette

Open the palette with `?` (or `Space`) in Leader mode. It is generated from the same centralized action catalog used to execute commands, so shortcuts and actions stay synchronized. Type to filter by action names and synonyms; `Up`/`Down` navigate, `Enter` executes, `Backspace` edits, `Ctrl-U` clears, and `Esc` closes. The palette distinguishes direct actions, persistent modes, and context-dependent actions (for example floating actions note when a floating pane is required). Searches for `float`, `floating`, `move`, `resize`, `pane`, `split`, `session`, and `tab` return the relevant commands, including toggle floating, Move mode, Resize mode, tile, raise, hide/show, pin/unpin, and modal.

## Session Manager

Open with `o` in Leader mode, through the command palette, or by clicking the status bar's mode or session segment. The Session Manager lists:

- **Sessions** — switch, rename, close, or create a new session.
- **Tabs** — switch, rename, close, or create a new tab.
- **Panes** — focus, rename, split, close, float/tile.
- **Layouts** — apply a discovered layout file or enter a path.
- **Actions** — create, split, rename, close, detach.

New-session validation and duplicate-name errors appear inline in the Session Manager without closing it. The same validation is enforced by the server and JSON-RPC API, so duplicate names can never corrupt or duplicate state.

## Floating panes

- `Leader + f` (`pane.toggle-float`) toggles the active pane: tiled → floating card, repeating returns it to its previous split side and ratio. `e` is an alias for Zellij's embed/floating toggle.
- The lower-level `pane.float` / `lugtty float` floats a pane in place (idempotent if already floating); `pane.tile` / `lugtty tile` returns it to tiled layout.
- `Leader + m` enters persistent Move mode; `Leader + r` enters persistent Resize mode (`h/j/k/l` resize the facing boundary, `=`/`-` grow/shrink all sides).
- Pin (`i`) prevents movement/resizing; hide, modal, and raise are available from the palette.
- Geometry is clamped to the terminal on every resize, with a minimum card size and a degenerate-safe fallback for tiny terminals, so a float cannot disappear off-screen.
- Moving a pane between tiled and floating never replaces its PTY or clears its terminal screen.

## Notifications

Warnings, errors, and program completions appear as internal rounded-card toasts and in Notification history (`N` or the palette). Toasts stack without overlap in the configured corner; clicking one dismisses it. The single-line status bar stays focused on the six requested segments; notification history is available from Leader mode and the palette.

```kdl
notify {
    enabled true
    internal true
    system false           // notify-send / osascript
    completion true
    min-duration 5         // seconds
    duration 4             // toast lifetime; 0 = sticky
    history 20
    position "top-right"   // top-right | top-left | bottom-right | bottom-left
}
```

## Configuration

Config lives at `$XDG_CONFIG_HOME/lugtty/lugtty.kdl` (typically `~/.config/lugtty/lugtty.kdl`). Validate with `lugtty config check`.

```kdl
leader "Alt+Space"
leader-timeout 1200        // ms; starts after the first successful Leader action; 0 = disabled
tmux-prefix "none"         // optional "C-b" prefix compatibility
mouse true
icons "nerd"               // nerd | ascii | auto
default-shell ""           // empty = $SHELL
scrollback 10000
clipboard "osc52"          // osc52 | command | off
status position="bottom"   // bottom | top | hidden

theme "lug-dark" {         // lug-dark | lug-light | auto
    transparent true
    background "#101820"
    foreground "#dbe4ee"
    secondary "#8fa3b8"
    muted "#7d8da0"
    accent "#5fd7c4"
    accent-foreground "#081416"
    selection "#25445c"
    selection-foreground "#ffffff"
    search "#5a4a14"
    search-current "#ffaa00"
    border "#2b3a47"
    border-active "#5fd7c4"
    success "#7ee787"
    warning "#f2c66d"
    error "#ff6b81"
    info "#7aa2f7"
    card "#131b22"
    overlay "#1b2733"
    menu "#1b2733"
    notification "#131b22"
    border-style "rounded" // rounded | square | heavy | ascii | none
    status-background false // default transparent; plain single-row status
    status-bg "#0d131a"
    status-foreground "#dbe4ee"
    status-accent "#5fd7c4"
    // pane-color "#5fd7c4" "#7aa2f7" "#f2c66d" // optional explicit pane accents
}

git {
    enabled true
    refresh 5              // seconds (1..3600)
}

notify {
    position "top-right"
}
```

Colors accept `#rgb`, `#rrggbb`, named colors, `ansi:N`, and `default`. Setting a color implies an opaque background for that region; `transparent true` keeps unspecified regions on the terminal's own background.

The status bar is a single terminal row in this logical order: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`. Mode, git, process, and session segments carry small semantic icons (ASCII tokens when `icons "ascii"`). There is no status card or contextual Leader helper. Pane accents are deterministic full-circle golden-angle hues from the configured accent and stable pane id unless explicit `pane-color` entries are provided; adjacent panes remain visually distinct and colors stay stable across layout and focus changes.

Custom bindings:

```kdl
bind mode="normal" key="Alt+1" action="window.select-1"
bind mode="lug" key="g" action="pane.focus-left"
```

See [`examples/lugtty.kdl`](examples/lugtty.kdl) and [`examples/layouts/dev.kdl`](examples/layouts/dev.kdl).

## Layouts

Layouts are declarative KDL files. `layout apply` opens each declared window as a tab in the session.

```kdl
layout "dev" {
    window "editor" {
        split columns ratio=60 {
            pane title="code" cwd="." shell="/usr/bin/fish"
            split rows ratio=50 {
                pane title="tests" cwd="."
                pane title="logs" run="tail -f /tmp/dev.log"
            }
        }
    }
    window "monitor" {
        pane title="htop" run="htop"
        float title="notes" width=70% height=60% x=15% y=20% {
            pane title="notes" shell="/bin/bash"
        }
    }
}
```

## Session and pane lifecycle

- Creating a duplicate session, or a session with an invalid name (empty, whitespace, `/`, control characters, or over 64 characters), returns a readable error and does not mutate state. This applies equally to CLI `new`, `attach-or-create`, Session Manager prompts, and JSON-RPC calls, including attempts from inside the running session.
- **Nested attach guard:** attach requests from a pane carry the originating server/session identity. Attaching to the same session from inside itself, or creating a session-containment cycle, is rejected with `nested_attach` before any client, geometry, or layout mutation. Attaching to an independent session from inside a pane remains possible; a pane's environment also exposes `LUGTTY_SERVER`, `LUGTTY_SESSION`, and `LUGTTY_PANE`.
- A per-runtime singleton lock (`lugtty.lock`) protects server ownership. Starting a second server exits quietly instead of unlinking or taking over a live server's socket, so concurrent CLI/server startup cannot create orphaned servers or duplicate sessions across servers.
- `attach-or-create` is resolved atomically on the server: existing sessions are reused; missing sessions are created once; concurrent requests cannot create duplicates.
- A process that exits with code 0 automatically closes its pane using the same model lifecycle as manual close: siblings survive, the last pane closes its tab, and the last tab closes its session. Non-zero or signaled exits stay open with their exit status for inspection; completion notifications are preserved.
- When a session closes and other sessions exist, attached clients migrate safely to another session. When the last session closes, clients are detached cleanly (terminal state restored), no `main` session is recreated, and the server releases its PTYs/socket/resources and shuts down after a short grace window that lets a concurrent deliberate new-session/attach-or-create request win.
- A deliberate `new` / `attach-or-create` still starts a fresh server and creates its initial session.
- PTY EOF and `waitpid` visibility are reconciled with a single exit finalizer so completion status and cleanup are not duplicated or lost.

## Current limitations

Not yet implemented:

- Session persistence and resurrection.
- Multi-display per client with independent geometry (clients currently share the session layout; the most recent attach resizes it).
- IME/wide-grapheme composition and a full terminal mouse encoding matrix beyond SGR 1006.
- Protocol event streams and flow-control credits.
- Remote/SSH stdio transport.
- tmux configuration/layout migration and CLI shim.
- Plugins/WASM and agent inbox surfaces.
- Windows ConPTY runtime.
- Command-based clipboard backend (`clipboard "command"` currently behaves like OSC 52).
- Automatic shell-integration installation for OSC 133 completion reporting.

## Performance

Measured with [`scripts/bench.py`](scripts/bench.py) on the same machine under isolated runtime/config dirs: 12-core AMD Ryzen 5 5600G, Linux 7.4.0-6-cachyos, 160×48 benchmark clients, `/bin/sh`, 10,000 scrollback/history lines for all three, 5-run medians for startup and 3-run medians for attach, single-run scenario memory with 0.8 s settle. Blood 0.0.20 (`#46d1449e`; benchmark snapshot before the 0.0.28 toolchain update), tmux 3.8a, zellij 0.46.2, Kitty 0.51.1, `/bin/sh` panes. This is a reproducible sanity benchmark, not a controlled publication-grade benchmark; Zellij is driven through a headless background session plus one pump-controlled PTY client for action-heavy tests.

| Workload / metric | lugtty | tmux 3.8a | zellij 0.46.2 | Winner |
|---|---:|---:|---:|---|
| Cold start (median, ms) | **11.4** | 15.6 | 63.7 | lugtty |
| Attach → alt-screen (median, ms) | **0.71** | 2.64 | 50.63 | lugtty |
| Idle CPU (1×1, over 2 s) | **0.0%** | **0.0%** | **0.0%** | tie (below 0.5% resolution) |
| Idle RSS / PSS (1×1, KiB) | 4,520 / **2,772** | **4,440** / 2,790 | 43,956 / 27,264 | tmux (RSS) |
| Tab create (median, ms) | **0.64** | 2.78 | 11.27 | lugtty |
| Pane split (median, ms) | **1.04** | 2.78 | 11.68 | lugtty |
| Resize step (median, ms) | **0.30** | 1.74 | 8.98 | lugtty |
| Input/command round-trip (median, ms) | **0.30** | 4.38 | 11.71 | lugtty |
| 1×1 RSS / PSS (KiB) | 4,552 / **2,807** | **4,524** / 2,815 | 48,780 / 30,625 | tmux (RSS) |
| 1×2 RSS / PSS (KiB) | 5,420 / 3,675 | **4,552 / 2,840** | 48,192 / 30,094 | tmux |
| 2×4 RSS / PSS (KiB) | 8,324 / 6,578 | **4,536 / 2,884** | 50,800 / 32,733 | tmux |
| 4×4 RSS / PSS (KiB) | 12,156 / 10,409 | **4,532 / 2,878** | 50,588 / 32,610 | tmux |
| 4×8 RSS / PSS (KiB) | 20,732 / 18,982 | **4,576 / 2,920** | 54,728 / 36,471 | tmux |
| 8-pane high-output workload (ms) | **38.5** | 78.2 | 215.9 | lugtty |
| 8-pane workload RSS / PSS (KiB) | 46,876 / 45,129 | **12,680 / 10,905** | 61,016 / 42,834 | tmux |
| 32 MiB bounded child-memory workload (ms) | 41.0 | **29.5** | 47.3 | tmux |

Before/after on the same benchmark after this pass: cold start `11.5 → 11.4 ms`, attach `0.83 → 0.71 ms`, idle RSS `4,788 → 4,520 KiB`, 8-pane high-output `41.2 → 38.5 ms`, resize step `0.30 → 0.30 ms`, bounded-memory workload `40.8 → 41.0 ms` (within run noise). The measured throughput improvement came from throttling foreground-pgrp syscall probes to a 100 ms cadence instead of per output chunk, and edge-only rectangulation divider painting instead of duplicate tree passes; split resizing now updates authoritative pane rectangles directly instead of relayouting the split tree. Small fluctuations in tab/split/input latency are within single-machine run variance.

All scenario RSS/PSS figures use 160×48 clients, `/bin/sh`, scrollback/history 10,000, and a 0.8 s settle after creating the tab/pane layout. Startup is a 5-run median; attach and action latencies are 3-run medians; scaling/heavy/memory rows are single runs intended to expose behavior and bottlenecks, not confidence intervals. The 8-pane high-output workload runs the same external `seq 1 30000; printf marker` command in one 4×2 layout for all three tools and waits until every pane's control API shows its marker; the memory workload runs the same 32 MiB Python child in an existing shell pane and waits for its marker to render. Completion polling uses each tool's own control plane (lugtty JSON-RPC, tmux CLI, Zellij CLI `write-chars`/`send-keys`/`dump-screen`), so control-plane overhead is included consistently and is not a pure VT microbenchmark. The earlier interactive-shell loop workload was removed after finding it measured interactive-shell loop overhead rather than multiplexer throughput.

Interpretation: lugtty has the lowest startup, attach, action/control-plane latency, and 8-pane high-output completion time, with idle CPU indistinguishable from tmux at this resolution. tmux uses the least memory as pane count grows and shows the lowest single-run Python-child time; Zellij uses more idle memory because of its plugin runtime and has the slowest CLI action path. lugtty's main remaining cost is per-pane full-width scrollback storage (RSS rises with pane count), which is the next engineering target; current optimizations (rectangulation geometry without full-tree relayout, one-cell divider spacing with borderless tiled panes, PTY resize only on dimension change, throttled process/cwd/git probes, no status/cwd work for headless RPC servers) keep idle and action overhead low.

## Documentation

- [`docs/ux.md`](docs/ux.md) — user guide: modes, Session Manager, floating panes, Scroll/Search, mouse, notifications, configuration, layouts, and JSON-RPC automation.
- [`scripts/bench.py`](scripts/bench.py) — reproducible benchmark harness for lugtty, tmux, and zellij.
- [`TODO.md`](TODO.md) — execution checklist and verification status.
- [`examples/lugtty.kdl`](examples/lugtty.kdl) — documented config example.
- [`examples/layouts/dev.kdl`](examples/layouts/dev.kdl) — example layout.

## Philosophy

- **Reliability first.** Duplicate requests, closing the last pane, invalid names, terminal resizes, and detached clients must never corrupt state or lose work.
- **Discoverable by default.** Modes are visible; the status bar and Session Manager expose what is available; icons are paired with short labels and work in ASCII.
- **Scriptable to the core.** The UI, CLI, layouts, and automations drive the same server state through one protocol.
- **Lean, not minimal.** Fast, low-memory, native; no terminal-emulator bloat and no plugin VM in the input path.
- **Interoperate.** Importing tmux configuration/layouts and providing a CLI shim are planned, so leaving is as easy as arriving.

## License

MIT OR Apache-2.0 (to be finalized with the first public release).
