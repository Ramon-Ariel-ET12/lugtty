# Lugtty Improvement TODO

Checklist for the core UX, dynamic tiling, lifecycle, performance, and publication pass.
Items are marked complete only after their acceptance tests pass. Blockers are recorded inline.

## Session and process lifecycle

- [x] Close pane automatically on successful process exit (exit code 0), preserving completion notifications.
- [x] Close only the exited pane when siblings exist; close its tab when last pane; close its session when last tab.
- [x] Migrate attached clients to another session when one closes, or detach cleanly and restore terminals when none remain.
- [x] Resolve PTY EOF and waitpid exit status without races; keep failure exits visible.
- [x] Enforce single-server ownership per runtime dir with `lugtty.lock` so concurrent/duplicate server startup cannot unlink or steal a live socket (verified with concurrent `new` race and second-server attempt).
- [x] Auto-shutdown server after last session closes; release PTYs, fds, poll registrations, sockets, and stale socket files.
- [x] Never auto-recreate `main` after final explicit close; still allow deliberate new/attach-or-create to start a server.
- [x] Make last-session shutdown safe against concurrent create/attach requests.
- [x] Test session deletion, last-tab closure, shell exit, external process kill, concurrent creation.
- [x] Identify and terminate verified legacy Lugtty server processes without broad pkill patterns; verify no orphans.

## Terminal and server management

- [x] Preserve existing PTY/VT/server architecture while fixing lifecycle and resource cleanup.
- [x] Ensure attach/detach restores terminal state cleanly after server shutdown.
- [x] Detach all attached clients when last session ends and server exits.
- [x] Remove stale runtime socket files safely and release all owned descriptors.
- [x] Verify no stale runtime sockets or stray servers after tests.

## Status bar

- [x] Remove rounded-card status bar design and Leader-mode contextual helper.
- [x] Render one plain single-line status bar.
- [x] Layout order: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`.
- [x] Left: mode, git branch + dirty marker, active pane cwd (`~` shortened).
- [x] Center: flexible tab strip `index:name`, active tab highlighted, dynamic space distribution, truncation/window sliding.
- [x] Right: running user-process count, session name.
- [x] Truncate cwd preserving tail components (`…/foo/bar`); handle very narrow terminals.
- [x] No autowrap/scrolling; consistent cell-width accounting.
- [x] Status bar click hit-testing matches new layout.
- [x] Add/update unit and Kitty tests for status bar order, narrow widths, updates (order/cwd/git/live Kitty; narrow widths via layout tests).

## Command palette and floating panes

- [x] Build palette from centralized executable action registry so it stays synchronized with keymap/actions.
- [x] Ensure palette discovers all major features; searches for `float`, `floating`, `move`, `resize`, `pane`, `split`, `session`, `tab` return relevant actions.
- [x] Floating search exposes toggle, Move mode, Resize mode, tile, raise, hide/show, pin/unpin, modal.
- [x] Distinguish direct actions, persistent modes, and context-dependent actions; show descriptions and actual shortcuts.
- [x] Search synonyms, context filtering, keyboard navigation, execute, clear selection, empty-result state, no duplicates.
- [x] Simplify floating: `Leader + f` toggles tiled/floating; repeat returns to previous layout.
- [x] Remove redundant `f` vs `F` behavior; keep `Leader + m` Move and `Leader + r` Resize.
- [x] Verify palette commands match actual keybindings and execute correctly.

## Input modes and keybindings

- [x] Make configured Leader key globally accessible from Resize, Move, Scroll, Search, Notifications, Session Manager, Prompt/Palette, and compatible modes without Escape.
- [x] Define clear Leader priority and avoid interpreting Leader chord as mode input.
- [x] Preserve or safely transition previous mode with no stale state.
- [x] Keep locked/pass-through behavior intentional; do not steal normal application keystrokes.
- [x] Preserve leader timeout: default 1200 ms, starts after first successful action, resets after valid actions, `0` disables.
- [x] Add tests for Leader transitions from every supported mode.

## Tiled layout and resizing

- [x] Study Zellij resizing behavior (stacked/directional/adjacent boundaries) and map onto Lugtty's layout model.
- [x] Implement local adjacent-boundary resize: adjust only the directly adjacent pane or subtree across selected boundary; preserve unrelated panes.
- [x] Select the facing adjacent boundary in nested layouts (3-column middle `h`/`l` test) and invert on viewport edges, matching Zellij directional behavior.
- [x] Make h/j/k/l direction semantics consistent and reversible; inverse operation restores geometry when not clamped.
- [x] Enforce one-cell divider geometry consistently in both orientations; no padding gaps, overlap, unused gaps, or fractional coords.
- [x] Keep rounded corners purely visual; geometry stays integer and shared by renderer and PTY sizing.
- [x] Enforce meaningful minimum pane dimensions; never zero-sized or outside terminal; clamp degenerate layouts.
- [x] Preserve viable layouts and stable ratios on terminal resize.
- [x] Support/test 1, 2 horizontal, 2 vertical, 3, 4 grid, 6, 8 panes, nested splits, T-junctions, unequal ratios, narrow/short terminals, rapid split/resize, close-after-resize.
- [x] Implement lightweight resize reversibility for opposite-step resize (ratio boundary model; no layout history needed).
- [x] Use one geometry algorithm for keyboard resize and mouse divider drag; keep PTY sizes in sync.
- [x] Add geometry tests: no overlap, no gaps (apart from 1-cell dividers), area/divider consistency, minimum sizes, direction correctness, reversibility, ratio preservation, terminal resize.
- [x] Verify important layouts in real Kitty (single, nested 3-pane, floating, resized, mouse divider drag; 6/8-pane grid invariants covered by geometry tests).

## Icons and visual system

- [x] Audit current icon usage; reduce icon noise and remove redundant/decorative icons.
- [x] Use semantic icons: grid for tiled panes, terminal for shell/app, git branch, bell, magnifier, arrows; no emoji.
- [x] Keep status bar restrained (plain text, no icons).
- [x] Choose efficient Blood icon representation (centralized static glyph functions with ASCII fallback; no runtime allocation in render paths).
- [x] Preserve Nerd Font glyphs and ASCII fallback; validate cell widths.
- [x] Apply rounded-card system coherently to tiled panes, floats, and overlays; pane cards show pane index/name and semantic icon, with Resize-only divider highlighting.
- [x] Verify JetBrains Mono Nerd Font rendering and ASCII fallback.

## Dynamic color assignment

- [x] Keep semantic configurable palette roles and hex validation.
- [x] Add deterministic pane-color assignment based on stable pane identity; adjacent panes visually distinguishable.
- [x] Keep pane colors stable across layout/focus changes; no random per-render color selection.
- [x] Ensure active pane has clear emphasis and text/border contrast; avoid excessive saturation.
- [x] Support configurable automatic assignment / override via `theme { pane-color ... }`.
- [x] Keep transparent background default; centralize generated colors.
- [x] Add tests for determinism, adjacent distinction, stability, overrides, contrast.

## Benchmarking and documentation

- [x] Record environment (hardware, kernel, tmux, Zellij, Blood, Kitty, shell).
- [x] Build reproducible benchmark script `scripts/bench.py` covering 1x1, 1x2, 2x4, 4x4, 4x8, startup, attach/detach, idle CPU/RSS/PSS, pane/tab/split/resize latency, responsiveness, input latency, scaling.
- [x] Benchmark heavy mixed CPU/memory/output workloads for Lugtty, tmux, and Zellij; separate multiplexer overhead from child process usage.
- [x] Measure and optimize bottlenecks (local split relayout, PTY resize only on dimension change, divider-only gap painting, event-gated context probes, target-only capture drain).
- [x] Add comparison table to README with measured medians/variability, workload context, versions, hardware, methodology.
- [x] Update README features/controls/config/status bar/floating toggle/Move+Resize/global Leader/dynamic colors/limitations.
- [x] Keep `/docs` user-facing only; no internal architecture docs; keep root `TODO.md`.

## Regression testing and publication

- [x] Run `blood check`, `blood lint`, `BLOOD_NO_VERDICT_CACHE=1 blood test`, `blood build` after final edits.
- [x] Run live isolated Kitty/hypr-computer verification: lifecycle, status bar, palette, floats, layouts, keyboard/mouse resize, input modes, icons/colors (narrow-terminal layout covered by automated tests).
- [x] Verify safety: isolated temp dirs/config/sessions, no desktop/Hyprland changes, only kill verified own PIDs.
- [x] Clean up temporary files/processes and verify no orphaned servers.
- [x] Review diff, check for secrets/temp artifacts, update README/TODO, commit with configured identity, push to existing `main`, verify remote commit; no tags/releases/repo recreation.

## Notes

- No blockers.
- Live Kitty coverage: plain status bar order/cwd/git/tabs/process/session, custom transparent theme with explicit pane colors, tiled rounded pane cards with index/name + rename (`.`), searchable palette with floating discovery and execution, global Leader from Resize/Move/Search/Notifications/Session Manager, floating toggle/move/resize, keyboard and mouse tiled resizing with Resize divider highlight, Move-mode rotation (`n`), auto-close on successful pane exit with client migration, failure pane retained plus error toast/history (`N`), inline duplicate-session error, ASCII icon fallback, last-session detach and server shutdown with socket cleanup.
- Coverage limits: 6/8-pane layouts and very narrow terminal rendering were verified by automated geometry/status tests rather than screenshots; scaling, heavy-output and memory benchmark rows are single-run measurements documented in README.
- Benchmark methodology correction: the 8-pane high-output test was changed from an interactive-shell loop (which measured shell loop overhead) to the same external `seq 1 30000` command in a 1-tab 4x2 layout for all three tools, waiting for markers via each control plane; memory workload uses the same 32 MiB Python child in an existing shell pane for all three.
