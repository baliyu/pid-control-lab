"""The hardware-in-the-loop runner (tools/hil_run.py) must do two things: pass a healthy board and CATCH a broken one. With no board in the test, the healthy one is the PC model
of the circuit and the broken ones are faults injected into it or into what it says. A runner that cannot fail proves nothing."""
import numpy as np
import pytest

import hil_run
import requirements as R


@pytest.fixture(scope="module")
def build_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("hil")


def statuses(rep):
    out = {}
    for ident, status, _ in rep.results:
        out.setdefault(ident, []).append(status)
    return out


def test_a_healthy_board_passes_every_check_but_timing_is_skipped_not_passed(build_dir):
    rep, _ = hil_run.run_checks(hil_run.SimTransport(build_dir), repeats=1)
    s = statuses(rep)
    assert rep.ok
    assert s["HIL-7"] == ["SKIPPED"]
    assert all(x == ["PASS"] or k == "HIL-7" or set(x) == {"PASS"} for k, x in s.items())


def test_a_shorted_sensor_is_caught(build_dir):
    rep, _ = hil_run.run_checks(hil_run.SimTransport(build_dir, "--stuck", 0), repeats=1)
    assert not rep.ok and "FAIL" in statuses(rep)["HIL-3b"] + statuses(rep).get("HIL-3c", [])


def test_a_load_that_drags_the_resting_reading_down_is_caught(build_dir):
    rep, _ = hil_run.run_checks(hil_run.SimTransport(build_dir, "--load", 0.3), repeats=1)
    assert not rep.ok


class Wrapped(hil_run.SimTransport):
    """The model, with the text it returns altered the way a real fault would alter it."""
    measured = False

    def __init__(self, build_dir, edit):
        super().__init__(build_dir)
        self.edit = edit

    def command(self, text, wait_for="# done", timeout=10.0):
        return self.edit(text, *super().command(text, wait_for, timeout))


def test_an_older_build_on_the_board_is_caught_by_the_gains_check(build_dir):
    def stale(cmd, lines, first):
        return [x.replace("kp 17309", "kp 12000") for x in lines], first
    rep, _ = hil_run.run_checks(Wrapped(build_dir, stale), repeats=1)
    assert statuses(rep)["HIL-1"] == ["FAIL"] and not rep.ok


def test_a_capture_cut_off_before_done_is_caught(build_dir):
    def cut(cmd, lines, first):
        if cmd.startswith("R"):
            lines = [x for x in lines if not x.startswith("# done")][:300]
        return lines, first
    rep, _ = hil_run.run_checks(Wrapped(build_dir, cut), repeats=1)
    assert "FAIL" in statuses(rep)["HIL-4"] and not rep.ok


def test_a_silent_board_fails_instead_of_crashing(build_dir):
    rep, _ = hil_run.run_checks(Wrapped(build_dir, lambda cmd, lines, first: ([], None)), repeats=1)
    assert not rep.ok and statuses(rep)["HIL-1"] == ["FAIL"]


def test_an_output_outside_0_to_1000_is_caught(build_dir):
    def overdrive(cmd, lines, first):
        if cmd.startswith("R"):
            fixed = []
            for x in lines:
                p = x.split(",")
                fixed.append(",".join(p[:2] + ["1200"] + p[3:]) if len(p) == 4 and p[2] == "516" else x)
            lines = fixed
        return lines, first
    rep, _ = hil_run.run_checks(Wrapped(build_dir, overdrive), repeats=1)
    assert "FAIL" in statuses(rep)["HIL-5"]


def test_a_noisy_reading_is_caught(build_dir):
    rng = np.random.default_rng(1)

    def noisy(cmd, lines, first):
        if cmd.startswith("R"):
            out = []
            for x in lines:
                p = x.split(",")
                out.append(",".join(p[:3] + [str(int(p[3]) + int(rng.integers(-40, 41)))]) if len(p) == 4 and p[0].replace(".", "").isdigit() else x)
            lines = out
        return lines, first
    rep, _ = hil_run.run_checks(Wrapped(build_dir, noisy), repeats=1)
    assert "FAIL" in statuses(rep)["HIL-6"]


class Timed(Wrapped):
    """A transport that counts as measured, with a chosen time to the first byte, to test the timing check."""
    measured = True

    def __init__(self, build_dir, seconds):
        super().__init__(build_dir, lambda cmd, lines, first: (lines, seconds if cmd[0] in "SR" else None))


@pytest.mark.parametrize("seconds,ok", [(0.9, True), (0.95, True), (0.5, False), (1.5, False)])
def test_the_capture_time_must_match_a_1_khz_loop(build_dir, seconds, ok):
    rep, _ = hil_run.run_checks(Timed(build_dir, seconds), repeats=1)
    assert statuses(rep)["HIL-7"] == ["PASS" if ok else "FAIL"]


def test_the_report_says_where_the_numbers_came_from(build_dir, tmp_path):
    hil_run.run_checks(hil_run.SimTransport(build_dir), repeats=1, out_dir=tmp_path)
    text = (tmp_path / "report.md").read_text()
    assert "NOT a hardware measurement" in text and (tmp_path / "step_S500.csv").exists()
    assert '"measured_on_hardware": false' in (tmp_path / "report.json").read_text()


def test_the_limits_were_written_before_use_and_agree_with_the_scored_requirement():
    assert R.HIL_ROWS == 600 and R.HIL_REPEATS >= 3 and R.HIL_CAPTURE_EARLY_S < R.HIL_CAPTURE_LATE_S


class FakeSerial:
    """Stands in for pyserial's Serial: what is written is run through the PC model, and the answer comes back in small pieces, as a USB serial port delivers it."""

    def __init__(self, exe):
        self.exe, self.pending, self.sent = exe, b"", []

    def reset_input_buffer(self):
        self.pending = b""

    def write(self, data):
        import subprocess
        self.sent.append(data)
        out = subprocess.run([str(self.exe)], input=data.decode(), capture_output=True, text=True).stdout.splitlines()
        self.pending += ("\n".join(out[3:]) + "\n").encode().replace(b"\n", b"\r\n")      # skip the three banner lines of setup(); a real port ends lines with CR LF

    def flush(self):
        pass

    @property
    def in_waiting(self):
        return len(self.pending)

    def read(self, n):
        chunk, self.pending = self.pending[:min(n, 700)], self.pending[min(n, 700):]
        return chunk

    def close(self):
        pass


def test_the_serial_path_reads_a_board_that_answers_in_pieces_with_crlf(build_dir, monkeypatch):
    from sim_helpers import build_sim
    exe = build_sim(build_dir)
    t = hil_run.SerialTransport.__new__(hil_run.SerialTransport)
    t.ser = FakeSerial(exe)
    lines, first = t.command("S500")
    assert lines[0] == "t,u,pv" and lines[-1] == "# done" and len(lines) == 602 and first is not None
    lines, _ = t.command("Z", wait_for="# output at rest")
    assert lines == ["# output at rest"]
