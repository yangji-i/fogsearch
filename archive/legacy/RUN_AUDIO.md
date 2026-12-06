# Historical simulated-audio front end (shoebox only)

**Scope correction (December 2026):** this code does not implement the revised
proposal's inner-wall acoustics, simultaneous target/decoy mixture, or speech
dataset. The bundled table is a historical artifact; from the project root run `python -m tools.audit_audio`
to inspect it. New reproducible experiments and instructions are in `../../README.md`.
The sensor-enabled script is `step3_defense_.py` (with a trailing underscore),
not `step3_defense.py`. Its best-trust reference is chosen on test results and
must not be described as a held-out tuned baseline.

Put these files in the same folder as fogsearch.py and step2_attacks.py:
audio_frontend.py, step3_defense_.py, step2_results.csv.

## 1. Install
    py -m pip install numpy scipy matplotlib pyroomacoustics

## 2. Build the lookup tables (once, about 10-30 min each, depending on the laptop)
    py audio_frontend.py --procs 4                                   # -> doa_table.npz (SNR 10 dB)
    py audio_frontend.py --procs 4 --snr 0 --out doa_table_noisy.npz # honest-but-noisy control

Each prints the error summary (median / 90th pct / fitted kappa). Expect median of a few degrees.
If pyroomacoustics will not install, `--rir ism` uses the built-in image-source stand-in
(same method, no extra package). Use it only for previews.

## 3. Run RQ1 + RQ2 with the simulated audio (about 10 min)
    python step3_defense_.py --sensor table --table doa_table.npz --noisy-table doa_table_noisy.npz --procs 4

Outputs: step3_results_table_doa_table.csv, step3_defense_table_doa_table.png.
The "No defense" column of the figure is the RQ1 heatmap.

## Old sensor (sigma 60 deg), for comparison
    python step3_defense_.py --procs 4

## Settings (top of audio_frontend.py)
2-D 6 m x 6 m room, 0.5 m cells; obstacles do not affect sound (docx scope).
6-mic circular array, radius 5 cm; 16 kHz; 0.5 s speech-band noise per round;
wall energy absorption 0.3; image-source order 8; SRP-PHAT 300-3400 Hz, 1 degree grid;
8 recordings per (agent cell, source cell) pair. The agent's von Mises kappa is fitted to the table.
