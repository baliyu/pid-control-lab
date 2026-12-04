# On-board test runner (hardware-in-the-loop style)

The usual meaning of hardware-in-the-loop is the controller hardware tested against a simulated plant. This is the reverse: the controller runs on a real Feather M0, the plant is a real RC circuit, and the PC only drives the board over USB and scores what comes back. The file and check names keep the HIL label from the start; "automated on-board test" is the plainer description.

`tools/hil_run.py` does automatically what `docs/ON_BOARD.md` does by hand: it talks to the Feather M0 over USB serial, captures an open-loop step and several closed-loop runs, and scores them against limits written down in `tests/requirements.py` (HIL-1 to HIL-7) before the runner was used on the board.

## Run it

```
python -m pip install pyserial
sh firmware/feather_m0/sync_core.sh        # then upload the sketch from the Arduino IDE, as in docs/ON_BOARD.md
python tools/hil_run.py --port COM5 --out results/hil/<date>      # /dev/ttyACM0 on Linux, /dev/cu.usbmodem* on a Mac
python tools/hil_run.py --sim                                     # the same checks against the PC model: no board
```

Close the Arduino Serial Monitor first: only one program can hold the port. Exit code 0 means every check that ran passed.

## What it checks

| id | check | why |
|---|---|---|
| HIL-1 | the gains the board prints equal `core/gains.h` | catches a board still running an older build |
| HIL-2 | an unknown command is refused, `Z` puts the output at rest | the command parser works on the real board |
| HIL-3 | open-loop step: 600 rows, output steps 0 to 500 at sample 100, resting reading near 204 counts, gain and time constant within 20 % of 3.48 and 10 ms, delay under 3 ms | the circuit is the one the controller was tuned for |
| HIL-4 | closed loop to 2000 counts (three repeats) and to 1000 and 3000: REQ-1 with every time scaled by 0.1 | the written requirement, on hardware |
| HIL-5 | the output stays inside 0 to 1000 per-mille (REQ-7) | |
| HIL-6 | the reading wobbles by no more than 6 counts rms while holding | the loop is not chattering |
| HIL-7 | the first byte of a capture arrives about 0.9 s after the command | a 1 kHz loop that takes longer than 1 ms per pass stretches this |

## Results so far

Every board run is kept in `results/hil/<date>`, including the failures. Only the last one passes.

| run | board result | what it showed |
|---|---|---|
| 2026-11-26, 2026-11-26-after-fix, 2026-11-27-fix2 | 8 of 21 lines pass | the same pattern each time: the open-loop time constant read 1.7 ms (10 ms predicted), the resting reading was about 300 counts (204 predicted) and the reading wobbled by 25 to 34 counts rms (limit 6); HIL-1 also failed, because the board did not print the expected identification line |
| 2026-12-04 | 0 of 9 lines pass | the runner was pointed at the wrong serial port (the board had moved from the bootloader port to another one), so it read nothing; this run proves nothing about the controller |
| 2026-12-04b | 9 of 21 pass | right port, firmware identified and gains matched, but the same noisy, too-fast reading as in November: HIL-3b, 3c, 4 and 6 failed |
| 2026-12-04c | 21 of 21 pass, `source: board` | after the breadboard wiring was redone; the controller and its gains were unchanged (HIL-1 matched in both runs) |

The measured numbers in the passing run: open-loop gain 3.46 counts per per-mille (3.48 predicted), time constant 10.4 ms (10 predicted), closed-loop step to 2000 counts settled in 41 to 42 ms with 0.4 to 0.6 % overshoot and a steady error under 2 counts, reading noise 2.1 to 2.5 counts rms.

The 2026-12-04b failure was almost certainly the wiring: photos taken before the fix showed component legs held in jumper ends and one leg in the air, and the run passed after the breadboard was redone with no change to the firmware. What exactly was changed was not recorded. The same symptoms appeared in the November runs, but those runs were not re-checked after a wiring fix, so the repository does not claim that was their cause.

## Wiring checklist

- Put the resistor, the capacitor and the A1 wire in holes of the same breadboard strip; a leg pushed into the end of a jumper, or left in the air, is a likely cause of a fast, noisy node.
- The capacitor's other leg must reach the Feather's GND, and A0, A1 and GND must be on the pins the sketch uses.
- Close the Arduino Serial Monitor before a run. After uploading, check which COM port the Feather is on: it can change between the bootloader and the sketch.

## What a pass does and does not mean

- `--sim` runs the real sketch and C core against a model of the circuit. It proves the runner works and the sketch is consistent. It is **not** a measurement, the report says so, and HIL-7 is `SKIPPED` there because the model's clock is virtual.
- Only a run with `--port` measures hardware. It covers one board and one circuit (DAC to 100 kOhm to 100 nF to ADC), which stands in for a plant; it says nothing about a real motor, heater or sensor.
- The limits HIL-6 (noise) and the HIL-7 window are judgement calls made before the first board run. If the first real run fails one of them while REQ-1 passes, decide whether the limit or the circuit is wrong and write down why before changing it (the rule at the top of `tests/requirements.py`).
- The runner does not flash. That is the one manual step left; `arduino-cli upload` could replace it.

## Tests

`tests/test_hil_run.py` checks that the runner passes a healthy model and catches faults: a shorted sensor, a load on the node, an older build, a cut-off capture, a silent board, an out-of-range output, a noisy reading, a wrong capture time. It also runs the serial code against a fake port that answers in pieces with CR LF line ends.
