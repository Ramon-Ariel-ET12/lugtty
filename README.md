# lugtty

**A modern terminal multiplexer: persistent shells, discoverable modes, native floating panes, and an interface that stays out of your way.**

lugtty is a from-scratch terminal multiplexer. A small background server owns your shells and terminal state, while lightweight clients attach, detach, and reattach without stopping your work. Everything is reachable from the keyboard, the mouse, the unified Session Manager, the command palette, and a clean command-line interface.

> **Status:** pre-alpha, Linux/POSIX first. The runtime is functional end to end: real PTYs, VT emulation, tabs, splits, floating panes, themes, mouse support, notifications, and declarative layouts. Session persistence, tmux migration, plugins, and Windows are not implemented yet — see [Current limitations](#current-limitations).

## Why lugtty

- **Your shells survive detach.** The server keeps running; closing or losing a client does not kill your work.
- **Modes are visible.** `Alt+Space` opens Leader mode from every Lugtty-managed mode. The status bar is a plain single line: mode, Git branch, working directory, flexible tab strip, running-process count, and session name. There is no status-bar card, border, hint row, or log row.
- **Floating panes are first-class.** `Leader + f` toggles the active pane between tiled and floating, returning it to its previous split. Move it in Move mode or with the mouse, resize it in Resize mode or from its edges/corners, pin it, hide it, or make it modal — the process and terminal content stay intact.
- **Sessions are manageable.** One Session Manager brings sessions, tabs, panes, and layout files together with keyboard and mouse navigation.
- **Terminal UI that respects your terminal.** Transparent by default, one-cell tiled divider geometry, rounded cards for floating panes and overlays, deterministic pane accent colors, a semantic palette, and restrained Nerd Font icons with an ASCII fallback.
- **Built for automation.** A searchable command palette and a stable JSON-RPC control plane drive the same live state as the UI: sessions, tabs, panes, shell selection, commands, capture, scrollback, search, selection, layouts, notifications, and state snapshots.

## Features

### Multiplexing

- Persistent sessions with multiple tabs and tiled panes.
- Vertical/horizontal splits, directional focus, zoom, resize mode, and pane swapping.
- One-cell divider geometry shared by rendering and PTY sizing; local boundary resizing adjusts only panes sharing the selected divider and supports reversible steps.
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
- Tiled panes share a one-cell divider grid with no nested card borders or extra padding; floating panes and overlays use rounded cards.
- Configurable semantic palette: canvas, foreground, secondary/muted, accent, selection, search and current search match, borders (active/inactive), success/warning/error/info, cards, overlays, menus, notifications, and status bar.
- Dynamic pane accents: deterministic, stable per pane id, visually distinguishable for adjacent panes, derived from the configured accent or overridden with `theme { pane-color "#..." ... }`.
- Configurable border styles: `rounded`, `square`, `heavy`, `ascii`, `none`.
- Plain single-line status bar: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`; the working directory shortens `$HOME` to `~` and truncates from the front while preserving trailing path components. The tab strip uses the flexible middle region, highlights the active tab, and redistributes widths for narrow terminals.
- Restrained Nerd Font icons for semantic context (grid for tiled layouts, terminal for shells, etc.); `icons "ascii"` or `LUGTTY_ICONS=ascii` switches to ASCII tokens.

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

Requirements for building: Blood 0.0.20 (`~/.blood/bin/blood`) and Clang 16+.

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

## Interactive controls

`Alt+Space` enters Leader mode. From there:

| Key | Action |
|---|---|
| `\|` / `-` | Split columns / rows |
| `h` `j` `k` `l` or arrows | Focus pane in direction |
| `Tab` / `Shift+Tab` | Next / previous pane |
| `z` | Zoom pane |
| `f` | Toggle active pane tiled ↔ floating (repeating returns the previous split) |
| `r` / `m` | Persistent Resize / Move mode |
| `[` / `/` | Scroll mode / Search mode |
| `n` / `,` | New tab / rename tab |
| `t` | Rename pane |
| `s` | Session Manager |
| `N` | Notification history |
| `x` / `X` | Close pane / close tab |
| `:` / `?` | Command prompt / command palette |
| `d` / `L` | Detach / lock keyboard pass-through |
| `Esc` | Leave Leader mode |

The configured Leader key works directly from Resize, Move, Scroll, Search, Notifications, Session Manager, Palette, and Prompt; no intermediate Escape is required. Persistent modes hand over the timeout lifecycle and remain active until `Esc`/`Enter` or another mode transition.

Persistent modes:

- **Resize mode:** arrows or `h/j/k/l` move the selected tiled boundary (`Left`/`Up` moves it left/up, `Right`/`Down` moves it right/down; the opposite key restores the previous geometry) or resize a floating pane; `Esc` exits.
- **Move mode:** arrows or `h/j/k/l` move a floating pane or swap tiled panes; `Esc` exits.
- **Scroll mode:** arrows/`j/k` scroll history, `PgUp`/`PgDn`, `g`/`G` top/bottom, `v` start keyboard selection, arrows extend, `y`/`Enter` copy, `/` search, `Esc` exits.
- **Search mode:** type for incremental search; `Enter`/`Ctrl-N`/Down next match; `Ctrl-P`/Up/`Shift+Tab` previous; `Backspace` edit; `Ctrl-U` clear; `Esc` exits.

Mouse:

- Click a tab in the status strip to switch to it; click the mode or session segment to open the Session Manager.
- Click a pane to focus it; drag to select text (copy on release via OSC 52).
- Drag tiled dividers to resize using the same geometry model as Resize mode; drag a floating pane's title bar to move it; drag its edges or corners to resize.
- Scroll wheel scrolls history, or is forwarded to applications that enable mouse reporting.

## Command palette

Open the palette with `?` (or `Space`) in Leader mode. It is generated from the same centralized action catalog used to execute commands, so shortcuts and actions stay synchronized. Type to filter by action names and synonyms; `Up`/`Down` navigate, `Enter` executes, `Backspace` edits, `Ctrl-U` clears, and `Esc` closes. The palette distinguishes direct actions, persistent modes, and context-dependent actions (for example floating actions note when a floating pane is required). Searches for `float`, `floating`, `move`, `resize`, `pane`, `split`, `session`, and `tab` return the relevant commands, including toggle floating, Move mode, Resize mode, tile, raise, hide/show, pin/unpin, and modal.

## Session Manager

Open with `s` in Leader mode, through the command palette, or by clicking the status bar's mode or session segment. The Session Manager lists:

- **Sessions** — switch, rename, close, or create a new session.
- **Tabs** — switch, rename, close, or create a new tab.
- **Panes** — focus, rename, split, close, float/tile.
- **Layouts** — apply a discovered layout file or enter a path.
- **Actions** — create, split, rename, close, detach.

New-session validation and duplicate-name errors appear inline in the Session Manager without closing it. The same validation is enforced by the server and JSON-RPC API, so duplicate names can never corrupt or duplicate state.

## Floating panes

- `Leader + f` (`pane.toggle-float`) toggles the active pane: tiled → floating card, repeating returns it to its previous split side and ratio.
- The lower-level `pane.float` / `lugtty float` floats a pane in place (idempotent if already floating); `pane.tile` / `lugtty tile` returns it to tiled layout.
- `Leader + m` enters persistent Move mode; `Leader + r` enters persistent Resize mode (move the pointer-starting boundary with arrows/`h/j/k/l`).
- Pin (`p`) prevents movement/resizing; hide (`v`) hides; modal (`O`) captures focus; raise (`o`) brings a float to front.
- Geometry is clamped to the terminal on every resize, with a minimum card size and a degenerate-safe fallback for tiny terminals, so a float cannot disappear off-screen.
- Moving a pane between tiled and floating never replaces its PTY or clears its terminal screen.

## Notifications

Warnings, errors, and program completions appear as internal rounded-card toasts and in Notification history (`N` or the palette). Toasts stack without overlap in the configured corner; clicking one dismisses it. The plain status bar stays focused on the six requested segments; notification history is available from Leader mode and the palette.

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

The status bar is a plain terminal row in this exact order: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`. There is no status card or contextual Leader helper. Pane accents are deterministic from the configured accent and pane id unless explicit `pane-color` entries are provided; adjacent panes remain visually distinct and colors stay stable across layout and focus changes.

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

- Creating a duplicate session, or a session with an invalid name (empty, whitespace, `/`, control characters, or over 64 characters), returns a readable error and does not mutate state.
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

Measured with [`scripts/bench.py`](scripts/bench.py) on the same machine under isolated runtime/config dirs: 12-core AMD Ryzen 5 5600G, Linux 7.4.0-6-cachyos, 160×48 benchmark clients, `/bin/sh`, 10,000 scrollback/history lines for all three, 5-run medians for startup and 3-run medians for attach, single-run scenario memory with 0.8 s settle. Blood 0.0.20, tmux 3.8a, zellij 0.46.2, Kitty shell environment. This is a reproducible sanity benchmark, not a controlled publication-grade benchmark; Zellij is driven through a headless background session plus one pump-controlled PTY client for action-heavy tests.

| Workload / metric | lugtty | tmux 3.8a | zellij 0.46.2 |
|---|---:|---:|---:|
| Cold start (median, ms) | **11.4** | 15.7 | 63.8 |
| Attach → alt-screen (median, ms) | **0.82** | 3.29 | 51.39 |
| Idle CPU (1×1, over 2 s) | **0.0%** | 0.0% | 0.5% |
| Idle RSS / PSS (1×1, KiB) | 4,484 / 2,764 | 4,448 / 2,792 | 44,416 / 23,933 |
| Tab create (median, ms) | **0.66** | 3.04 | 12.17 |
| Pane split (median, ms) | **0.96** | 2.98 | 11.21 |
| Resize step (median, ms) | **0.33** | 1.76 | 9.19 |
| Input/command round-trip (median, ms) | **0.40** | 4.71 | 12.23 |
| 1×1 RSS / PSS (KiB) | 4,472 / 2,752 | 4,468 / 2,812 | 49,208 / 27,530 |
| 1×2 RSS / PSS (KiB) | 5,340 / 3,604 | 4,480 / 2,824 | 49,752 / 28,151 |
| 2×4 RSS / PSS (KiB) | 8,104 / 6,363 | 4,580 / 2,863 | 51,024 / 29,536 |
| 4×4 RSS / PSS (KiB) | 12,104 / 10,359 | 4,560 / 2,839 | 52,784 / 31,420 |
| 4×8 RSS / PSS (KiB) | 20,624 / 18,876 | 4,612 / 2,951 | 53,104 / 31,315 |
| 8-pane CPU+output mixed workload (ms) | 1000.7 | 97.8 | **67.8** |
| 8-pane mixed workload multiplexer RSS / PSS (KiB) | 58,476 / 56,746 | 16,460 / 14,679 | 54,480 / 32,725 |
| 32 MiB bounded child-memory workload (ms) | 40.9 | 28.5 | **26.3** |

All scenario RSS/PSS figures use 160×48 clients, `/bin/sh`, scrollback/history 10,000, and a 0.8 s settle after creating the tab/pane layout. Startup is a 5-run median; attach and action latencies are 3-run medians; scaling/heavy rows are single runs intended to expose behavior and bottlenecks, not confidence intervals. The 8-pane mixed workload runs 8 concurrent busy-loop + 20,000-line output commands across two 4-pane tabs (Zellij: eight concurrent blocking command panes in a background session); the memory workload allocates 32 MiB in a Python child and measures only the multiplexer process.

Interpretation: lugtty has the lowest startup, attach, CLI-action/control-plane latency, and idle CPU, while tmux uses the least memory as pane count grows. Zellij uses more idle memory because of its plugin runtime but wins the concurrent CPU/output workload; lugtty's current tiled-pane scrollback/VT processing and full-width scrollback cell storage are the main heavy-load bottlenecks. The geometry and rendering optimizations in this pass (local split relayout, PTY resize only on dimension change, divider-only painting, event-gated context probes) reduce unnecessary work but do not claim to beat tmux/Zellij on every workload.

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
