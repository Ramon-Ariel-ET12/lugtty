# lugtty User Guide

This guide covers the interactive interface, configuration, layouts, and automation surface. For the feature overview and quickstart, see the [README](../README.md).

## Modes

### Normal mode

Typing goes straight to the focused pane. `Alt+Space` (configurable with `leader`) enters Leader mode from every Lugtty-managed mode, without pressing Escape first. Direct bindings and `tmux-prefix` are optional.

### Leader mode

The configured Leader key is globally reachable from Resize, Move, Scroll, Search, Notifications, Session Manager, Palette, and Prompt. Entering Leader clears stale overlay/query/prompt state and starts without a timeout clock. Locked mode remains an intentional pass-through exception: Leader unlocks to Normal.

Leader mode stays open across multiple actions. Its inactivity timeout starts only after the first successful action, resets on each subsequent action, and returns to Normal mode automatically.

- Default timeout: `1200` ms (`leader-timeout 1200`).
- Set `leader-timeout 0` to disable automatic exit.
- `Esc` exits immediately.
- An unrecognized sequence exits predictably and clears pending input.
- Incomplete multi-byte sequences wait for more input; the timeout clears them when it expires.

Actions that enter a persistent mode (`Resize`, `Move`, `Scroll`, `Search`, `Session Manager`, `Notifications`, `Prompt`, `Palette`) hand over control to that mode and are not affected by the Leader timeout.

Default Leader bindings mirror the local Zellij configuration (`Alt+Space` leader; no default Alt/Ctrl application chords are intercepted):

| Key | Action |
|---|---|
| `v` / `s` | Split columns (right) / split rows (down); `\|` / `-` remain legacy aliases |
| `h` `j` `k` `l` / arrows | Focus pane directionally |
| `Tab` / `;` | Last/previous pane / next pane |
| `z` | Zoom pane |
| `f` or `e` | Toggle active pane tiled ↔ floating (repeating restores the previous split side/ratio); `e` matches Zellij's embed/floating toggle |
| `i` | Pin/unpin floating pane |
| `u` | Toggle mouse mode |
| `r` | Enter persistent Resize mode |
| `m` | Enter persistent Move mode |
| `.` / `,` | Rename pane / rename tab |
| `t` | New tab |
| `n` / `p` | Next / previous tab |
| `[` / `]` | Move tab left / right |
| `1`–`9` | Select tab |
| `b` / `/` | Enter Scroll mode / Search mode |
| `d` / `o` | Detach / open Session Manager |
| `a` | Keybinding help |
| `N` | Open Notification history |
| `:` / `?` | Command prompt / command palette |
| `x` / `w` | Close pane / close tab |
| `Ctrl+q` | Quit current session |
| `L` | Lock keyboard pass-through (Leader unlocks) |
| `Esc` or `Enter` | Leave Leader mode |

Hide, modal, raise, tile, and notifications palette actions remain available through the command palette. User `bind` entries can override any default; `bind mode="normal" ...` adds direct chords without changing the defaults.

### Tiled panes and pane names

Tiled panes are borderless full-rectangle terminals separated by the one-cell shared divider grid (the original pre-card layout restored after rounded tiled cards caused geometry/rendering regressions). Floating panes and overlays alone use rounded cards. Active pane divider boundaries are emphasized in bold `border-active`; inactive dividers use deterministic pane accents. Pane names/OSC titles and indices remain editable with `Leader .`/`,` and are shown in floating pane headers and Session Manager pane rows with the terminal/pane icon; pane identity and name survive split, float/tile, move, rotation, and terminal resize.

### Resize mode

Persistent until `q`/`Esc`/`Enter`; the configured Leader key also switches directly to Leader mode. Arrows or `h/j/k/l` expand the active pane on that side by moving only the adjacent boundary segment (e.g. in a 3-column layout `Left` on the middle pane grows it toward the left; in a 2x2 grid a bottom-row resize leaves the top row untouched). Perpendicular resizes rebalance shared bands like Zellij's band solver so realigning rows/columns keep the partition complete with no holes or overlaps. At a viewport edge with no neighbor on that side, Increase inverts to shrinking the opposite edge (Zellij behavior); a neighbor blocked by minimum size is a clean no-op. `=` grows all touching borders and `-` shrinks them. Floating panes grow the named edge, or invert at a viewport edge. One-cell divider geometry and gap-cell pointer coordinates are shared with mouse divider dragging (dragging repeatedly tracks the same segment). The status bar shows `RESIZE`.

### Move mode

Persistent until `q`/`Esc`/`Enter`; the configured Leader key also switches directly to Leader mode. Arrows or `h/j/k/l` move a focused floating pane (2 columns per horizontal step, 1 row per vertical step) or swap focused tiled panes with their neighbour in that direction. `n`/`Tab` rotates the active tiled pane to the next layout slot; `p` moves it to the previous slot. Pinned floats report that they are pinned. The status bar shows `MOVE`.

### Scroll mode

Enter with `b` in Leader mode, the palette, or mouse wheel scrolling.

- Arrows / `j` `k`: scroll by line
- `d` / `u`: half page down/up
- `PgDn`/`Ctrl-F` and `PgUp`/`Ctrl-B`: page
- `g` / `G` / `Home` / `End` / `Ctrl-G`: top/bottom
- `v`: start keyboard selection; arrows extend; `y` or `Enter` copies via OSC 52
- `/`: switch to Search
- `q` / `Esc`: clear selection or exit and reset scroll

The status mode indicator shows `SCROLL`; history offset/selection state is retained in the pane/selection model.

### Search mode

Enter with `/` in Leader mode. Type to search incrementally across visible rows and history.

- `Enter`, `Ctrl-N`, Down, `Tab`: next match
- `Ctrl-P`, Up, `Shift+Tab`: previous match
- `Backspace`: edit query
- `Ctrl-U`: clear query
- `Esc` (or `q` when the query is empty): exit

Matches are highlighted with `search` and the current match with `search-current`; search highlighting is isolated to the connection that initiated it. The status mode indicator shows `SEARCH`.

### Locked mode

Use `L` in Leader mode to pass keys through without normal bindings. `Alt+Space` returns to Normal mode.

## Session Manager

Open with `o` in Leader mode, through the command palette, or by clicking the mode/session segment in the status bar.

The single Session Manager replaces separate tabs/sessions/layouts menus:

- **Sessions** section: switch, rename, close, create.
- **Tabs** section: switch, rename, close, create.
- **Panes** section: focus, rename, split, close, float/tile.
- **Layouts** section: discovered layout files and a path prompt.
- **Actions**: new session, new tab, split columns/rows, rename, close, detach.

Keyboard: `j`/`k` or arrows move, `Enter` activate/open, `x` close, `r` rename, `n` new session, `t` new tab, `p` split columns, `o` split rows, `d` detach, `Esc` close.
Mouse: click rows, sections, and actions; click outside to close.

Creating a session with an existing or invalid name shows an inline error in the footer and keeps the Session Manager open. The server enforces the same rules, so duplicate creation never mutates state.

## Floating panes

- `Leader + f` (or `e`) / `pane.toggle-float`: toggles the active pane between tiled and floating. Repeating returns it to its previous split side and ratio; the pane id, PTY process, scrollback, and contents are preserved.
- `lugtty float` / `pane.float`: lower-level float-in-place action (idempotent if already floating).
- `lugtty tile` / `pane.tile`: explicitly return a floating pane to the tiled layout; already tiled panes stay tiled.
- `Leader + m` enters persistent Move mode; `Leader + r` enters persistent Resize mode.
- Pin (`i`) is in Leader mode; hide, modal, and raise are available from the palette. `u` toggles mouse mode.
- Move a float with Move mode arrows or by dragging its title bar.
- Resize a float with Resize mode or by dragging its edges/corners.
- Geometry is constrained on creation, movement, resizing, and terminal resize: floats stay fully inside the terminal with a minimum card size (clamped for tiny terminals) so the title bar is always reachable.
- Converting between tiled and floating keeps the same pane id, PTY process, scrollback, and terminal contents.
- Additional floats can still be created by declarative layouts.

## Command palette

Open with `?` or `Space` in Leader mode. The palette is built from the centralized executable action catalog, so actions and displayed shortcuts stay synchronized.

- Search filters by action title, description, synonyms, and shortcut. Queries such as `float`, `floating`, `move`, `resize`, `pane`, `split`, `session`, and `tab` return the relevant actions.
- Floating search exposes toggle floating, float-in-place, return to tiled, Move mode, Resize mode, raise, hide/show, pin/unpin, and modal.
- Entries are labelled `direct`, `mode` (persistent interaction), or `context`; context actions note when a floating pane is required.
- `Up`/`Down` navigate, `Enter` executes, `Backspace` edits the query, `Ctrl-U` clears it, `Esc` closes; an unmatched query shows a clear empty state.

## Status bar

One single-line terminal row, positioned top or bottom (`status position="bottom"`), or hidden (`hidden`) for zero chrome. There is no card, rounded container, decorative background, or Leader helper; icons are restrained and semantic (mode, Git branch/dirty, process, session) with ASCII fallbacks.

The exact logical order is:

```text
<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>
```

- Left: current mode icon/label (`NORMAL`, `LEADER`, `RESIZE`, `MOVE`, `SCROLL`, `SEARCH`, `MANAGER`, `NOTIFS`, `PROMPT`, `LOCKED`), Git branch/dirty indicator (omitted outside repos or when Git is disabled), and the active pane's working directory. `$HOME` is shortened to `~`; long paths truncate from the front (`…/last/components`) to keep trailing components.
- Center: tab strip `index:name`, active tab highlighted, occupying the flexible middle region. Widths are distributed dynamically; narrow terminals keep the active tab accessible and clip gracefully.
- Right: running user-process icon/count and session icon/name.
- Missing segments drop in priority order on narrow terminals; no segment can overflow the terminal width or trigger autowrap/scrolling. Clicking a tab switches to it; clicking the mode or session segment opens the Session Manager.

## Notifications

Warnings, errors, and program completions are delivered as internal rounded-card toasts and stored in history. There is no inline warning/log row and no hint row under the status bar.

- Default position: `top-right`; configure `top-right`, `top-left`, `bottom-right`, `bottom-left`.
- Up to three toasts stack in the configured corner without overlap; they respect the status bar and hide while overlays are open.
- Click a toast to dismiss it.
- Auto-dismiss after `notify.duration` seconds (`0` = sticky); expiry marks the notification read.
- Open history with `N` in Leader mode or through the command palette.
- History overlay: `j`/`k` navigate, `d`/Delete dismiss, `c` clear all, `Esc` close.
- Completion reports include command/program name, duration, exit status, session, tab, pane title and id.
- Filter short commands with `notify.min-duration` (seconds).
- System notifications are opt-in (`notify.system true`) and use `notify-send --app-name=lugtty` on Linux or `osascript` on macOS.
- Duplicate identical notifications within a short window are coalesced.

## Mouse and clipboard

- Click the status mode/session segments to open the Session Manager and tab labels to switch tabs.
- Click a pane to focus it.
- Drag inside a pane to select; release copies via OSC 52 (`clipboard "osc52"`).
- Drag tiled dividers to resize only the boundary segment under the pointer using the same rectangulation/band-propagation/minimum-size model as Resize mode; each grid row/column resizes independently, and perpendicular resizes rebalance shared bands so the tiling stays hole-free.
- Drag a float title bar to move; drag sides/corners to resize.
- Wheel scrolls terminal history, or passes through to applications that enable mouse reporting (`1000/1002/1006` modes). Coordinates are translated into the pane's inner grid.
- Menus, Session Manager, and Notification history capture the pointer while open; clicking outside closes them.

## Shells and environment

New panes resolve their shell in order:

1. Per-pane `shell` override (`--shell` on CLI, `shell` parameter on split/tab/new, layout `shell=...`).
2. `default-shell` in config.
3. `$SHELL`.
4. `/bin/sh`.

Interactive panes start as login shells (`-l`). The environment is inherited from the server with `TERM=xterm-256color`, `COLORTERM=truecolor`, `TERM_PROGRAM=lugtty`, `SHELL`, and `LUGTTY`/`LUGTTY_PANE`/`LUGTTY_SESSION`/`LUGTTY_SERVER` markers. Attaching to the same session from inside itself (or a cyclic nested session) is rejected with `nested_attach` before mutating clients or layout; attaching to an independent session remains allowed.

## Git and running commands

- The active pane's working directory is resolved from the live shell process, falling back to the pane model cwd.
- Git probing is asynchronous and cached; it re-runs on directory change, command completion, or `git.refresh` seconds. A detached `/bin/sh` helper runs `git rev-parse`, `symbolic-ref` (falling back to short SHA for detached HEAD), and `git status --porcelain`. Non-repositories clear the indicator. Worktrees and nested repositories use the pane directory's `--show-toplevel`.
- Running count uses PTY foreground process group (`tcgetpgrp`) and OSC 133 marks when available. Idle interactive shells do not count, new panes start idle, shell helper/infrastructure processes are excluded, and command panes count while alive.

## Configuration reference

Config path: `$XDG_CONFIG_HOME/lugtty/lugtty.kdl` (default `~/.config/lugtty/lugtty.kdl`).

Top-level keys:

| Key | Default | Notes |
|---|---|---|
| `theme` | `"lug-dark"` | `lug-dark`, `lug-light`, `auto` |
| `leader` | `"Alt+Space"` | CHORD spec; `C-Space` is SSH-safe |
| `leader-timeout` | `1200` | ms; `0` disables auto-exit; starts after first successful action |
| `tmux-prefix` | `"none"` | optional tmux-style prefix, e.g. `"C-b"` |
| `mouse` | `true` | mouse reporting and hit-testing |
| `icons` | `"nerd"` | `nerd`, `ascii`, `auto`; `LUGTTY_ICONS` overrides |
| `default-shell` | `""` | empty = `$SHELL` |
| `scrollback` | `10000` | history lines per pane |
| `clipboard` | `"osc52"` | `osc52`, `command`, `off` |
| `status` | `position="bottom"` | `bottom`, `top`, `hidden` |
| `layouts_dir` | `""` | extra layout directory |

Theme block keys:

- `transparent` (default `true`)
- Canvas/text: `background`/`bg`, `foreground`/`fg`, `secondary`, `muted`
- Accent and states: `accent`, `accent-foreground`/`accent-fg`, `success`, `warning`, `error`, `info`
- Selection and search: `selection`, `selection-foreground`/`selection-fg`, `search`, `search-current`
- Surfaces: `surface`, `card`/`card-background`, `overlay`/`overlay-background`, `menu`/`menu-background`, `notification`/`notification-background`, `shadow`
- Pane accents: `pane-color` / `pane-colors` takes one or more hex/name colors; without overrides accents are generated deterministically with a full-circle golden-angle hue from `accent` and stable pane id (with value variation past 360 identities), stable across layout/focus changes and distinct for adjacent panes; active dividers are bold and use `border-active`.
- Borders: `border`, `border-active`, `border-style` (`rounded`, `square`, `heavy`, `ascii`, `none`)
- Status: `status-background`, `status-bg`/`status-background-color`, `status-foreground`, `status-accent`

Colors accept `#rgb`, `#rrggbb`, color names, `ansi:N`, and `default`. Invalid colors and out-of-range numbers produce line-numbered config errors.

Notification block (`notify` or `notifications`): `enabled`, `internal`, `system`, `completion`, `min-duration`, `duration`, `history`, `position`.

Git block (`git`): `enabled`, `refresh` (1–3600 seconds).

Custom bindings:

```kdl
bind mode="normal" key="Alt+1" action="window.select-1"
bind mode="lug" key="g" action="pane.focus-left"
```

Run `lugtty config check [path]` to validate and print the effective summary.

## Layouts

Layouts are KDL files with windows and nested splits:

```kdl
layout "dev" {
    window "editor" {
        split columns ratio=60 {
            pane title="code" cwd="."
            split rows ratio=50 {
                pane title="tests" cwd="."
                pane title="logs" run="tail -f /tmp/dev.log"
            }
        }
        float title="notes" width=70% height=60% x=15% y=20% {
            pane title="notes" shell="/bin/bash"
        }
    }
}
```

Widths/heights/positions support cells or percentages. `run` runs argv directly (`run-shell` runs a shell command). Per-pane `shell` overrides the default shell. `lugtty layout check <path>` validates with line numbers; `lugtty layout apply <path> [session]` opens the windows as tabs.

## CLI

Run `lugtty help` for grouped usage. All commands print readable output; errors go to stderr and return non-zero (usage errors return 2).

| Command | Aliases | Purpose |
|---|---|---|
| `attach-or-create [session]` | `a` | Attach, creating the session atomically if missing |
| `attach [session]` | `at` | Attach to an existing session (creates `main` when none exist) |
| `new [--shell PATH] [name] [cwd]` | `n` | Create a session |
| `list` | `ls` | List sessions |
| `state` | `st` | Show sessions, tabs, panes, geometry, clients |
| `kill <session>` | `k` | Kill a session |
| `split [--pane ID] [--shell PATH] [--ratio N] <columns\|rows> [command]` | `sp` | Split a pane |
| `focus <left\|right\|up\|down>` | `fo` | Focus pane directionally |
| `float [--pane ID]` | `fl` | Float active/specified pane in place |
| `tile [--pane ID]` | `ti` | Tile a floating pane |
| `zoom [--pane ID]` | `zm` | Toggle zoom |
| `send [--pane ID] [--enter] TEXT...` | `se` | Send literal input |
| `run [--pane ID] COMMAND...` | `r` | Type command and press Enter |
| `capture [--pane ID] [--scrollback] [--raw]` | `cap` | Read pane text |
| `scroll [--pane ID] <dir> [lines]` | `scr` | Scroll history |
| `search [--pane ID] QUERY...` | `sr` | Search pane history |
| `tab new\|next\|prev\|close\|select N\|rename NAME` | `t` | Tab management |
| `layout check <path>\|apply <path> [session]` | `lay` | Validate/apply layouts |
| `config check [path]` | `cfg` | Validate config |
| `notifications [--clear]` | `nt` | Show/clear notification history |
| `notify [--kind TYPE] TITLE [body]` | `ntf` | Send test/integration notification |
| `shutdown` | `sd` | Stop the server |
| `version` / `help` | `v` / `h` | Version / help |

## JSON-RPC automation

The server exposes a local NDJSON JSON-RPC 2.0 control plane on the same Unix socket used by clients (`$XDG_RUNTIME_DIR/lugtty/lugtty.sock`, fallback `/tmp/lugtty-$UID/lugtty.sock`). Errors carry stable `kind` strings (`bad_json`, `unknown_method`, `invalid_state`, `not_found`, `invalid_param`, `duplicate_session`, `invalid_session_name`, and others). Every UI action has a corresponding RPC method, including `session.create`, `session.attach-or-create`, `tab.new`, `pane.split`, `pane.float`, `pane.tile`, `pane.capture`, `pane.scroll`, `pane.search`, `pane.select`, `pane.copy`, `layout.apply`, and `notifications.list`.

Session creation is validated and duplicate-checked on the server before any allocation; attach-or-create resolution is atomic, and closing the last pane/tab propagates through session lifecycle and client reattachment. A process exiting successfully with code 0 closes its pane automatically; failing exits stay visible. Closing the final session detaches clients cleanly and shuts the server down without recreating `main`; deliberate `new` / `attach-or-create` still starts a fresh server and creates its initial session.

## Current limitations

Session persistence/resurrection, per-client independent display geometry, remote/SSH stdio transport, tmux config/layout migration and CLI shim, plugins/WASM, Windows ConPTY runtime, command clipboard backend, IME/wide-grapheme composition, legacy X10 mouse reports, and automatic OSC 133 shell integration installation are not yet implemented.
