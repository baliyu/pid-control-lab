# HIL report (board)

These numbers are a measurement on the board.

| check | result | detail |
|---|---|---|
| HIL-1 | FAIL | the board did not identify itself as feather_m0 pid: # unknown command (I, Z, S<level>, R<target>) |
| HIL-2 | PASS | unknown command refused, Z acknowledged |
| HIL-3a | PASS | 600 rows, output 0 then 500 at sample 100 (expected 600 rows, 0 then 500) |
| HIL-3b | FAIL | resting reading 303 counts (predicted 204 +-25 %; the supervisor trips below 50) |
| HIL-3c | FAIL | the step could not be analysed: the response is too fast to measure: its time constant (1.7 ms) is under 3 samples of 1.0 ms. If this is the direct A0-to-A1 test there is no filter, so that is expected; otherwise check that the capacitor is connected, or sample faster. |
| HIL-4 | FAIL | R2000#1: overshoot 5.2 % (<= 10), settle 487 ms (<= 80), steady error 19.71 counts (<= 3) |
| HIL-5 | PASS | R2000#1: output 0 to 544 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#1: reading wobbles by 25.8 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R2000#2: overshoot 4.8 % (<= 10), settle 496 ms (<= 80), steady error 23.30 counts (<= 3) |
| HIL-5 | PASS | R2000#2: output 0 to 542 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#2: reading wobbles by 31.4 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R2000#3: overshoot 4.7 % (<= 10), settle 496 ms (<= 80), steady error 16.75 counts (<= 3) |
| HIL-5 | PASS | R2000#3: output 0 to 542 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#3: reading wobbles by 21.9 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R1000#4: overshoot 13.2 % (<= 10), settle inf ms (<= 80), steady error 24.85 counts (<= 3) |
| HIL-5 | PASS | R1000#4: output 0 to 238 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R1000#4: reading wobbles by 31.4 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R3000#5: overshoot 1.7 % (<= 10), settle 72 ms (<= 80), steady error 13.68 counts (<= 3) |
| HIL-5 | PASS | R3000#5: output 0 to 831 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R3000#5: reading wobbles by 16.9 counts rms while holding (limit 6.0) |
| HIL-7 | PASS | first byte after 0.913 to 0.948 s (expected 0.88 to 1.00: 0.3 s rest + 600 samples at 1 kHz) |
