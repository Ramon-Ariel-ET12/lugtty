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
- [x] Reject same-session and cyclic nested attach requests with `nested_attach` before client/layout mutation, while allowing independent-session attach; carry originating server/session identity in pane environment.
- [x] Test session deletion, last-tab closure, shell exit, external process kill, concurrent creation, nested attach guard.
- [x] Identify and terminate verified legacy Lugtty server processes without broad pkill patterns; verify no orphans.

## Terminal and server management

- [x] Preserve existing PTY/VT/server architecture while fixing lifecycle and resource cleanup.
- [x] Ensure attach/detach restores terminal state cleanly after server shutdown.
- [x] Detach all attached clients when last session ends and server exits.
- [x] Remove stale runtime socket files safely and release all owned descriptors.
- [x] Verify no stale runtime sockets or stray servers after tests.

## Status bar

- [x] Remove rounded-card status bar design and Leader-mode contextual helper.
- [x] Render one single-line status bar without cards or contextual help rows.
- [x] Layout order: `<MODE> | <GIT BRANCH> | <WORKING DIRECTORY> | <TABS> | <RUNNING PROCESSES> | <SESSION>`.
- [x] Left: mode icon/label, git branch/dirty indicator, active pane cwd (`~` shortened).
- [x] Center: flexible tab strip `index:name`, active tab highlighted, dynamic space distribution, truncation/window sliding.
- [x] Right: running user-process icon/count and session icon/name (ASCII fallbacks preserve alignment).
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

- [x] Study Zellij resizing behavior (rectangulation, stacked/directional/adjacent boundaries) and map it onto Lugtty's layout model.
- [x] Replace the guillotine split-tree resize authority with a rectangulation geometry model: each grid row/column segment resizes independently, preserving unrelated panes.
- [x] Propagate perpendicular band constraints like Zellij's `PaneResizer`: sequential horizontal + vertical resizes keep every band filled (shared rows/columns realign instead of leaving overlap/hole cavities), with exact integer repair and fallback.
- [x] Select the facing adjacent boundary segment in nested layouts (3-column middle `h`/`l` test), handle tall-neighbor T-junctions coherently, and invert only at viewport edges, matching Zellij directional behavior.
- [x] Make h/j/k/l direction semantics consistent and reversible; blocked minimums are clean no-ops (never inverted opposite-direction jumps); `=`/`-` grow/shrink touching borders.
- [x] Enforce one-cell divider geometry consistently in both orientations; no padding gaps, overlap, unused gaps, or fractional coords.
- [x] Restore borderless tiled panes on the shared divider grid; keep rounded corners only for floating panes and overlays.
- [x] Enforce meaningful minimum pane dimensions; never zero-sized or outside terminal; clamp degenerate layouts.
- [x] Preserve independent row/column ratios and viable layouts on terminal resize.
- [x] Support/test 1, 2 horizontal, 2 vertical, 3, 4 grid, 6, 8 panes, 2x2/3x2 grids, nested splits, tall-neighbor T-junctions, unequal ratios, narrow/short terminals, rapid split/resize, close-after-resize.
- [x] Implement lightweight resize reversibility (opposite-step returns exact geometry; no layout history needed).
- [x] Use one geometry algorithm and gap-cell coordinate convention for keyboard resize and mouse divider drag (with rebased multi-motion dragging); keep PTY sizes in sync.
- [x] Add geometry tests: no overlap, one-cell dividers, minimum sizes, direction correctness, grid row/column independence, T-junction coherence, reversibility, ratio preservation, jagged terminal relayout, PTY sync.
- [x] Verify important layouts in real Kitty (single, nested 3-pane, 2x2 grid, floating, resized, mouse divider drag; 6/8-pane grid invariants covered by geometry tests).
- [x] Keep declarative layout application initializing non-zero rectangulation geometry and weights from tree ratios (layout apply regression test).

## Icons and visual system

- [x] Audit current icon usage; remove decorative tile/card noise and keep semantic icons.
- [x] Use semantic icons: terminal/pane for pane headers and manager pane rows, floating marker for floats, branch/dirty, process, notification status, selection arrow, manager actions; no emoji.
- [x] Keep status bar restrained with small semantic icons for mode/git/process/session and unambiguous ASCII fallbacks.
- [x] Choose efficient Blood icon representation (centralized static glyph functions with ASCII fallback; no runtime allocation in render paths).
- [x] Preserve Nerd Font glyphs and ASCII fallback; validate cell widths.
- [x] Restore borderless tiled panes with always-on divider lines (old design reused for all modes, not only Resize); keep rounded-card overlays/floats; preserve pane names/indices in float headers and manager rows; active divider highlight is bold.
- [x] Verify JetBrains Mono Nerd Font rendering and ASCII fallback.

## Dynamic color assignment

- [x] Keep semantic configurable palette roles and hex validation.
- [x] Redesign deterministic pane-color assignment with a full-circle golden-angle cycle (no short repeat) and value variation past 360 identities; adjacent panes visually distinguishable.
- [x] Keep pane colors stable across layout/focus changes; no random per-render color selection.
- [x] Ensure active pane has clear emphasis via bold `border-active` dividers and text/background contrast; avoid excessive saturation.
- [x] Support configurable automatic assignment / override via `theme { pane-color ... }`.
- [x] Keep transparent background default; centralize generated colors.
- [x] Add tests for determinism, adjacent distinction, stability, overrides, contrast.

## Benchmarking and documentation

- [x] Record environment (hardware, kernel, tmux, Zellij, Blood, Kitty, shell).
- [x] Build reproducible benchmark script `scripts/bench.py` covering 1x1, 1x2, 2x4, 4x4, 4x8, startup, attach/detach, idle CPU/RSS/PSS, pane/tab/split/resize latency, responsiveness, input latency, scaling.
- [x] Benchmark heavy mixed CPU/memory/output workloads for Lugtty, tmux, and Zellij; separate multiplexer overhead from child process usage.
- [x] Measure and optimize bottlenecks (rectangulation resize without tree relayout, PTY resize only on dimension change, throttled foreground-pgrp probing, edge-only gap divider painting, event-gated context probes, target-only capture drain).
- [x] Add comparison table to README with measured medians/variability, before/after notes, Winner column, workload context, versions, hardware, methodology.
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
- Final verification: `blood check` ok, `blood lint` 0 findings, `BLOOD_NO_VERDICT_CACHE=1 blood test` passes 133/133, `blood build` ok. Unit/integration coverage includes singleton server lock, duplicate-session rejection, same-session/cyclic nested attach guard, protocol origin roundtrip, 2x2/3x2 grid independent row/column resize, sequential horizontal+vertical grid propagation (no holes/overlaps), mouse sequential drag parity, repeated perpendicular stress, nested facing boundary, tall-neighbor T-junctions, minimum-size no-ops, edge inversion, jagged terminal relayout, repeated mouse motion rebasing, PTY/VT sync, layout-apply rect initialization, status icon alignment, full-cycle pane colors, and ASCII fallback.
- Live Kitty coverage (isolated runtime/config): borderless tiled panes on the one-cell divider grid with distinct inactive pane accents and bold active boundary; status bar icons (mode/git/process/session) with branch dirty marker; declarative 2x2 layout plus float with terminal-icon title; nested attach rejection from inside a pane for both `attach dev` and `a dev`; keyboard Resize (`h`) moved only the bottom-row divider while the top row stayed fixed; mouse divider drag moved the same bottom segment across repeated motion while top row stayed fixed; sequential Resize `h` then `k` realigned row heights across the staggered columns and kept the tiling hole-free; server shutdown and cleanup left no stray processes. Previous pass live checks (palette, Session Manager, float toggle/move/resize, notifications/history, lifecycle migration/shutdown, ASCII icons) remain covered by automated tests and earlier isolated Kitty verification.
- Coverage limits: 6/8-pane layouts and very narrow terminal rendering are verified by automated geometry/status tests rather than screenshots; scaling, heavy-output and memory benchmark rows are single-run measurements documented in README.
- Benchmark methodology correction: the 8-pane high-output test runs the same external `seq 1 30000` command in one 4x2 layout for all three tools, waiting for markers via each control plane; memory workload uses the same 32 MiB Python child in an existing shell pane for all three. Final before/after: startup 11.5→11.4 ms, attach 0.83→0.71 ms, idle RSS 4,788→4,520 KiB, heavy 41.2→38.5 ms; memory workload and action latencies are within noise; tmux remains the memory scaling winner.
