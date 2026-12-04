<!-- pid-lab -->
# pid-control-lab

A fixed-point PID controller and a sensor-fault supervisor in C, written for Cortex-M0+ microcontrollers (no floating-point unit) and tested from Python against a
simulated plant. The emphasis is on method: the requirements are written down as numbers first, the tests are built to catch bugs (including overflow, with the
undefined-behaviour sanitiser), and the gains are chosen by measuring the plant and then tuning, not by guessing.

## Status

- [x] PID controller written (`core/pid.c`): rules R1 to R8 in [docs/SPEC.md](docs/SPEC.md)
- [x] Sensor supervisor written (`core/supervisor.c`): rules S1 to S4
- [x] Gains chosen from a measured plant (`core/gains.h`, [docs/TUNING.md](docs/TUNING.md))
- [x] Closed-loop requirements REQ-1 to REQ-7 met on the simulated plant
- [x] On-board loop: the controller running on a Feather M0 (SAMD21, Cortex-M0+) against a real RC-filter plant (100 kOhm and 100 nF), with the captures kept in `results/board/` and compared with the PC model's predictions in [docs/ON_BOARD.md](docs/ON_BOARD.md). The plant is an electrical stand-in, not a heater, and the STM32 port is not started.
- [x] Automated on-board test runner (`tools/hil_run.py`, checks HIL-1 to HIL-7): all 7 checks passed on the board on 2026-12-04 (`results/hil/2026-12-04c`, 21 of 21 lines). Five earlier board runs failed and are kept beside it, with the reasons in [docs/HIL.md](docs/HIL.md).

## Run it

    bash tools/setup_ubuntu.sh                       # once: a C compiler and a Python environment
    source ~/.venvs/stm32-pid-control-lab/bin/activate
    python -m pytest -q                              # everything
    python tools/step_plot.py                        # the four-panel picture of the closed loop
    python tools/log_step.py step.csv                # log an open-loop step from the simulated plant (the real board will make the same file)
    python tools/identify.py step.csv                # fit a plant model to a logged step and suggest gains

## What is tested

| File | What it checks |
|---|---|
| `tests/test_pid_unit.py` | each PID rule on its own: proportional, integral (including tiny steps), limits, anti-windup, derivative on measurement, first sample, reset, and no overflow at the extremes |
| `tests/test_supervisor.py` | the fault logic to the sample: exactly 5 bad readings to declare, exactly 20 good to clear, exact limits, restarts |
| `tests/test_closed_loop.py` | the loop against the simulated plant: step response, 27 different plants, noise, a load disturbance, windup, a failed sensor |
| `tests/test_hygiene.py` | no compiler warnings, no floating point, gains in range |
| `tests/test_plant.py`, `test_identify.py`, `test_step_plot.py`, `test_log_step.py` | the test equipment itself (the simulator, the plant-fitting, plotting and step-logging tools), so a failing loop test means the controller is at fault |
| `tests/test_actuator.py`, `test_feather_sketch.py`, `test_from_monitor.py`, `test_score_run.py` | the Feather side, on the PC: the live-zero mapping, the real Arduino sketch run against a model of the RC circuit (with a stand-in for the Arduino library), and the capture and scoring tools |

The simulated plant (`tests/plant.py`) is a first-order lag with a transport delay, a load input, ADC noise and 12-bit quantisation. The limits are in
`tests/requirements.py`, in one place.

## Layout

    core/    pid.[ch]  supervisor.[ch]  actuator.[ch]  gains.h   control.[ch] (calls the PID and then the supervisor; this is what the firmware will call each sample)
    tests/   the pytest suite, the simulated plant and a small C wrapper that lets Python call the C code
    tools/   identify.py (plant model and gains from a logged step)  log_step.py  step_plot.py  from_monitor.py  score_run.py  setup_ubuntu.sh  static_check.sh
    firmware/ feather_m0/ (the Arduino sketch that runs core/ on a Feather M0)
    docs/    SPEC.md (the rules)  TUNING.md (how the gains are chosen)  ON_BOARD.md (the bench session)

## Static analysis

Two tools check `core/` on every push and pull request (`tools/static_check.sh`, run by the `static-analysis` job in CI): cppcheck 2.13.0 (warning, style, performance and portability checks) and clang-tidy 18 (`cert-*`, `bugprone-*`, `clang-analyzer-*`). These are CERT-style checks, **not MISRA C**: the MISRA rule text is paid for and no MISRA checker has been run.

| Tool | First run | After triage |
|---|---|---|
| cppcheck | 0 findings | 0 |
| clang-tidy | 3 findings | 0 (one check disabled, reason below) |

- All 3 clang-tidy findings were the same check, `bugprone-easily-swappable-parameters` (`pid_init`, `actuator_scale`, `sup_step`): it warns that neighbouring `int32_t` parameters could be swapped by a caller. None was a defect, and each call in the code passes its arguments in the right order.
- The check is disabled in `.clang-tidy`, with the reason written there. The reason was tested: swapping `kp` and `ki` in the `pid_init` call in `core/control.c` made 30 of the 181 tests fail.
- "After" is 0 because of triage, not because code changed: no C code was changed. Static analysis found no real defect in this code.
- The gate was tried on a deliberately added out-of-bounds array access in `core/pid.c`: `tools/static_check.sh` exited with an error. The bug was then removed.
- Limits: only `core/` is checked. `firmware/feather_m0/` holds copies of the same files; a `diff` showed them identical when this section was written, but they are not checked separately. Passing these tools does not prove the absence of bugs. In CI the tool versions are whatever Ubuntu's package list provides, which may differ from the versions above.

## Honest limits

- The test tables above run against a **simulated** plant. The on-board run (docs/ON_BOARD.md) used one Feather M0 and one RC circuit (100 kOhm, 100 nF), an electrical stand-in: no claim is made about a real thermal process, long-term drift, or the STM32 port.
- The plant is first-order with a delay. Real processes can have a second pole, a nonlinear gain or a sensor with its own lag.
- The tests run on a PC (x86-64): they find logic and overflow bugs, but not timing, stack use or compiler differences on the Cortex-M0+.
- The sample rate is fixed at 100 Hz; jitter in the real sample period is not modelled.
- Static analysis (see above) covers `core/` with CERT-style checks, not MISRA C, and found no real defect: it cannot show timing, stack use or behaviour on the Cortex-M0+.

## On-board test runner (hardware-in-the-loop style)

`tools/hil_run.py` flashes nothing but drives the Feather over USB serial, captures the step and closed-loop runs, and scores them against written limits (HIL-1 to HIL-7). `python tools/hil_run.py --sim` runs the same checks against the PC model; `--port` runs them on the board. See docs/HIL.md, including what a pass does not show.
