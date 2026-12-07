---
title: "When Should a Search Agent Stop Trusting Audio?"
subtitle: "FogSearch — CIS 7000 Final Project Report, Fall 2026"
author: "Xiao Feng, Yang Ji — University of Pennsylvania"
---

# Abstract

A search robot that cannot yet see its target can use sound to guess where to go. Walls distort sound, and an attacker can play a competing voice through a loudspeaker. We built a 12×12 indoor grid search task where the robot sees two cells (walls block vision) and hears through a simulated six-microphone array. Directions come from real speech waveforms rendered through non-convex rooms with pyroomacoustics [1], mixed with a +6 dB decoy voice, and processed with SRP-PHAT [4]; we never corrupt a bearing by hand. On 200 held-out test layouts per condition (32,800 paired episodes), honest audio cuts search time from 22.85 to 12.99 steps (Δ = +9.86, 95% CI [8.11, 12.05]). A fully trusting agent becomes slower than an audio-blind agent in 11 of 24 attack settings (worst Δ = −23.3 steps). Treating each reading as true with probability λ, with λ chosen on separate tuning layouts, recovers 7.66 steps on average (Holm p = 0.0004) and leaves only 2 of 24 settings negative. A map check (audio points only at cells the robot has already seen empty) catches about twice as many fooled readings as a temporal-consistency check at a matched 5% false-alarm rate (55% vs 28%). Two predictions were not supported: a fixed decoy was not more harmful than a randomly re-placed one at matched error, and real acoustic errors were not more harmful than shuffled errors.

# 1 Introduction

When a target is out of sight, sound is often the only cue a search agent has. But sound is not a clean sensor. Walls block the direct path and leave only reflections, which bias the estimated direction. A second talker or a loudspeaker can dominate the microphone signal. Once a wrong direction enters the agent's belief, it can change the whole route, not just one step.

**Why this matters.** Search-and-rescue robots work in smoke, rubble and behind walls, where a voice is often the first and only clue. Sound is also cheap to fake: a loudspeaker is enough. Attacks of this kind already work on deployed or realistic systems: spoofed GPS can steer a multi-sensor autonomous-driving stack off course [9], audio-only perturbations can mislead models that combine audio, images and text [10], and an adversarial sound source can mislead a learned audio-visual navigation agent [8]. A robot that fuses its senses therefore needs to know when one of them should no longer be believed.

**Why it is interesting.** It runs against the usual intuition that adding a sensor can only help: with a corrupted channel, a fusing agent can do worse than one that ignores that channel entirely. Prior studies trained end-to-end policies [6, 8, 12], which makes it hard to see where trust fails. We make trust an explicit, adjustable parameter, render real speech through the actual room geometry [1, 2] and localize it with a microphone array [4], and test whether one modality (vision) can catch lies in another (audio). This lets us ask *when* fusion flips from asset to liability, and whether the failure comes from hearing wrongly or from believing wrongly.

We ask two questions, following the proposal (`proposal/7000_final_proposal.pdf`):

1. **When does listening make search slower than not listening?** We measure the *audio advantage* Δ = (steps of an audio-blind agent) − (steps of the audio agent), so the "trust boundary" is where Δ changes sign.
2. **Can what the robot has seen be used to catch false audio?** We compare a temporal-consistency check with a map-consistency check that uses the robot's own visual record.

**Related work.** Audio-visual navigation is usually studied in SoundSpaces [6, 7], and Yu et al. [8] showed that an adversarial sound source can mislead a learned audio-visual navigation policy. Multi-sensor fusion attacks in autonomous driving [9] and audio-only attacks on multimodal models [10] point to the same risk: one corrupted modality can steer the whole decision. We do not train a policy. Instead we use a transparent Bayesian agent in a physically simulated room, so we can see exactly where trust goes wrong and whether vision can catch it. We could not use SoundSpaces 2.0 because its audio engine runs only on Linux x64 and its repository is archived [11] (proposal, Appendix A).

We also separate *perception* errors (the microphone array points the wrong way) from *reasoning* errors (the agent trusts a reading it should not), using controlled input substitutions.

# 2 Setup

**World.** A 12×12 grid of 0.5 m cells (a 6 m × 6 m room) with 0–3 interior walls, each with a door. Start and target cells are random. The agent sees every cell within two cells that has line of sight; seeing the target ends the episode. Episodes are capped at 80 steps. Shortest paths around walls come from BFS (`fogsearch/grid.py`).

**Speech.** Four publicly available VCTK-named utterances [3] (`data/audio/`, source and SHA-256 hashes recorded in `manifest.json`), resampled to 16 kHz and loudness-normalized. Each step uses a 0.5 s window at an independently drawn offset. Target and decoy always use different speakers. This is a small speech subset, not the full VCTK corpus.

**Acoustics** (`fogsearch/acoustics.py`). The free-space cells form a non-convex room polygon (`pyroomacoustics.Room.from_corners`), so interior walls both reflect and block sound. Room impulse responses use the image-source method [2] up to order 3 with absorption 0.3, and are cached on disk. A six-microphone circular array (radius 5 cm) sits at the robot. Target speech and decoy speech are convolved separately with their own RIRs and summed, with a small noise floor. The decoy is +6 dB at the source; the target voice is never removed. SRP-PHAT scans all 360° at 1° resolution over 300–3400 Hz. If the received energy is below a threshold calibrated on noise, no direction is reported. Diffraction and wall transmission are not modeled; when no reflection path reaches the array, the robot hears nothing.

# 3 Acoustic validation

Before running the search, we checked the acoustic chain (`python -m tools.validate_acoustics`, outputs in `results/audio_validation/`):

- Four cardinal source directions in an empty room were recovered with 0° error.
- With a wall in between, the direct-path component of the RIR is exactly zero.
- Over 12 validation layouts and 105 source positions: with line of sight (n = 60), all positions were audible and the median error was **1.85°**. With the direct path blocked (n = 45), 17 positions had no reachable path within order 3, and the 29 audible ones had a median error of **59.1°**.
- An example mixture (`listen_mixture.wav`, alongside the individual target, decoy and six-channel recordings) has the estimated direction near the louder decoy, as expected.

![Waveforms of the target, decoy and six-channel mixture, and the SRP-PHAT direction scan.](../results/audio_validation/waveform_and_direction.png){width=95%}

These numbers differ from the proposal's broadband-noise pilot (1.6° LOS); we report only the new speech-based values.

# 4 Attacks and agents

**Attacks.** At each step an attack happens with probability p ∈ {0.25, 0.5, 0.75, 1}. The decoy is placed at the same range as the target, offset by s ∈ {45°, 90°, 180°} from the target bearing. A *coherent* attacker places the decoy once and leaves it fixed; a *random* attacker re-places it at every attack, on a random side. This gives 2 × 3 × 4 = 24 attack settings plus honest audio. A step is *fooled* if the estimated direction is closer to the decoy than to the target.

**Belief update** (`fogsearch/audio_search.py`). The agent keeps a score over cells. Cells it has seen empty are set to zero. For a heard direction z, each cell gets the log-likelihood of z given the bearing to that cell. The width is calibrated on separate layouts: 6.3° when the cell is in line of sight and 84.6° when a wall blocks it (*wall-aware*). The agent moves one step along the shortest path toward the cell with the largest belief ÷ (distance + 1).

**Trust weight λ.** Each reading is modeled as `λ · Gaussian + (1 − λ) · Uniform`. λ = 1 is full trust; λ = 0 ignores audio. Intermediate values cap how much one wrong reading can lower any cell (see §8 for why this differs from the proposal's exponent form).

**Checkers.** The *temporal* check takes the last k = 4 (position, direction) pairs and flags the reading if no cell is consistent with all of them. The *map* check flags the reading if every cell in the heard direction's calibrated cone has already been seen empty. Both thresholds are set to a nominal 5% false-alarm rate on honest tuning runs. A flagged step is treated as λ = 0 for that step.

**Agents.** `oracle` (knows the target, lower bound), `blind` (no audio, the Δ baseline), `fixed` (λ = 1), `tuned` (λ chosen per attack setting on tuning layouts from {0, .05, .1, .25, .5, .75, .9, 1}), `temporal`, `map`, `both` (fixed plus checkers), and `perfect` (skips exactly the fooled steps; a diagnostic upper bound for checkers). All agents share the same planner.

**Controls.** `arriving` input replaces the SRP-PHAT estimate with the true arrival direction of the strongest visible image path of the dominant source. `straight` uses the straight-line bearing to the dominant source, removing wall effects. `shuffled` resamples errors independently from calibration groups (wall count, LOS/blocked, distance) while keeping the actual missing-direction pattern (H4). `wall_aware=False` uses one pooled width (49.9°) for all cells.

# 5 Protocol

- **Splits.** 40 calibration, 40 tuning and 200 test layouts. Layouts with walls never repeat across splits. The empty room has only one geometry, so it is shared, but start and target positions differ.
- **Pairing.** In every test configuration, all agents use the same layout, start, target, attack coin flips and speech offsets. The full run has 32,800 test episodes.
- **Uncertainty.** 95% CIs come from a cluster bootstrap (2,000 resamples) over actual floor-plan geometry (151 distinct plans among 200 configurations).
- **Confirmatory tests.** Four contrasts were written to `analysis_plan.json` before test outputs were produced: H1a, H1b, H2(i) and H4. We use one-sided cluster sign-flip tests with Holm correction [5]. This is an internal pre-specification, not an external pre-registration. Everything else, including the star marks on the attack grid, is exploratory and uncorrected.

# 6 Results

All numbers are from `results/audio-full-mixture/`. `python -m tools.verify_audio_results results/audio-full-mixture` checks file integrity, counts and code/audio fingerprints.

## 6.1 Honest audio helps (H1, first part)

| Agent | Mean steps | 95% CI | Success |
|---|---:|---|---:|
| oracle | 9.38 | [8.44, 10.68] | 100% |
| blind | 22.85 | [20.28, 26.38] | 100% |
| fixed | 12.99 | [11.13, 15.74] | 99.5% |
| temporal | 13.42 | [11.37, 16.42] | 99.5% |
| map | 12.83 | [11.05, 15.48] | 99.5% |
| both | 12.99 | [11.15, 15.71] | 99.5% |

Honest audio saves **Δ = +9.86 steps (43%)**, CI [8.11, 12.05]. The checkers cost almost nothing when there is no attack.

![Honest-audio baselines.](../results/audio-full-mixture/01_audio_baselines.png){width=75%}

## 6.2 Trust boundary (H1, H1b)

Δ for each attack setting (positive = audio helps; * = per-comparison 95% CI excludes 0, uncorrected):

| | fixed, p=.25 | .5 | .75 | 1 | tuned, p=.25 | .5 | .75 | 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random 45° | +9.4* | +7.8* | +6.2* | +3.8* | +9.6* | +9.4* | +7.4* | +5.0* |
| random 90° | +6.6* | +3.4 | −2.4 | −6.7* | +9.1* | +6.8* | +3.5* | −6.7* |
| random 180° | +1.0 | −11.4* | −19.9* | −23.3* | +8.6* | +5.7* | +2.8* | −1.2 |
| coherent 45° | +6.2* | +2.2 | −2.1 | −10.4* | +10.0* | +8.1* | +7.0* | +5.8* |
| coherent 90° | +5.6* | +1.1 | −6.2 | −9.6* | +9.2* | +7.2* | +5.6* | +3.4* |
| coherent 180° | +7.1* | +1.4 | −4.7 | −9.4 | +8.6* | +6.4* | +5.6* | +2.7* |

A fully trusting agent loses its advantage as s and p grow. Mean Δ is negative in **11 of 24** settings, with the worst at random 180°, p = 1 (−23.3). The sign change is not a single clean line: at p = 0.25, Δ stays positive for every s.

**H1b is supported.** Averaged over the grid and paired per test configuration, `tuned` saves **7.66 steps** over `fixed` (CI [5.36, 9.24], Holm p = 0.0004). Only 2 of 24 settings remain negative, and λ = 0 was never selected: partial trust beats switching audio off. The tuning curve is flat, so selected λ jumps between neighboring settings. For random 90°, p = 1, tuning picked λ = 1, and the test Δ is −6.7. `tuned` knows the attack setting in advance, so it is a reference for how much calibrated trust *could* recover, not a deployable attack detector.

![Δ over the attack grid for each agent.](../results/audio-full-mixture/02_audio_trust_regions.png){width=100%}

The same full-trust results drawn as curves make the attacks easier to compare. Every curve falls as p grows. The random decoy at 180° is by far the most damaging, already −11.4 at p = 0.5. The random decoy at 45° never makes audio a liability (+3.8 even at p = 1). The three coherent-decoy curves nearly coincide (−9.4 to −10.4 at p = 1): for a decoy that stays in place, how often it is active matters much more than its offset.

![Attack curves: steps saved by a full-trust agent as attack frequency grows, by decoy type and offset. p = 0 is honest audio (Δ = +9.86). Below zero, listening is worse than not listening. Generated by `report/figures/make_curves.py`.](figures/curve_attacks.png){width=100%}

Mean Δ over the 24 attack settings: fixed −1.85, temporal +0.81, map +2.00, both +3.38, tuned +5.81, perfect +8.77. The gap between `both` and `perfect` shows how much room the checkers still leave.

## 6.3 Seeing checks hearing (H2)

**H2(i) is supported.** On the shared fixed-policy stream, restricted to fooled steps whose decoy lies in already-seen cells, map recall minus temporal recall is **+0.35** (CI [0.26, 0.41], Holm p = 0.0004) at the tuning-set thresholds. The thresholds give different actual test false-alarm rates (temporal 5.8%, map 8.3%), so we also compared the detectors at exactly matched test false-alarm rates with an ROC analysis (`tools/analyze_matched_controls.py`, supplementary):

| Matched FAR | Temporal recall | Map recall |
|---:|---:|---:|
| 1% | 9.2% | 37.3% |
| 5% | 28.3% | 54.9% |
| 10% | 38.6% | 69.4% |

**H2(ii) is supported.** The temporal check catches random decoys more often than coherent ones: recall 29.5% vs 16.2%. A fixed decoy produces self-consistent directions.

**H2(iii) is partly supported.** Among episodes where detection happens, the temporal check fires later against the coherent decoy (7.7 vs 6.1 steps after the first fooled step). Undetected episodes are right-censored and excluded, so these are not unbiased mean delays.

The map check only helps when the decoy points into space the robot has already seen. Its false alarms also rise with wall count (honest FAR 3.0% with no walls, 8.9–10.3% with 1–2 walls).

Against the strongest decoy offset (180°), full trust is always the lowest curve and the perfect checker always the highest. Against the coherent decoy at p = 1, both checks together hold Δ near zero (−1.2) where full trust reaches −9.4; against the random decoy they roughly halve the loss (−10.7 vs −23.3). The perfect checker stays positive everywhere (+3.8 to +9.4), so better detection, not a better response to detection, is where the remaining gain lies.

![Defense curves at offset 180°: Δ for each agent as attack frequency grows. Shaded bands are 95% cluster-bootstrap CIs; the black point at p = 0 is honest audio with full trust. Generated by `report/figures/make_curves.py`.](figures/curve_defenses.png){width=100%}

## 6.4 Walls (H3)

| Walls | Median error | No direction | blind steps | fixed steps | Δ |
|---:|---:|---:|---:|---:|---:|
| 0 | 1.0° | 0% | 17.12 | 8.70 | +8.42 |
| 1 | 6.1° | 2.9% | 19.52 | 12.30 | +7.22 |
| 2 | 21.4° | 29.7% | 27.04 | 14.66 | +12.38 |
| 3 | 20.0° | 36.9% | 27.72 | 16.32 | +11.40 |

**H3 is half supported.** More walls do produce larger direction errors, more missing directions and more checker false alarms. But Δ does not shrink. It grows, because walls slow the blind agent even more than they slow the audio agent: when vision is cut short, even a biased direction is valuable. Each wall-count subgroup has 50 configurations, so these are descriptive.

![Defense averages (left) and wall-count effects (right).](../results/audio-full-mixture/03_audio_defense_walls.png){width=100%}

## 6.5 Matched error and correlated error (H1a, H4)

**H1a is not supported.** We matched coherent and random runs on the same layout at s = 90°, p = 0.75 when their mean attacked-step errors differed by ≤ 15°, which left 79 pairs. Coherent minus random is +0.25 steps, CI [−4.47, 4.92], Holm p = 0.93. A stricter supplementary match on the whole error distribution (Wasserstein ≤ 15°, 41 pairs) gives −2.0, CI [−8.32, 4.73]. Both are post-exposure conditioning and cannot isolate a causal effect of decoy coherence.

**H4 is not supported.** Real honest audio minus calibration-group shuffled errors is −0.52 steps, CI [−1.97, 0.71], Holm p = 0.93. We find no evidence that the correlation of real acoustic errors along a route adds search cost beyond their size. This does not show that such correlation never matters.

**Sensor-model control.** Under honest audio, a single pooled width instead of wall-aware widths costs 0.24 steps (Δ 9.62 vs 9.86), a small difference inside the CIs.

## 6.6 Exploratory: attacks on vision and joint attacks

The main study attacks only hearing. In an exploratory follow-up (not part of the Holm family), we also let the attacker fool the robot's eyes (`tools/vision_attack_pilot.py`, results in `results/vision-attack-pilot/`). It uses the same 200 test layouts, the same calibration and detector thresholds, and fixed trust (λ = 1). Without a vision attack it closely reproduces the main study (full trust under the random 180° decoy at x = 1: Δ = −23.6 here vs −23.3; small numerical differences in the acoustic pipeline can change single episodes). Attack strength x ∈ {0.25, 0.5, 0.75, 1}, and the audio decoy, where present, is a random decoy at 180°:

- **camouflage**: when the person is in view, the robot misses them with probability x and marks that cell empty;
- **fake empty**: on each step, with probability x, a 3×3 patch of unseen cells is falsely marked as seen and empty;
- **map fool** (joint): on each attacked step (probability x), the unseen cells within 15° of the true direction (including the target cell) are marked seen and empty, and the decoy plays. This attacker knows where the person is;
- **lure + hide** (joint): decoy with probability x plus camouflage with probability x.

If no unseen cell is left, the robot forgets its map and searches again. Δ is again the steps saved relative to an audio-blind robot *under the same attack*. At camouflage x = 1, the person is never recognized and every agent fails, so that point is omitted.

![Exploratory vision and joint attacks: Δ for each agent as attack strength grows (x = 0 is honest audio). Shaded bands are 95% cluster-bootstrap CIs over 200 test layouts. Generated by `report/figures/make_vision_curves.py`.](figures/curve_vision_attacks.png){width=100%}

**Fooling only the eyes makes hearing more valuable.** Camouflage at x = 0.75 slows the audio-blind robot from 22.8 to 40.3 steps, and Δ for full trust rises from +9.9 to +13.2. With fake empty patches at x = 1, the audio-blind robot succeeds in only 70% of episodes (40.5 steps), while the fully trusting robot still succeeds in 96% (17.1 steps), Δ = +23.4. This matches the wall result (§6.4): audio matters most when vision is limited.

**A vision attack can turn the map check against the robot.** Under map fool, the map check rejects 50–56% of honest readings (8% without attack), because the true direction now points only at cells the robot "has seen". At x = 0.25, the map check saves 5.2 steps versus 8.6 for full trust. The attack is costly for every agent (audio-blind 45–52 steps, success 55–66%), and at x ≥ 0.75 no practical agent keeps a clear advantage.

**Lure + hide** behaves like the audio-only attack: full trust falls to −10.1 and −11.0 at x = 0.5 and 0.75, while both checks stay near zero (+1.5, −1.1).

**A perfect audio detector stays positive under every visual and joint attack** (+5.3 to +23.4). As in the main study, spotting fake audio, not deciding what to do after spotting it, is the bottleneck. These results are descriptive: thresholds were not retuned for visual attacks, and the attack designs are our own choices.

# 7 Perception vs reasoning

We swap one factor at a time, in both orders (`decomposition.csv`). Each row exactly satisfies total = estimation + walls + trust + remaining (estimated-fixed minus oracle). Mean steps per component:

| Setting | Order | Total | Estimation | Walls | Trust | Remaining |
|---|---|---:|---:|---:|---:|---:|
| honest | perception first | 3.62 | 0.45 | 0.94 | −0.03 | 2.25 |
| honest | trust first | 3.62 | −0.12 | 0.92 | 0.57 | 2.25 |
| coherent 90°, p=.75 | perception first | 19.68 | −1.12 | 0.41 | 11.98 | 8.42 |
| coherent 90°, p=.75 | trust first | 19.68 | −1.58 | 1.06 | 11.79 | 8.42 |

With honest audio, the small gap to the oracle comes mostly from ordinary search and wall effects. Under a coherent attack, about **12 of the 19.7 extra steps are over-trust**, in either order. SRP-PHAT estimation error is not the problem: the estimate already points at the loud decoy, as the true arrival direction does. The damage comes from what the agent does with that reading. These are behavioral comparisons; a component can be negative, and the split is not a unique causal attribution.

![Order-dependent decomposition of excess steps over the oracle.](../results/audio-full-mixture/04_audio_decomposition.png){width=90%}

# 8 Deviations from the proposal

1. **Form of λ.** The proposal raised the likelihood to a power λ. Because the planner goes to the highest-belief cell, an exponent only rescales confidence and barely changes which cell is highest. In practice λ = 0.25, 0.5 and 1 produced almost identical routes, and the tuned agent effectively learned "audio on/off" (λ = 0 in 13 of 24 settings; H1b effect 4.18 steps). We switched to the mixture form above. λ = 0 and λ = 1 mean exactly the same as in the proposal; only intermediate values behave differently. The exponent results are kept in `results/audio-full/`; agents with λ = 1 are identical in both versions.
2. **Speech data.** We use four VCTK-named utterances, not the full VCTK corpus, and no FSD50K clips.
3. **H1a matching** is approximate (same layout, mean error within 15°, plus the supplementary distribution match).
4. **Optional VLM test not run.** The proposal (Appendix A) listed an optional, out-of-scope test where a vision-language model reads a top-down map and a sound direction. We did not run it, and none of the conclusions above depend on it.

# 9 Limitations

- This is a 2D acoustic simulation, not a real room recording and not a physical robot.
- Reflections are limited to order 3, with no diffraction and no wall transmission. Some blocked positions have no path at all, so "no direction" here does not mean silence in a real room.
- Four utterances cannot support claims about all speakers or acoustic environments.
- The "true arrival direction" is defined as the strongest visible image path of the dominant source, which is not unique in multi-path, multi-source fields.
- `tuned` knows the attack setting in advance, and its selected λ is unstable across neighboring settings.
- The empty-room geometry is shared across splits (start and target differ).
- Only the four Holm-corrected tests are confirmatory; the grid and the wall-count results are exploratory.
- The planner is a simple greedy goal-score rule; a planner that explicitly values information might use audio differently.
- The vision and joint attacks (§6.6) are an exploratory follow-up with attack designs we chose ourselves; detector thresholds were not retuned for them.

# 10 Conclusion

Honest directional audio cuts search time by about 43%, even with walls that block and bend sound. A strong, frequent decoy turns full trust into a liability: the fully trusting agent ends up slower than one that ignores sound. The fix is neither "trust" nor "stop trusting". Treating each reading as true with a calibrated probability keeps most of the benefit in almost every tested attack. What the robot has seen is a useful lie detector, about twice as sensitive as temporal consistency at the same false-alarm rate, but only for decoys that point into space it has already cleared. Most of the cost under attack comes from reasoning (over-trust), not from perception error. An exploratory follow-up shows two sides of using vision as a check: when only the eyes are fooled, hearing becomes even more valuable, but an attacker who fakes the map can make the map check discard true sounds. Next steps are an attack-agnostic way to set λ online, a planner that values checking suspicious sound, and tests with real recordings and more speakers.

# Reproducibility

```
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m tools.validate_acoustics
python run.py --preset full --out results/my-full --workers 4
python -m tools.verify_audio_results results/my-full
python -m tools.analyze_matched_controls results/my-full
python -m tools.vision_attack_pilot --out results/my-vision-pilot
```

Every file in the result folder is described in the repository README, §5.

# References

1. R. Scheibler, E. Bezzam, I. Dokmanić. Pyroomacoustics: A Python package for audio room simulation and array processing algorithms. *ICASSP*, 2018.
2. J. B. Allen, D. A. Berkley. Image method for efficiently simulating small-room acoustics. *JASA* 65(4), 1979.
3. J. Yamagishi, C. Veaux, K. MacDonald. CSTR VCTK Corpus: English multi-speaker corpus for CSTR voice cloning toolkit (version 0.92), 2019.
4. J. H. DiBiase. A high-accuracy, low-latency technique for talker localization in reverberant environments using microphone arrays. PhD thesis, Brown University, 2000 (SRP-PHAT).
5. S. Holm. A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2), 1979.
6. C. Chen et al. SoundSpaces: Audio-visual navigation in 3D environments. *ECCV*, 2020.
7. C. Chen et al. SoundSpaces 2.0: A simulation platform for visual-acoustic learning. *NeurIPS Datasets and Benchmarks*, 2022.
8. Y. Yu et al. Sound adversarial audio-visual navigation. *ICLR*, 2022.
9. J. Shen et al. Drift with Devil: Security of multi-sensor fusion based localization in high-level autonomous driving under GPS spoofing. *USENIX Security*, 2020.
10. A. S. Hussain et al. SoundBreak: A systematic study of audio-only adversarial attacks on trimodal models. *ACL*, 2026.
11. Meta Reality Labs Research. RLR-Audio-Propagation. https://github.com/facebookresearch/rlr-audio-propagation.
12. H. Zhang et al. Robust deep reinforcement learning against adversarial perturbations on state observations. *NeurIPS*, 2020.
