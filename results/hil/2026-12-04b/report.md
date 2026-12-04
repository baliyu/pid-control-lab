# HIL report (board)

These numbers are a measurement on the board.

| check | result | detail |
|---|---|---|
| HIL-1 | PASS | gains on the board {'kp': 17309, 'ki': 1735, 'kd': 0}, in core/gains.h {'kp': 17309, 'ki': 1735, 'kd': 0} |
| HIL-2 | PASS | unknown command refused, Z acknowledged |
| HIL-3a | PASS | 600 rows, output 0 then 500 at sample 100 (expected 600 rows, 0 then 500) |
| HIL-3b | FAIL | resting reading 307 counts (predicted 204 +-25 %; the supervisor trips below 50) |
| HIL-3c | FAIL | the step could not be analysed: the response is too fast to measure: its time constant (1.7 ms) is under 3 samples of 1.0 ms. If this is the direct A0-to-A1 test there is no filter, so that is expected; otherwise check that the capacitor is connected, or sample faster. |
| HIL-4 | FAIL | R2000#1: overshoot 3.7 % (<= 10), settle 498 ms (<= 80), steady error 19.53 counts (<= 3) |
| HIL-5 | PASS | R2000#1: output 0 to 536 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#1: reading wobbles by 25.5 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R2000#2: overshoot 4.2 % (<= 10), settle inf ms (<= 80), steady error 20.40 counts (<= 3) |
| HIL-5 | PASS | R2000#2: output 0 to 537 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#2: reading wobbles by 25.5 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R2000#3: overshoot 4.2 % (<= 10), settle 492 ms (<= 80), steady error 19.85 counts (<= 3) |
| HIL-5 | PASS | R2000#3: output 0 to 536 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R2000#3: reading wobbles by 24.5 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R1000#4: overshoot 12.6 % (<= 10), settle inf ms (<= 80), steady error 17.16 counts (<= 3) |
| HIL-5 | PASS | R1000#4: output 0 to 237 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R1000#4: reading wobbles by 21.9 counts rms while holding (limit 6.0) |
| HIL-4 | FAIL | R3000#5: overshoot 1.7 % (<= 10), settle 76 ms (<= 80), steady error 14.53 counts (<= 3) |
| HIL-5 | PASS | R3000#5: output 0 to 833 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | FAIL | R3000#5: reading wobbles by 18.6 counts rms while holding (limit 6.0) |
| HIL-7 | PASS | first byte after 0.927 to 0.947 s (expected 0.88 to 1.00: 0.3 s rest + 600 samples at 1 kHz) |
