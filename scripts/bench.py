#!/usr/bin/env python3
"""Reproducible multiplexer benchmark: lugtty vs tmux vs zellij.

Uses isolated runtime/config/socket directories only. Never touches an existing
server or the caller's Zellij session. Reports medians of repeated runs and
server-process RSS/PSS/CPU. Run from the repository root.
"""
import json
import os
import pty
import select
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
import fcntl
import struct
import termios
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LUGTTY = str(ROOT / "lugtty")
BASE = Path(f"/tmp/lugtty-bench-{os.getpid()}")
HZ = os.sysconf("SC_CLK_TCK")
SHELL = "/bin/sh"
DIM_COLS, DIM_ROWS = 160, 48

cleanup_items = []
ALL_APPS = []


def run(cmd, env=None, timeout=15, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE):
    res = subprocess.run(cmd, env=env, text=True, timeout=timeout,
                         stdout=stdout, stderr=stderr)
    if check and res.returncode != 0:
        raise RuntimeError(f"{cmd}: rc={res.returncode} err={res.stderr}")
    return res


def wait_for(pred, timeout=5.0, step=0.01):
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if pred():
            return True
        time.sleep(step)
    return False


def read_rss_pss(pid):
    rss = 0
    try:
        for line in open(f"/proc/{pid}/status"):
            if line.startswith("VmRSS:"):
                rss = int(line.split()[1])
    except OSError:
        pass
    pss = 0
    try:
        for line in open(f"/proc/{pid}/smaps_rollup"):
            if line.startswith("Pss:"):
                pss = int(line.split()[1])
    except OSError:
        pass
    return rss, pss


def read_cpu_ticks(pid):
    try:
        parts = open(f"/proc/{pid}/stat").read().split()
        return int(parts[13]) + int(parts[14])
    except OSError:
        return 0


def find_pid_environ(marker):
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            env = open(p / "environ", "rb").read().split(b"\0")
            if any(marker.encode() in e for e in env):
                cmd = open(p / "cmdline", "rb").read().replace(b"\0", b" ")
                if b"__server" in cmd or b"--server" in cmd or b"zellij" in cmd:
                    return int(p.name)
        except OSError:
            continue
    return None


class App:
    def __init__(self, name):
        self.name = name
        self.pid = None
        self.cleanup = []

    def rss_pss(self):
        if not self.pid:
            return 0, 0
        return read_rss_pss(self.pid)

    def close(self):
        for fn in reversed(self.cleanup):
            try:
                fn()
            except Exception:
                pass
        self.cleanup = []


def track(app):
    ALL_APPS.append(app)
    return app


def lugtty_env(tag):
    base = BASE / f"lug-{tag}"
    shutil.rmtree(base, ignore_errors=True)
    (base / "rt").mkdir(parents=True)
    (base / "cfg" / "lugtty").mkdir(parents=True)
    (base / "cfg" / "lugtty" / "lugtty.kdl").write_text(
        'default-shell "/bin/sh"\nscrollback 10000\nicons "ascii"\ngit {\n    enabled false\n}\n'
        'notify {\n    completion false\n    internal false\n}\n')
    env = dict(os.environ)
    env["XDG_RUNTIME_DIR"] = str(base / "rt")
    env["XDG_CONFIG_HOME"] = str(base / "cfg")
    for k in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_PANE_ID", "ZELLIJ_SESSION_ID"):
        env.pop(k, None)
    cleanup_items.append(base)
    return base, env


def tmux_env(tag):
    base = BASE / f"tmx-{tag}"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    env = dict(os.environ)
    env["XDG_RUNTIME_DIR"] = str(base)
    for k in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_PANE_ID", "ZELLIJ_SESSION_ID"):
        env.pop(k, None)
    cleanup_items.append(base)
    return base, env


def zellij_env(tag):
    base = BASE / f"zj-{tag}"
    shutil.rmtree(base, ignore_errors=True)
    for sub in ("sock", "cfg", "data", "cache", "rt", "zcfg"):
        (base / sub).mkdir(parents=True)
    (base / "zcfg" / "config.kdl").write_text(
        "simplified_ui true\nshow_startup_tips false\nshow_release_notes false\n")
    env = dict(os.environ)
    env["ZELLIJ_SOCKET_DIR"] = str(base / "sock")
    env["ZELLIJ_CONFIG_DIR"] = str(base / "zcfg")
    env["XDG_RUNTIME_DIR"] = str(base / "rt")
    env["XDG_CONFIG_HOME"] = str(base / "cfg")
    env["XDG_DATA_HOME"] = str(base / "data")
    env["XDG_CACHE_HOME"] = str(base / "cache")
    for k in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_PANE_ID", "ZELLIJ_SESSION_ID"):
        env.pop(k, None)
    cleanup_items.append(base)
    return base, env


def lug_sock(base):
    return str(base / "rt" / "lugtty" / "lugtty.sock")


def lug_rpc(base, method, params=None):
    req = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        req["params"] = params
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect(lug_sock(base))
    s.sendall((json.dumps(req) + "\n").encode())
    data = b""
    while b"\n" not in data:
        chunk = s.recv(65536)
        if not chunk:
            break
        data += chunk
    s.close()
    doc = json.loads(data.split(b"\n", 1)[0])
    if "error" in doc:
        raise RuntimeError(f"lugtty rpc {method}: {doc['error']}")
    return doc.get("result")


def start_lugtty(tag, with_session=True):
    app = App("lugtty")
    base, env = lugtty_env(tag)
    app.base, app.env = base, env
    # Start server
    p = subprocess.Popen([LUGTTY, "__server"], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    app.pid = p.pid
    app.proc = p
    if not wait_for(lambda: os.path.exists(lug_sock(base)), 5):
        raise RuntimeError("lugtty socket never appeared")
    if with_session:
        res = lug_rpc(base, "session.create", {"name": "bench", "cwd": "/tmp", "shell": ""})
        app.session = res["session"]
        app.window = res["window"]
        app.pane = res["pane"]
    def shutdown():
        try:
            lug_rpc(base, "server.shutdown", {})
        except Exception:
            try:
                os.kill(app.pid, signal.SIGTERM)
            except Exception:
                pass
        try:
            p.wait(timeout=1.5)
        except Exception:
            p.kill()
    app.cleanup.append(shutdown)
    return track(app)


def tmux(tag, env, *args, check=False):
    no_pipe = bool(args) and args[0] in ("new-session", "kill-server", "start-server")
    return run(["tmux", "-L", f"lugttybench-{os.getpid()}-{tag}", "-f", "/dev/null"] + list(args), env=env, check=check,
               stdout=subprocess.DEVNULL if no_pipe else subprocess.PIPE,
               stderr=subprocess.DEVNULL if no_pipe else subprocess.PIPE)


def start_tmux(tag, with_session=True):
    app = App("tmux")
    base, env = tmux_env(tag)
    app.base, app.env, app.socket = base, env, f"lugttybench-{os.getpid()}-{tag}"
    if with_session:
        tmux(tag, env, "new-session", "-d", "-s", "bench", "-x", str(DIM_COLS), "-y", str(DIM_ROWS), SHELL, check=True)
        tmux(tag, env, "set-option", "-g", "default-shell", SHELL, check=True)
        tmux(tag, env, "set-option", "-g", "history-limit", "10000", check=True)
        pid_out = tmux(tag, env, "display-message", "-p", "#{pid}", check=True).stdout.strip()
        app.pid = int(pid_out)
    def shutdown():
        try:
            tmux(tag, env, "kill-server")
        except Exception:
            pass
        if app.pid:
            try:
                os.kill(app.pid, signal.SIGTERM)
            except Exception:
                pass
    app.cleanup.append(shutdown)
    return track(app)


def zellij(tag, env, *args, check=False):
    no_pipe = "--create-background" in args or (args and args[0] in ("kill-session", "delete-session"))
    return run(["zellij"] + list(args), env=env, check=check,
               stdout=subprocess.DEVNULL if no_pipe else subprocess.PIPE,
               stderr=subprocess.DEVNULL if no_pipe else subprocess.PIPE)


def zellij_action(tag, env, *args):
    last = None
    for _ in range(8):
        r = zellij(tag, env, *args, check=False)
        if r.returncode == 0:
            return r
        last = r
        if "Tab not found" not in (r.stderr or ""):
            break
        time.sleep(0.02)
    raise RuntimeError(f"zellij action {args}: rc={last.returncode} err={last.stderr}")


class PtyClient:
    def __init__(self, cmd, env):
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", DIM_ROWS, DIM_COLS, 0, 0))
        self.proc = subprocess.Popen(cmd, env=env, stdin=slave, stdout=slave, stderr=slave,
                                     start_new_session=True)
        os.close(slave)
        self.stop = False
        self.thread = threading.Thread(target=self._drain, daemon=True)
        self.thread.start()

    def _drain(self):
        while not self.stop:
            try:
                r, _, _ = select.select([self.master], [], [], 0.1)
                if r:
                    os.read(self.master, 65536)
            except OSError:
                break

    def close(self):
        self.stop = True
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
        except Exception:
            try:
                self.proc.terminate()
            except Exception:
                pass
        try:
            self.proc.wait(timeout=0.5)
        except Exception:
            self.proc.kill()
        try:
            os.close(self.master)
        except Exception:
            pass


def start_zellij(tag, with_session=True, attach_client=False):
    app = App("zellij")
    base, env = zellij_env(tag)
    app.base, app.env, app.tag = base, env, tag
    app.client = None
    if with_session:
        # Keep the background session's initial shell alive.
        zellij(tag, env, "attach", "--create-background", "bench", "--", SHELL, check=True)
        if not wait_for(lambda: "bench" in zellij(tag, env, "list-sessions", "-n").stdout, 5):
            raise RuntimeError("zellij session did not start")
        app.pid = find_pid_environ(str(base / "sock"))
        if attach_client:
            app.client = PtyClient(["zellij", "--session", "bench", "attach"], env)
            time.sleep(0.4)
    def shutdown():
        if app.client:
            app.client.close()
            app.client = None
        try:
            zellij(tag, env, "kill-session", "bench")
        except Exception:
            pass
        if app.pid:
            try:
                os.kill(app.pid, signal.SIGTERM)
            except Exception:
                pass
    app.cleanup.append(shutdown)
    return track(app)


def pty_attach_ms(cmd, env, timeout=3.0):
    master, slave = pty.openpty()
    # set window size
    import fcntl, struct, termios
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", DIM_ROWS, DIM_COLS, 0, 0))
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, env=env, stdin=slave, stdout=slave, stderr=slave,
                         start_new_session=True)
    os.close(slave)
    seen = b""
    got = None
    try:
        end = t0 + timeout
        while time.perf_counter() < end:
            r, _, _ = select.select([master], [], [], 0.05)
            if not r:
                continue
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            seen += chunk
            if b"\x1b[?1049h" in seen or b"\x1b[?47h" in seen:
                got = (time.perf_counter() - t0) * 1000
                break
    finally:
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except Exception:
            try:
                p.terminate()
            except Exception:
                pass
        try:
            p.wait(timeout=0.5)
        except Exception:
            p.kill()
        try:
            os.close(master)
        except Exception:
            pass
    return got


def create_lug_scenario(tabs, panes):
    app = start_lugtty(f"sc-{tabs}x{panes}")
    app.pane_ids = [app.pane]
    t0 = time.perf_counter()
    tab_panes = [[app.pane]]
    for ti in range(1, tabs):
        res = lug_rpc(app.base, "window.new", {"session": app.session, "name": f"t{ti+1}"})
        tab_panes.append([res["pane"]])
        app.pane_ids.append(res["pane"])
    for pids in tab_panes:
        base_pid = pids[0]
        if panes >= 2:
            r = lug_rpc(app.base, "pane.split", {"pane": base_pid, "axis": "columns", "ratio": 50})
            left, right = base_pid, r["pane"]
            app.pane_ids.append(right)
            if panes == 4:
                a = lug_rpc(app.base, "pane.split", {"pane": left, "axis": "rows", "ratio": 50})["pane"]
                b = lug_rpc(app.base, "pane.split", {"pane": right, "axis": "rows", "ratio": 50})["pane"]
                app.pane_ids += [a, b]
            elif panes == 8:
                r2 = lug_rpc(app.base, "pane.split", {"pane": left, "axis": "columns", "ratio": 50})
                l1, l2 = left, r2["pane"]
                r3 = lug_rpc(app.base, "pane.split", {"pane": right, "axis": "columns", "ratio": 50})
                r1, r2b = right, r3["pane"]
                app.pane_ids += [l2, r2b]
                for pid in (l1, l2, r1, r2b):
                    np = lug_rpc(app.base, "pane.split", {"pane": pid, "axis": "rows", "ratio": 50})["pane"]
                    app.pane_ids.append(np)
            elif panes > 2:
                for _ in range(panes - 2):
                    np = lug_rpc(app.base, "pane.split", {"pane": base_pid, "axis": "rows", "ratio": 50})["pane"]
                    app.pane_ids.append(np)
    time.sleep(0.8)
    rss, pss = app.rss_pss()
    return app, (time.perf_counter() - t0) * 1000, rss, pss


def tmux_scenario(tag, tabs, panes):
    app = start_tmux(tag)
    app.pane_ids = []
    t0 = time.perf_counter()
    def build_window(target, count):
        first = target
        app.pane_ids.append(first)
        if count >= 2:
            r = tmux(tag, app.env, "split-window", "-t", first, "-h", "-P", "-F", "#{pane_id}", SHELL, check=True)
            right = r.stdout.strip()
            app.pane_ids.append(right)
            if count == 4:
                a = tmux(tag, app.env, "split-window", "-t", first, "-v", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                b = tmux(tag, app.env, "split-window", "-t", right, "-v", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                app.pane_ids += [a, b]
            elif count == 8:
                r2 = tmux(tag, app.env, "split-window", "-t", first, "-h", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                r3 = tmux(tag, app.env, "split-window", "-t", right, "-h", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                app.pane_ids += [r2, r3]
                for pid in (first, r2, right, r3):
                    np = tmux(tag, app.env, "split-window", "-t", pid, "-v", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                    app.pane_ids.append(np)
            else:
                for _ in range(count - 2):
                    np = tmux(tag, app.env, "split-window", "-t", first, "-v", "-P", "-F", "#{pane_id}", SHELL, check=True).stdout.strip()
                    app.pane_ids.append(np)
    first0 = tmux(tag, app.env, "display-message", "-p", "-t", "bench:0", "#{pane_id}", check=True).stdout.strip()
    build_window(first0, panes)
    for ti in range(1, tabs):
        r = tmux(tag, app.env, "new-window", "-d", "-t", "bench", "-P", "-F", "#{window_id} #{pane_id}", SHELL, check=True)
        wid, pid = r.stdout.strip().split()
        build_window(pid, panes)
    tmux(tag, app.env, "select-window", "-t", "bench:0")
    time.sleep(0.8)
    rss, pss = app.rss_pss()
    return app, (time.perf_counter() - t0) * 1000, rss, pss


def zellij_scenario(tag, tabs, panes):
    app = start_zellij(tag, attach_client=True)
    t0 = time.perf_counter()
    try:
        # Session starts with one tab and one shell pane.
        for ti in range(tabs):
            if ti > 0:
                zellij_action(tag, app.env, "--session", "bench", "action", "new-tab", "-n", f"t{ti+1}", "--", SHELL)
            # create panes in active tab
            for pi in range(panes - 1):
                direction = "right" if pi % 2 == 0 else "down"
                zellij_action(tag, app.env, "--session", "bench", "action", "new-pane", "-d", direction, "--", SHELL)
        time.sleep(0.8)
        pid = app.pid or find_pid_environ(str(app.base / "sock"))
        app.pid = pid
        rss, pss = (read_rss_pss(pid) if pid else (0, 0))
    finally:
        pass
    return app, (time.perf_counter() - t0) * 1000, rss, pss


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    results = {}
    env_info = {
        "kernel": os.uname().release,
        "machine": os.uname().machine,
        "cpus": os.cpu_count(),
        "blood": run([os.path.expanduser("~/.blood/bin/blood"), "--version"]).stdout.strip(),
        "tmux": run(["tmux", "-V"]).stdout.strip(),
        "zellij": run(["zellij", "--version"]).stdout.strip(),
        "kitty": run(["kitty", "--version"]).stdout.splitlines()[0].strip() if shutil.which("kitty") else "n/a",
        "shell": SHELL,
    }
    results["env"] = env_info

    # Cold startup (unique isolated runtime per run).
    starts = {"lugtty": [], "tmux": [], "zellij": []}
    for _ in range(5):
        t = time.time_ns()
        t0 = time.perf_counter()
        app = start_lugtty(f"cold-{t}")
        starts["lugtty"].append((time.perf_counter() - t0) * 1000)
        app.close()
        tag = f"cold-{t}"
        base, env = tmux_env(tag)
        t0 = time.perf_counter()
        tmux(tag, env, "new-session", "-d", "-s", "c", SHELL, check=True)
        starts["tmux"].append((time.perf_counter() - t0) * 1000)
        tmux(tag, env, "kill-server")
        tagz = f"coldz-{t}"
        basez, envz = zellij_env(tagz)
        t0 = time.perf_counter()
        zellij(tagz, envz, "attach", "--create-background", "cold", "--", SHELL, check=True)
        starts["zellij"].append((time.perf_counter() - t0) * 1000)
        zellij(tagz, envz, "kill-session", "cold")
    results["startup_ms_median"] = {k: round(statistics.median(v), 1) for k, v in starts.items()}
    results["startup_ms_values"] = {k: [round(x, 1) for x in v] for k, v in starts.items()}

    # Idle 1x1 metrics and attach latency.
    idle = {}
    attach = {}
    for name in ("lugtty", "tmux", "zellij"):
        tag = f"idle-{name}"
        if name == "lugtty":
            app = start_lugtty(tag)
        elif name == "tmux":
            app = start_tmux(tag)
        else:
            app = start_zellij(tag)
        time.sleep(1.0)
        tick0 = read_cpu_ticks(app.pid)
        t0 = time.perf_counter()
        time.sleep(2.0)
        dt = time.perf_counter() - t0
        tick1 = read_cpu_ticks(app.pid)
        rss, pss = app.rss_pss()
        idle[name] = {
            "rss_kb": rss,
            "pss_kb": pss,
            "cpu_pct": round(((tick1 - tick0) / HZ) / dt * 100, 3),
        }
        if name == "lugtty":
            cmd = [LUGTTY, "attach", "bench"]
        elif name == "tmux":
            cmd = ["tmux", "-L", app.socket, "-f", "/dev/null", "attach", "-t", "bench"]
        else:
            cmd = ["zellij", "--session", "bench", "attach"]
        vals = []
        for _ in range(3):
            ms = pty_attach_ms(cmd, app.env)
            if ms is not None:
                vals.append(ms)
        attach[name] = round(statistics.median(vals), 2) if vals else None
        app.close()
    results["idle"] = idle
    results["attach_ms_median"] = attach

    # Pane/tab/resize/input latency on fresh instances.
    latency = {}
    # lugtty: JSON socket for pane.resize (no CLI resize subcommand); CLI for tab/split.
    app = start_lugtty("lat-lug")
    tab_times, split_times, resize_times, input_times = [], [], [], []
    for i in range(5):
        t0 = time.perf_counter()
        lug_rpc(app.base, "window.new", {"session": app.session, "name": f"lat{i}"})
        tab_times.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        lug_rpc(app.base, "pane.split", {"pane": None, "axis": "columns", "ratio": 50})
        split_times.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        lug_rpc(app.base, "pane.resize", {"pane": None, "direction": "left", "step": 1})
        resize_times.append((time.perf_counter() - t0) * 1000)
    for i in range(3):
        marker = f"LUG_LAT_{i}"
        t0 = time.perf_counter()
        lug_rpc(app.base, "pane.run", {"pane": None, "command": f"echo {marker}"})
        while True:
            r = lug_rpc(app.base, "pane.capture", {"pane": None, "scrollback": False})
            if marker in r["text"]:
                break
            time.sleep(0.002)
        input_times.append((time.perf_counter() - t0) * 1000)
    latency["lugtty"] = {"tab_ms": statistics.median(tab_times), "split_ms": statistics.median(split_times),
                         "resize_ms": statistics.median(resize_times), "input_ms": statistics.median(input_times)}
    app.close()

    app = start_tmux("lat-tmx")
    tab_times, split_times, resize_times, input_times = [], [], [], []
    for i in range(5):
        t0 = time.perf_counter()
        r = tmux("lat-tmx", app.env, "new-window", "-d", "-t", "bench", "-P", "-F", "#{window_id}", SHELL, check=True)
        wid = r.stdout.strip()
        tab_times.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        tmux("lat-tmx", app.env, "split-window", "-t", wid, "-h", SHELL, check=True)
        split_times.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        tmux("lat-tmx", app.env, "resize-pane", "-t", wid, "-R", "1", check=True)
        resize_times.append((time.perf_counter() - t0) * 1000)
    for i in range(3):
        marker = f"TMX_LAT_{i}"
        t0 = time.perf_counter()
        target = tmux("lat-tmx", app.env, "display-message", "-p", "-t", "bench:0", "#{pane_id}", check=True).stdout.strip()
        tmux("lat-tmx", app.env, "send-keys", "-t", target, f"echo {marker}", "Enter", check=True)
        while True:
            out = tmux("lat-tmx", app.env, "capture-pane", "-p", "-t", target).stdout
            if marker in out:
                break
            time.sleep(0.002)
        input_times.append((time.perf_counter() - t0) * 1000)
    latency["tmux"] = {"tab_ms": statistics.median(tab_times), "split_ms": statistics.median(split_times),
                       "resize_ms": statistics.median(resize_times), "input_ms": statistics.median(input_times)}
    app.close()

    app = start_zellij("lat-zj", attach_client=True)
    tab_times, split_times, resize_times, input_times = [], [], [], []
    for i in range(5):
        t0 = time.perf_counter()
        zellij_action("lat-zj", app.env, "--session", "bench", "action", "new-tab", "-n", f"lat{i}", "--", SHELL)
        tab_times.append((time.perf_counter() - t0) * 1000)
        time.sleep(0.03)
        t0 = time.perf_counter()
        zellij_action("lat-zj", app.env, "--session", "bench", "action", "new-pane", "-d", "right", "--", SHELL)
        split_times.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        zellij_action("lat-zj", app.env, "--session", "bench", "action", "resize", "increase", "right")
        resize_times.append((time.perf_counter() - t0) * 1000)
    # Zellij input/command round-trip through a blocking pane command.
    for i in range(3):
        marker = f"ZJ_LAT_{i}"
        t0 = time.perf_counter()
        p = zellij_action("lat-zj", app.env, "--session", "bench", "action", "new-pane", "-d", "right",
                          "--close-on-exit", "--blocking", "--", SHELL, "-c", f"printf 'Z''J_LAT_{i}\\n'")
        input_times.append((time.perf_counter() - t0) * 1000)
    latency["zellij"] = {"tab_ms": statistics.median(tab_times), "split_ms": statistics.median(split_times),
                         "resize_ms": statistics.median(resize_times), "input_ms": statistics.median(input_times)}
    app.close()
    results["latency_ms_median"] = latency

    # Scenario scaling (idle memory).
    scenarios = [(1, 1), (1, 2), (2, 4), (4, 4), (4, 8)]
    scaling = {}
    for tabs, panes in scenarios:
        key = f"{tabs}x{panes}"
        row = {}
        for name in ("lugtty", "tmux", "zellij"):
            tag = f"scale-{name}-{key}"
            if name == "lugtty":
                app, dt, rss, pss = create_lug_scenario(tabs, panes)
            elif name == "tmux":
                app, dt, rss, pss = tmux_scenario(tag, tabs, panes)
            else:
                app, dt, rss, pss = zellij_scenario(tag, tabs, panes)
            row[name] = {"rss_kb": rss, "pss_kb": pss, "create_ms": round(dt, 1)}
            app.close()
        scaling[key] = row
    results["scaling"] = scaling

    # High-output workload: 8 panes (one tab, 4x2 layout) each run the same
    # external `seq 1 30000` command; completion is verified by waiting until
    # every pane's control API shows its final marker. No interactive-shell
    # loop is involved, so the measurement reflects multiplexer output/VT work
    # identically across all three tools.
    heavy = {}
    def workload_cmd(tag, i):
        return f"seq 1 30000; printf 'HV''{tag}_{i}\\n'"

    app, _, _, _ = create_lug_scenario(1, 8)
    panes = list(dict.fromkeys(app.pane_ids))[:8]
    markers = []
    t0 = time.perf_counter()
    for i, pid in enumerate(panes):
        mark = f"HVLUG_{i}"
        markers.append((pid, mark))
        lug_rpc(app.base, "pane.run", {"pane": pid, "command": workload_cmd("LUG", i)})
    def lug_done():
        for pid, mark in markers:
            r = lug_rpc(app.base, "pane.capture", {"pane": pid, "scrollback": False})
            if mark not in r["text"]:
                return False
        return True
    ok = wait_for(lug_done, timeout=30, step=0.01)
    if not ok:
        raise RuntimeError("lugtty heavy workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    rss, pss = app.rss_pss()
    heavy["lugtty"] = {"mixed_8panes_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()

    app, _, _, _ = tmux_scenario("heavy-tmx", 1, 8)
    panes = list(dict.fromkeys(app.pane_ids))[:8]
    markers = []
    t0 = time.perf_counter()
    for i, pid in enumerate(panes):
        mark = f"HVTMX_{i}"
        markers.append((pid, mark))
        tmux("heavy-tmx", app.env, "send-keys", "-t", pid, workload_cmd("TMX", i), "Enter", check=True)
    def tmux_done():
        for pid, mark in markers:
            out = tmux("heavy-tmx", app.env, "capture-pane", "-p", "-t", pid).stdout
            if mark not in out:
                return False
        return True
    ok = wait_for(tmux_done, timeout=30, step=0.01)
    if not ok:
        raise RuntimeError("tmux heavy workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    rss, pss = app.rss_pss()
    heavy["tmux"] = {"mixed_8panes_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()

    app, _, _, _ = zellij_scenario("heavy-zj", 1, 8)
    zlist = zellij_action("heavy-zj", app.env, "--session", "bench", "action", "list-panes", "-j").stdout
    zjson = json.loads(zlist)
    zpanes = [str(p["id"]) for p in zjson if isinstance(p, dict) and not p.get("is_plugin", False)][:8]
    if len(zpanes) < 8:
        raise RuntimeError(f"zellij heavy setup only found {len(zpanes)} panes")
    markers = []
    t0 = time.perf_counter()
    for i, pid in enumerate(zpanes):
        mark = f"HVZJ_{i}"
        markers.append((pid, mark))
        zellij_action("heavy-zj", app.env, "--session", "bench", "action", "write-chars", "-p", pid, workload_cmd("ZJ", i))
        zellij_action("heavy-zj", app.env, "--session", "bench", "action", "send-keys", "-p", pid, "Enter")
    def zj_done():
        for pid, mark in markers:
            out = zellij_action("heavy-zj", app.env, "--session", "bench", "action", "dump-screen", "-p", pid).stdout
            if mark not in out:
                return False
        return True
    ok = wait_for(zj_done, timeout=30, step=0.01)
    if not ok:
        raise RuntimeError("zellij heavy workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    pid = app.pid or find_pid_environ(str(app.base / "sock"))
    app.pid = pid
    rss, pss = (read_rss_pss(pid) if pid else (0, 0))
    heavy["zellij"] = {"mixed_8panes_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()

    # Bounded memory child process workload (32 MiB Python allocation) in an
    # existing shell pane for all three, waiting for the marker to render.
    mem = {}
    mem_cmd = "python3 -c 'b=bytearray(33554432); print(chr(77)+chr(69)+chr(77)+chr(95)+chr(79)+chr(75))'"
    app = start_lugtty("mem-lug")
    t0 = time.perf_counter()
    lug_rpc(app.base, "pane.run", {"pane": None, "command": mem_cmd})
    ok = wait_for(lambda: "MEM_OK" in lug_rpc(app.base, "pane.capture", {"scrollback": False})["text"], 15, 0.01)
    if not ok:
        raise RuntimeError("lugtty memory workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    rss, pss = app.rss_pss()
    mem["lugtty"] = {"bounded_mem_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()

    app = start_tmux("mem-tmx")
    t0 = time.perf_counter()
    pid = tmux("mem-tmx", app.env, "display-message", "-p", "-t", "bench:0", "#{pane_id}", check=True).stdout.strip()
    tmux("mem-tmx", app.env, "send-keys", "-t", pid, mem_cmd, "Enter", check=True)
    ok = wait_for(lambda: "MEM_OK" in tmux("mem-tmx", app.env, "capture-pane", "-p", "-t", pid).stdout, 15, 0.01)
    if not ok:
        raise RuntimeError("tmux memory workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    rss, pss = app.rss_pss()
    mem["tmux"] = {"bounded_mem_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()

    app = start_zellij("mem-zj", attach_client=True)
    zlist = zellij_action("mem-zj", app.env, "--session", "bench", "action", "list-panes", "-j").stdout
    zjson = json.loads(zlist)
    zterm = [p for p in zjson if isinstance(p, dict) and not p.get("is_plugin", False)]
    if not zterm:
        raise RuntimeError("zellij memory setup found no terminal pane")
    zpid = str(zterm[0]["id"])
    t0 = time.perf_counter()
    zellij_action("mem-zj", app.env, "--session", "bench", "action", "write-chars", "-p", zpid, mem_cmd)
    zellij_action("mem-zj", app.env, "--session", "bench", "action", "send-keys", "-p", zpid, "Enter")
    ok = wait_for(lambda: "MEM_OK" in zellij_action("mem-zj", app.env, "--session", "bench", "action", "dump-screen", "-p", zpid).stdout, 15, 0.01)
    if not ok:
        raise RuntimeError("zellij memory workload timed out")
    dt = (time.perf_counter() - t0) * 1000
    pid = app.pid or find_pid_environ(str(app.base / "sock"))
    app.pid = pid
    rss, pss = (read_rss_pss(pid) if pid else (0, 0))
    mem["zellij"] = {"bounded_mem_ms": round(dt, 1), "rss_kb": rss, "pss_kb": pss}
    app.close()
    results["heavy"] = heavy
    results["memory_workload"] = mem

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    try:
        main()
    finally:
        for app in reversed(ALL_APPS):
            app.close()
        # Kill any leftover server/child processes whose environment points at
        # our private benchmark tree (never anything outside BASE).
        markup = str(BASE).encode()
        for p in Path("/proc").iterdir():
            if not p.name.isdigit():
                continue
            try:
                env = open(p / "environ", "rb").read()
                if markup in env:
                    os.kill(int(p.name), signal.SIGTERM)
            except OSError:
                continue
        time.sleep(0.1)
        for sock in Path(f"/tmp/tmux-{os.getuid()}").glob(f"lugttybench-{os.getpid()}-*"):
            try:
                sock.unlink()
            except OSError:
                pass
        for d in cleanup_items:
            # Only remove paths we created under BASE.
            try:
                if str(d).startswith(str(BASE)):
                    shutil.rmtree(d, ignore_errors=True)
            except Exception:
                pass
        shutil.rmtree(BASE, ignore_errors=True)
