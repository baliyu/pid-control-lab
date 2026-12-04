# HIL report (board)

These numbers are a measurement on the board.

| check | result | detail |
|---|---|---|
| HIL-1 | PASS | gains on the board {'kp': 17309, 'ki': 1735, 'kd': 0}, in core/gains.h {'kp': 17309, 'ki': 1735, 'kd': 0} |
| HIL-2 | PASS | unknown command refused, Z acknowledged |
| HIL-3a | PASS | 600 rows, output 0 then 500 at sample 100 (expected 600 rows, 0 then 500) |
| HIL-3b | PASS | resting reading 213 counts (predicted 204 +-25 %; the supervisor trips below 50) |
| HIL-3c | PASS | gain 3.46 counts/per-mille (predicted 3.48), time constant 10.4 ms (predicted 10), delay 0.0 ms |
| HIL-4 | PASS | R2000#1: overshoot 0.4 % (<= 10), settle 41 ms (<= 80), steady error 1.78 counts (<= 3) |
| HIL-5 | PASS | R2000#1: output 0 to 521 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | PASS | R2000#1: reading wobbles by 2.3 counts rms while holding (limit 6.0) |
| HIL-4 | PASS | R2000#2: overshoot 0.6 % (<= 10), settle 42 ms (<= 80), steady error 1.84 counts (<= 3) |
| HIL-5 | PASS | R2000#2: output 0 to 521 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | PASS | R2000#2: reading wobbles by 2.5 counts rms while holding (limit 6.0) |
| HIL-4 | PASS | R2000#3: overshoot 0.5 % (<= 10), settle 42 ms (<= 80), steady error 1.79 counts (<= 3) |
| HIL-5 | PASS | R2000#3: output 0 to 520 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | PASS | R2000#3: reading wobbles by 2.2 counts rms while holding (limit 6.0) |
| HIL-4 | PASS | R1000#4: overshoot 1.1 % (<= 10), settle 43 ms (<= 80), steady error 1.73 counts (<= 3) |
| HIL-5 | PASS | R1000#4: output 0 to 231 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | PASS | R1000#4: reading wobbles by 2.3 counts rms while holding (limit 6.0) |
| HIL-4 | PASS | R3000#5: overshoot 0.3 % (<= 10), settle 41 ms (<= 80), steady error 1.59 counts (<= 3) |
| HIL-5 | PASS | R3000#5: output 0 to 813 per-mille (REQ-7: inside 0 to 1000) |
| HIL-6 | PASS | R3000#5: reading wobbles by 2.1 counts rms while holding (limit 6.0) |
| HIL-7 | PASS | first byte after 0.905 to 0.948 s (expected 0.88 to 1.00: 0.3 s rest + 600 samples at 1 kHz) |
