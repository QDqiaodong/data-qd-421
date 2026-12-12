# Live FIR conditioning for instrument streams

Run `python3 -B filterbank.py` on Python 3.11 for a trusted loopback service on port 7700. One TCP connection represents one channel. Each newline-delimited JSON request returns one JSON response. Disconnecting drops that channel's delay line. The global filter starts at generation 0 with unity gain.

`{"op":"feed","samples":[10,13]}` consumes 1–512 signed 16-bit integers with one kernel per request. `{"op":"tune","expected":0,"taps":[1,-1],"divisor":1}` replaces the shared kernel if the generation still matches. The first of 1–64 signed taps applies to the current input. Unseen prior samples are zero. Divide by 1–65536, round down and clamp to signed 16-bit. Invalid requests preserve state. A frame exceeding 8192 bytes including LF closes the channel.

Standard library only. Run the tests and synthetic two-client demo locally. The probe gets `[10, 13]`, a control client installs a difference filter and encounters a stale update, then the same probe receives `[7, -4]` at generation 1.

```sh
python3 -B -m unittest -v
python3 -B demo.py
```
