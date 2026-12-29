# lugtty

**A modern terminal multiplexer: persistent shells, discoverable modes, native floating panes, and an interface that stays out of your way.**

lugtty is a from-scratch terminal multiplexer. A small background server owns your shells and terminal state, while lightweight clients attach, detach, and reattach without stopping your work. Everything is reachable from the keyboard, the mouse, the unified Session Manager, the command palette, and a clean command-line interface.

> **Status:** pre-alpha, Linux/POSIX first. The runtime is functional end to end: real PTYs, VT emulation, tabs, splits, floating panes, themes, mouse support, notifications, and declarative layouts. Session persistence, tmux migration, plugins, and Windows are not implemented yet — see [Current limitations](#current-limitations).

## Why lugtty

- **Your shells survive detach.** The server keeps running; closing or losing a client does not kill your work.
- **Modes are visible.** `Alt+Space` opens Leader mode. The status bar always shows the current mode, session, tabs, git context, running commands, and notifications. There is no permanent hint row or log noise.
- **Floating panes are first-class.** Float the active pane in place, move it with the keyboard or mouse, resize it from edges and corners, pin it, hide it, make it modal, or tile it back — the process and terminal content stay intact.
- **Sessions are manageable.** One Session Manager brings sessions, tabs, panes, and layout files together with keyboard and mouse navigation.
- **Terminal UI that respects your terminal.** Transparent by default, with rounded Neon-Card styling, a semantic color palette, Nerd Font icons with an ASCII fallback, and a compact single-row status bar.
- **Built for automation.** A stable JSON-RPC control plane drives the same live state as the UI: sessions, tabs, panes, shell selection, commands, capture, scrollback, search, selection, layouts, notifications, and state snapshots.

## Features

### Multiplexing

- Persistent sessions with multiple tabs and tiled panes.
- Vertical/horizontal splits, directional focus, zoom, resize mode, and pane swapping.
- Closing the last pane closes its tab; closing the last tab closes its session and moves attached clients safely to another session (or a fresh `main`).
- Floating panes with z-order, pin, hide, modal, raise, keyboard movement, and mouse drag/resize.
- Declarative KDL layouts with nested splits, per-pane cwd, shell, commands, and floats.

### Shells and environment

- Uses your login shell: per-pane `shell` override → `default-shell` config → `$SHELL` → `/bin/sh`.
- Inherits the user's environment and runs interactive shells as login shells.
- Works with fish, bash, zsh, sh, and other POSIX shells.
- Per-pane shell overrides from the CLI, protocol, and layouts.

### Discoverable interactive UX

- `Alt+Space` Leader mode (configurable, with optional tmux-style prefix).
- Leader mode keeps accepting actions; its inactivity timeout starts after the first successful action, resets on each subsequent action, and returns to Normal mode automatically. Default: **1200 ms**; set `0` to disable.
- Dedicated persistent **Resize** and **Move** modes.
- **Session Manager**, **Scroll** mode, **Search** mode, **Notifications** history, command palette, command prompt, and locked pass-through mode.
- Full mouse support: click status items/tabs, focus panes, drag dividers, select and copy text, scroll history, drag/resize floats, and pass mouse events through to applications that request them.

### Visual design

- **Transparent by default**: no forced canvas, card, or status-bar background unless you opt in.
- Rounded-card styling shared by panes, floats, Session Manager, notifications, menus, prompts, and the status bar.
- Configurable semantic palette: canvas, foreground, secondary/muted, accent, selection, search and current search match, borders (active/inactive), success/warning/error/info, cards, overlays, menus, notifications, and status bar.
- Configurable border styles: `rounded`, `square`, `heavy`, `ascii`, `none`.
- Single-row status bar: mode, session, tabs, git branch + dirty indicator, live running-command count, unread notifications, and Session Manager button.
- Nerd Font icon set by default; `icons "ascii"` or `LUGTTY_ICONS=ascii` switches to ASCII tokens.

### Async context and notifications

- Git branch and dirty indicator for the active pane's working directory, probed asynchronously with caching, invalidation on directory/command changes, detached HEAD support, worktrees, nested repositories, and clean non-git handling.
- Accurate running-command count from PTY foreground process groups and OSC 133 shell marks; idle shells do not count, and shell/helper processes are excluded.
- Internal toast notifications (top-right by default) with configurable corner (`top-right`, `top-left`, `bottom-right`, `bottom-left`), stacking without overlap, auto-dismiss, manual click-to-dismiss, and persistent history.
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
| `f` | Float active pane (or raise if already floating) |
| `F` | Toggle active pane tiled ↔ floating |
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

Persistent modes:

- **Resize mode:** arrows or `h/j/k/l` resize the focused tiled split or floating pane; `Esc` exits.
- **Move mode:** arrows or `h/j/k/l` move a floating pane or swap tiled panes; `Esc` exits.
- **Scroll mode:** arrows/`j/k` scroll history, `PgUp`/`PgDn`, `g`/`G` top/bottom, `v` start keyboard selection, arrows extend, `y`/`Enter` copy, `/` search, `Esc` exits.
- **Search mode:** type for incremental search; `Enter`/`Ctrl-N`/Down next match; `Ctrl-P`/Up/`Shift+Tab` previous; `Backspace` edit; `Ctrl-U` clear; `Esc` exits.

Mouse:

- Click the status bar to open the Session Manager, notification history, or switch tabs; click `+` to create a tab.
- Click a pane to focus it; drag to select text (copy on release via OSC 52).
- Drag tiled dividers to resize; drag a floating pane's title bar to move it; drag its edges or corners to resize.
- Scroll wheel scrolls history, or is forwarded to applications that enable mouse reporting.

## Session Manager

Open with `s` in Leader mode or by clicking the status item. The Session Manager lists:

- **Sessions** — switch, rename, close, or create a new session.
- **Tabs** — switch, rename, close, or create a new tab.
- **Panes** — focus, rename, split, close, float/tile.
- **Layouts** — apply a discovered layout file or enter a path.
- **Actions** — create, split, rename, close, detach.

New-session validation and duplicate-name errors appear inline in the Session Manager without closing it. The same validation is enforced by the server and JSON-RPC API, so duplicate names can never corrupt or duplicate state.

## Floating panes

- `f` / `pane.float` floats the active pane **in place**; repeating it is idempotent.
- `F` toggles the active pane between tiled and floating layouts.
- `pane.tile` / `lugtty tile` returns a floating pane to the tiled layout.
- Pin (`p`) prevents movement/resizing; hide (`v`) hides; modal (`O`) captures focus; raise (`o`) brings a float to front.
- Geometry is clamped to the terminal on every resize, with a minimum card size and a degenerate-safe fallback for tiny terminals, so a float cannot disappear off-screen.
- Moving a pane between tiled and floating never replaces its PTY or clears its terminal screen.

## Notifications

Warnings, errors, and program completions appear as internal Neon-Card toasts and in Notification history (`N`). Toasts stack without overlap in the configured corner; clicking one dismisses it; unread counts appear in the status bar.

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
    status-background false
    status-bg "#0d131a"
    status-foreground "#dbe4ee"
    status-accent "#5fd7c4"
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
- Closing the last pane closes its tab. Closing the last tab closes its session and reattaches affected clients to another session, creating `main` if needed.
- Pane exit status is tracked for completion notifications and state snapshots.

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

## Documentation

- [`docs/ux.md`](docs/ux.md) — user guide: modes, Session Manager, floating panes, Scroll/Search, mouse, notifications, configuration, layouts, and JSON-RPC automation.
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
