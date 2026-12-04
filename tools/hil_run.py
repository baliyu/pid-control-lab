#!/usr/bin/env python3
"""Hardware-in-the-loop runner: sends the commands to the Feather M0, captures what it prints, and scores it against written limits (HIL-1 to HIL-7).

It automates what docs/ON_BOARD.md does by hand (Serial Monitor, copy, from_monitor.py, identify.py, score_run.py) and adds checks on the board itself:
that the firmware on it is the one in this repository, that the output stays inside its range, and that the capture takes the time a 1 kHz loop should take.

    python3 tools/hil_run.py --port /dev/ttyACM0                 # the real board (COM5 on Windows, /dev/cu.usbmodem* on a Mac)
    python3 tools/hil_run.py --port COM5 --out results/hil/2026-11-25
    python3 tools/hil_run.py --sim                               # the same checks against the PC model of the circuit (no board)

Exit code 0 only if every check that ran passed and none was skipped by a fault. A check that cannot be made (timing in --sim, where time is virtual) is reported
as SKIPPED, never as PASS. The report says whether the numbers came from a board or from the model: only a run with --port is a measurement.

Flashing is not done here: upload the sketch from the Arduino IDE (docs/ON_BOARD.md), or with arduino-cli, then run this. The gains check (HIL-1) fails if the board still
runs an older build.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

import identify
import requirements as R
import score_run
from from_monitor import blocks

TIME_SCALE = score_run.TIME_SCALE
BAUD = 115200


# ------------------------------------------------------------------ transports: where the lines come from

class Transport:
    """command(text) -> (lines, seconds to the first line that starts a capture or None). Subclasses decide where the board is."""
    kind = "?"
    measured = False          # True only for a real board

    def command(self, text, wait_for="# done", timeout=10.0):
        raise NotImplementedError

    def close(self):
        pass


class SerialTransport(Transport):
    kind = "board"
    measured = True

    def __init__(self, port, baud=BAUD):
        import serial                                    # pyserial: python -m pip install pyserial
        self.ser = serial.Serial(port, baud, timeout=0.05)
        time.sleep(0.5)                                  # a board that resets when the port opens needs a moment
        self.ser.reset_input_buffer()

    def command(self, text, wait_for="# done", timeout=10.0):
        self.ser.reset_input_buffer()
        t0 = time.perf_counter()
        self.ser.write((text + "\n").encode())
        self.ser.flush()
        lines, buf, first = [], b"", None
        while time.perf_counter() - t0 < timeout:
            buf += self.ser.read(4096)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("ascii", errors="replace").strip()
                if not line:
                    continue
                if first is None and line.startswith("t,"):
                    first = time.perf_counter() - t0
                lines.append(line)
            if wait_for is None:
                if lines and not buf and time.perf_counter() - t0 > 0.5 and self.ser.in_waiting == 0:
                    break
            elif any(line.startswith(wait_for) for line in lines):
                break
        return lines, first

    def close(self):
        self.ser.close()


class SimTransport(Transport):
    """The real sketch and C core compiled for the PC (tests/arduino_stub/), against the model of the RC circuit. Not a measurement."""
    kind = "PC model"
    measured = False

    def __init__(self, build_dir, *sim_args):
        from sim_helpers import build_sim
        self.exe = build_sim(build_dir)
        self.args = [str(a) for a in sim_args]

    def command(self, text, wait_for="# done", timeout=10.0):
        r = subprocess.run([str(self.exe), *self.args], input=text + "\n", capture_output=True, text=True, timeout=60)
        if r.returncode != 0 or r.stderr:
            raise RuntimeError("the simulated board failed: " + (r.stderr or f"exit code {r.returncode}")[:300])
        lines = [x.strip() for x in r.stdout.splitlines() if x.strip()]
        banner = sum(1 for x in lines[:3] if x.startswith("#"))        # setup() prints the three banner lines first
        return lines[banner:] if text != "I" else lines, None


# ------------------------------------------------------------------ checks

def expected_gains():
    text = (ROOT / "core" / "gains.h").read_text()
    return {k: int(re.search(rf"CONTROL_{k.upper()}_Q16\s+(-?\d+)", text).group(1)) for k in ("kp", "ki", "kd")}


def capture(transport, cmd, header):
    """Send `cmd`, return (table as an array with one column per header field, seconds to the first byte). Raises ValueError with a reason if there is no clean capture."""
    lines, first = transport.command(cmd)
    found = [b for b in blocks("\n".join(lines)) if b[0] == header]
    if not found:
        raise ValueError(f"no '{header}' capture came back after {cmd!r}; the board said: " + " | ".join(lines[:3])[:200])
    rows = np.array([[float(x) for x in line.split(",")] for line in found[-1][1:]])
    if not any(line.startswith("# done") for line in lines):
        raise ValueError(f"the capture after {cmd!r} has {len(rows)} rows and no '# done' line: it was cut off")
    return rows, first


class Report:
    def __init__(self):
        self.results = []                                 # (id, status, text)

    def add(self, ident, ok, text):
        self.results.append((ident, "PASS" if ok else "FAIL", text))

    def skip(self, ident, text):
        self.results.append((ident, "SKIPPED", text))

    def fail(self, ident, text):
        self.results.append((ident, "FAIL", text))

    @property
    def ok(self):
        return all(s != "FAIL" for _, s, _ in self.results)


def run_checks(transport, repeats=R.HIL_REPEATS, targets=(1000, 2000, 3000), out_dir=None):
    rep = Report()
    data = {}

    # HIL-1: the board runs this repository's firmware (the gains it prints are the ones in core/gains.h)
    lines, _ = transport.command("I", wait_for="# commands")
    text = " ".join(lines)
    m = re.search(r"kp (-?\d+) ki (-?\d+) kd (-?\d+)", text)
    want = expected_gains()
    if "feather_m0 pid" not in text or not m:
        rep.fail("HIL-1", "the board did not identify itself as feather_m0 pid: " + text[:150])
    else:
        got = dict(zip(("kp", "ki", "kd"), map(int, m.groups())))
        rep.add("HIL-1", got == want, f"gains on the board {got}, in core/gains.h {want}" + ("" if got == want else ": the board runs an older build, upload again"))

    # HIL-2: the board handles a command it does not know, and Z puts the output at rest
    lines, _ = transport.command("Q7", wait_for="# unknown")
    lines_z, _ = transport.command("Z", wait_for="# output at rest")
    rep.add("HIL-2", any("unknown command" in x for x in lines) and any("output at rest" in x for x in lines_z), "unknown command refused, Z acknowledged")

    # HIL-3: the open-loop step shows the circuit predicted in docs/ON_BOARD.md
    try:
        rows, first = capture(transport, "S500", "t,u,pv")
        t, u, pv = rows.T
        data["step"] = rows
        shape_ok = len(rows) == R.HIL_ROWS and u[99] == 0 and u[100] == 500
        rest = float(np.mean(pv[50:100]))
        rest_ok = abs(rest - R.HIL_REST_COUNTS) <= R.HIL_REST_TOLERANCE * R.HIL_REST_COUNTS
        rep.add("HIL-3a", shape_ok, f"{len(rows)} rows, output {u[99]:.0f} then {u[100]:.0f} at sample 100 (expected {R.HIL_ROWS} rows, 0 then 500)")
        rep.add("HIL-3b", rest_ok, f"resting reading {rest:.0f} counts (predicted {R.HIL_REST_COUNTS:.0f} +-{R.HIL_REST_TOLERANCE * 100:.0f} %; the supervisor trips below 50)")
        try:
            mdl = identify.identify(t, u, pv)
            gain_ok = abs(mdl["gain"] - R.HIL_GAIN) / R.HIL_GAIN <= R.HIL_PLANT_TOLERANCE
            tau_ok = abs(mdl["tau"] - R.HIL_TAU_S) / R.HIL_TAU_S <= R.HIL_PLANT_TOLERANCE
            rep.add("HIL-3c", gain_ok and tau_ok and mdl["delay"] <= R.HIL_MAX_DELAY_S,
                    f"gain {mdl['gain']:.2f} counts/per-mille (predicted {R.HIL_GAIN}), time constant {mdl['tau'] * 1000:.1f} ms (predicted {R.HIL_TAU_S * 1000:.0f}), delay {mdl['delay'] * 1000:.1f} ms")
            data["plant"] = mdl
        except ValueError as e:
            rep.fail("HIL-3c", "the step could not be analysed: " + str(e))
    except ValueError as e:
        first = None
        rep.fail("HIL-3", str(e))

    # HIL-4/5/6/7: closed loop, repeated; REQ-1 scaled to this plant, output range, noise, timing
    runs = []
    plan = [2000] * repeats + [t for t in targets if t != 2000]
    for k, target in enumerate(plan):
        tag = f"R{target}#{k + 1}"
        try:
            rows, first_byte = capture(transport, f"R{target}", "t,sp,u,pv")
        except ValueError as e:
            rep.fail("HIL-4", f"{tag}: {e}")
            continue
        t, sp, u, pv = rows.T
        runs.append((target, rows, first_byte))
        try:
            m = score_run.score(t, sp, pv)
        except ValueError as e:
            rep.fail("HIL-4", f"{tag}: {e}")
            continue
        lim = (R.REQ1_MAX_OVERSHOOT_PCT, R.REQ1_MAX_SETTLE_S * TIME_SCALE, R.REQ1_MAX_STEADY_ERROR)
        good = m["overshoot_pct"] <= lim[0] and m["settle_s"] <= lim[1] and m["steady_error"] <= lim[2]
        rep.add("HIL-4", good, f"{tag}: overshoot {m['overshoot_pct']:.1f} % (<= {lim[0]:.0f}), settle {m['settle_s'] * 1000:.0f} ms (<= {lim[1] * 1000:.0f}), steady error {m['steady_error']:.2f} counts (<= {lim[2]:.0f})")
        rep.add("HIL-5", u.min() >= 0 and u.max() <= 1000, f"{tag}: output {u.min():.0f} to {u.max():.0f} per-mille (REQ-7: inside 0 to 1000)")
        n_last = max(1, int(round(0.3 / float(np.median(np.diff(t))))))
        sd = float(np.std(pv[-n_last:]))
        rep.add("HIL-6", sd <= R.HIL_MAX_NOISE_STD, f"{tag}: reading wobbles by {sd:.1f} counts rms while holding (limit {R.HIL_MAX_NOISE_STD})")
    times = [fb for _, _, fb in runs if fb is not None]
    if first is not None:
        times.append(first)
    if not transport.measured:
        rep.skip("HIL-7", "capture timing is not measured on the PC model (its clock is virtual)")
    elif not times:
        rep.fail("HIL-7", "no capture arrived, so the timing could not be measured")
    else:
        lo, hi = R.HIL_CAPTURE_S - R.HIL_CAPTURE_EARLY_S, R.HIL_CAPTURE_S + R.HIL_CAPTURE_LATE_S
        ok = all(lo <= x <= hi for x in times)
        rep.add("HIL-7", ok, f"first byte after {min(times):.3f} to {max(times):.3f} s (expected {lo:.2f} to {hi:.2f}: 0.3 s rest + 600 samples at 1 kHz)")
    data["runs"] = runs

    if out_dir:
        save(Path(out_dir), transport, rep, data)
    return rep, data


def save(out, transport, rep, data):
    out.mkdir(parents=True, exist_ok=True)
    if "step" in data:
        np.savetxt(out / "step_S500.csv", data["step"], delimiter=",", header="t,u,pv", comments="", fmt="%g")
    for i, (target, rows, _) in enumerate(data["runs"], 1):
        np.savetxt(out / f"run_R{target}_{i}.csv", rows, delimiter=",", header="t,sp,u,pv", comments="", fmt="%g")
    summary = {"source": transport.kind, "measured_on_hardware": transport.measured, "when": time.strftime("%Y-%m-%d %H:%M:%S"),
               "ok": rep.ok, "checks": [{"id": i, "status": s, "detail": d} for i, s, d in rep.results]}
    (out / "report.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = [f"# HIL report ({transport.kind})", "",
             "These numbers are a measurement on the board." if transport.measured else "These numbers come from the PC model of the circuit. They are NOT a hardware measurement.", "",
             "| check | result | detail |", "|---|---|---|"]
    lines += [f"| {i} | {s} | {d} |" for i, s, d in rep.results]
    (out / "report.md").write_text("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--port", help="serial port of the Feather M0")
    g.add_argument("--sim", action="store_true", help="run against the PC model instead of a board")
    ap.add_argument("--out", help="folder for the captures and the report (report.md, report.json, CSV files)")
    ap.add_argument("--repeats", type=int, default=R.HIL_REPEATS)
    a = ap.parse_args(argv)
    if a.sim:
        import tempfile
        tmp = tempfile.mkdtemp()
        transport = SimTransport(tmp)
    else:
        try:
            transport = SerialTransport(a.port)
        except ImportError:
            print("hil_run: pyserial is missing: python -m pip install pyserial", file=sys.stderr)
            return 2
        except Exception as e:
            print(f"hil_run: cannot open {a.port}: {e}. Close the Arduino Serial Monitor (only one program can use the port) and check the cable.", file=sys.stderr)
            return 2
    try:
        rep, _ = run_checks(transport, a.repeats, out_dir=a.out)
    finally:
        transport.close()
    for i, s, d in rep.results:
        print(f"{s:7} {i:7} {d}")
    print(f"\nsource: {transport.kind}" + ("" if transport.measured else " (not a hardware measurement)"))
    print("RESULT:", "PASS" if rep.ok else "FAIL")
    if a.out:
        print(f"wrote {a.out}/report.md")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
