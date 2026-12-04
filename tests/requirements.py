"""The closed-loop requirements, in one place. Each number is a limit the controller must meet on the simulated plant (tests/plant.py).

Change a limit only if you can say why; the point of a requirement is that it is written down before you see the result.
The plant: first-order lag, time constant 0.1 s, gain 3 counts per per-mille, a delay of 2 samples, a sensor that reads 300 counts at rest.
"""

# REQ-1: a setpoint step from 300 to 2000 counts on the nominal plant
STEP_FROM, STEP_TO = 300, 2000
REQ1_MAX_OVERSHOOT_PCT = 10.0        # of the step size
REQ1_MAX_SETTLE_S = 0.8              # to stay within +-2 % of the step size
REQ1_MAX_STEADY_ERROR = 3.0          # counts, averaged over the last second

# REQ-2: the same step on plants that differ from the one you tuned on: gain x0.7 to x1.3, time constant 0.05 s to 0.2 s, delay 0 to 5 samples
REQ2_MAX_OVERSHOOT_PCT = 30.0
REQ2_MAX_STEADY_ERROR = 5.0          # after 6 s: this is the "it must not oscillate or run away" limit

# REQ-3: sensor noise of 2 counts rms, holding 2000 counts
REQ3_NOISE_COUNTS = 2.0
REQ3_MAX_OUTPUT_STD = 3.0            # per-mille: the actuator must not chatter
REQ3_MAX_STEADY_ERROR = 3.0

# REQ-4: a load that pulls the process value down by 400 counts, switched on while holding 2000 counts
REQ4_LOAD = 400.0
REQ4_MAX_PEAK_DEVIATION = 300.0      # counts
REQ4_MAX_RECOVERY_S = 1.0            # back to within +-40 counts

# REQ-5: windup. The setpoint is far beyond what the plant can reach for 3 s, then returns to 2000
REQ5_MAX_RECOVERY_S = 1.0            # back within +-2 % of the step size after the setpoint returns

# REQ-6: the sensor fails (shorted: reads 0, or open: reads 4095) for 1 s, then comes back
REQ6_MAX_RESUME_S = 1.5              # after it comes back, the process value is back within +-2 % of the step size

# REQ-7: the output is always inside 0 to 1000 (every scenario above is checked for this)

# HIL-1 to HIL-7: what the hardware-in-the-loop runner (tools/hil_run.py) checks on a board. These numbers come from docs/ON_BOARD.md and the PC model of the RC
# circuit (docs/ON_BOARD.md says a gain or time constant within about 20 % of the prediction is normal for 5 % resistors and 10 to 20 % ceramic capacitors).
# They are written down before the runner has been used on the board. HIL_MAX_NOISE_STD is a judgement call (see docs/HIL.md), and the capture-time window is
# provisional until it has been seen on real hardware.
HIL_ROWS = 600                       # rows in every capture the sketch prints (N_OPEN and N_CLOSED in feather_m0.ino)
HIL_REST_COUNTS = 204.0              # predicted resting reading (output 0, DAC at 5 %)
HIL_REST_TOLERANCE = 0.25            # fraction of the prediction; the supervisor trips below 50 counts, so a low reading is also a safety problem
HIL_GAIN = 3.48                      # predicted plant gain, counts per per-mille
HIL_TAU_S = 0.010                    # predicted time constant, seconds (100 kOhm x 100 nF)
HIL_PLANT_TOLERANCE = 0.20           # fraction, for the gain and the time constant
HIL_MAX_DELAY_S = 0.003              # the RC circuit has no transport delay: a few ms means the loop or the ADC is slower than assumed
HIL_MAX_NOISE_STD = 6.0              # counts, standard deviation of the reading over the last 0.3 s of a closed-loop run
HIL_CAPTURE_S = 0.9                  # the sketch rests for 0.3 s, then records 600 samples at 1 kHz: the first byte of a capture arrives after this long
HIL_CAPTURE_EARLY_S = 0.02           # the first byte cannot arrive much earlier than that (the loop cannot run faster than 1 kHz)
HIL_CAPTURE_LATE_S = 0.10            # ... and a loop whose iterations take more than 1 ms stretches the capture: allowed lateness, seconds
HIL_REPEATS = 3                      # closed-loop runs per session; every one must meet REQ-1 (scaled)
