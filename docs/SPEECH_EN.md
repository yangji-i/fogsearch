# FogSearch Final Presentation — Speaker Script (English)

Matches `FogSearch Final presentation.pptx` slide by slide (the same text is in each slide's speaker notes). Main talk: slides 1–17, about 12 minutes at 150 words per minute (13–14 minutes at a relaxed pace). Slides 18–19 are backup for questions.


## Slide 1 · When Should a Search Agent Stop Trusting Audio?
*≈ 35 s*

Hi everyone. We are Xiao Feng and Yang Ji. Our project asks a simple question: when should a search agent stop trusting what it hears? A robot looking for a person can often hear them before it can see them, but sound can be distorted by walls, and it can be faked. We built a search task where the audio really comes from simulated speech in a room, an attacker plays a fake voice, and we measure when listening starts to hurt and whether the robot's own vision can catch the lie.

## Slide 2 · When should a multimodal agent keep trusting a modality, and when should it stop?
*≈ 35 s*

The general question is about multimodal agents. Fusing inputs is great when every input is reliable. But if one channel is being manipulated, an agent that keeps trusting it can end up worse than an agent that ignores it completely. We want to measure exactly when a modality turns from an asset into a liability, how much calibrated trust can recover, and whether another modality, here vision, can detect the problem. Compared with our project update, the audio is now physically simulated from real speech, and the walls really block and reflect sound.

## Slide 3 · Setup: find a hidden person with sight and sound
*≈ 50 s*

Here is the task. It is a twelve by twelve grid of half-meter cells, so a six by six meter room, with up to three interior walls that each have a door. The robot, the orange dot, sees two cells around it, but not through walls, and it remembers which cells it has already seen empty. The person, the dashed circle, is hidden. In this example the straight line to the person goes through two walls, so there is no direct sound path. A loudspeaker, the orange diamond, plays another voice six decibels louder, and the estimated direction, the cone, points at the decoy instead. Our metric is how many steps the robot needs to see the person, with a cap of eighty.

## Slide 4 · Walls bend sound: accurate in open rooms, biased or silent behind walls
*≈ 55 s*

This is the biggest change since our update. We no longer add noise to a bearing. Every step we take half a second of real VCTK speech, render it through the actual room with the image-source method, so interior walls both reflect and block sound, mix the target and the decoy at six microphones, and estimate the direction with SRP-PHAT. If the sound is too weak, the robot gets no direction. The bars show the median honest error per step by number of walls: about one degree in an open room, six degrees with one wall, and around twenty degrees with two or three walls, where a third of the steps get no direction at all. We validated the chain first: cardinal directions come back exactly, and blocked direct paths are exactly zero.

## Slide 5 · One agent with a trust weight, two decoys
*≈ 55 s*

The agent is a Bayesian belief map, not an LLM, so trust is a variable we can control. It keeps a score for every cell, removes cells it has seen empty, and adds evidence from each heard direction. Trust enters as a mixture: with probability lambda the reading is a real direction, otherwise it is uninformative. Lambda one is full trust, lambda zero is the audio-blind agent. We changed this from the exponent in our proposal, because with an exponent intermediate values barely changed the route. There are two decoys: a random one that jumps to a new side at every attack, and a coherent one that stays put, so its lies are consistent. On top of that we test two checkers, a temporal one and a map one, and a flagged step is simply skipped.

## Slide 6 · Hypotheses
*≈ 45 s*

We test the hypotheses from our proposal. H1 is the trust boundary: honest audio should help, but strong and frequent decoys should make it a liability. H1a says a coherent decoy is worse than a random one when the actual error size is matched, and H1b says a trust level tuned on separate layouts beats full trust. H2 says the map check catches more fooled steps than the temporal check, because vision can contradict a consistent lie. H3 is about walls, and H4 asks whether real, correlated acoustic errors hurt more than the same errors shuffled. Four of these were written down as confirmatory tests before we looked at the test results, and we correct them with Holm.

## Slide 7 · Agents and controls
*≈ 55 s*

These are the agents and controls. The oracle gives a lower bound, and the audio-blind agent defines delta, the number of steps that audio saves. Full trust is the main agent we attack. The calibrated-lambda agent picks its trust level on separate tuning layouts for each attack; it knows the attack setting, so it is a reference, not a deployable defense. The temporal, map and combined checkers have thresholds set to five percent false alarms on honest tuning runs, and the perfect checker is the ceiling for any detector. The last two rows separate perception from reasoning: we replace the estimated direction with the true arrival direction, or the straight line, and we shuffle errors to test correlation. Splits are 40 calibration, 40 tuning and 200 test layouts, 32,800 paired episodes in total.

## Slide 8 · Honest audio cuts search time by 43%
*≈ 40 s*

First, the precondition: honest audio has to help. It does. The audio-blind agent needs about 23 steps on average, the agent that fully trusts honest audio needs 13, and the oracle needs about 9. That is almost ten steps, or 43 percent, saved, and the confidence interval, computed by resampling floor plans, is far from zero. Adding the map check without any attack changes almost nothing, so the defenses are cheap when nothing is wrong. Note that these numbers are with real acoustics through walls, so audio is genuinely useful even when it is biased.

## Slide 9 · Strong, frequent decoys make full trust slower than not listening
*≈ 45 s*

This is the main RQ1 result. Each cell shows delta for the fully trusting agent: blue means audio still helps, red means it has become a liability, and n.s. means the confidence interval includes zero. Rows are the decoy offset, columns the attack frequency. At a low frequency audio still helps everywhere. As the offset and frequency grow, delta turns negative: 11 of 24 settings have a negative mean, and the worst is the random decoy at 180 degrees on every step, minus 23 steps. Unlike in our update, the coherent decoy is not clearly worse than the random one here; at 180 degrees the random decoy is actually more damaging.

## Slide 10 · Three takeaways from RQ1
*≈ 45 s*

Three takeaways. First, full trust breaks: in 11 of 24 attack settings listening is slower than not listening at all. Second, calibrated trust fixes most of it. Choosing lambda on separate tuning layouts saves 7.7 steps on average over full trust, which is significant after Holm correction, and only 2 of 24 settings stay negative. Interestingly, lambda zero was never chosen, so even under strong attacks partial trust beats turning audio off. Third, H1a was not supported: when we match the actual error size, the coherent decoy is not worse than the random one. In our update the coherent decoy looked much worse, but that comparison did not control for the actual error size.

## Slide 11 · Checks shrink the red region; calibrated trust removes most of it
*≈ 45 s*

Here are the defenses, random decoy on top and coherent decoy below. From left to right: no defense, the temporal check, the map check, both checks, and calibrated lambda. Both checks clearly shrink the red region, and the combination is best: averaged over all 24 settings, delta goes from minus 1.9 with no defense to plus 0.8 with the temporal check, plus 2.0 with the map check, and plus 3.4 with both. Calibrated trust is at plus 5.8, but remember it knows the attack setting. A perfect checker that skips exactly the fooled steps would reach plus 8.8, so detection, not what to do after detection, is still the bottleneck.

## Slide 12 · Three takeaways from RQ2
*≈ 45 s*

Three takeaways for RQ2. First, H2 holds: when the decoy points into space the robot has already seen, the map check catches 55 percent of fooled steps and the temporal check only 28 percent, at the same five percent false-alarm rate. Vision can contradict a lie that is perfectly self-consistent. Second, the temporal check behaves as predicted: it catches random decoys more often than coherent ones, and it catches coherent ones later. Third, there is still a lot of headroom: both checks together reach plus 3.4 on average, while a perfect checker reaches plus 8.8. The limitation of the map check is clear: it only helps when the decoy points somewhere the robot has already looked.

## Slide 13 · Walls make audio less accurate, but more valuable
*≈ 45 s*

H3 was only half supported. As predicted, walls make the audio worse: the median error goes from one degree to twenty, up to 37 percent of steps get no direction, and the map check raises more false alarms. But the benefit of audio does not shrink. It grows, from about 8 steps with no walls to 11 or 12 with two or three walls. The reason is that walls cut vision short, so the audio-blind robot slows down even more, from 17 to 28 steps. Even a biased direction is valuable when you cannot see far. These subgroups are smaller, 50 layouts each, so we treat this as descriptive.

## Slide 14 · Perception vs reasoning: where the lost steps go
*≈ 45 s*

Where do the lost steps come from? We swap one factor at a time: the estimated direction for the true arrival direction, then for the straight-line direction, and full trust for calibrated trust, in both orders. Under a coherent decoy the agent needs about 20 extra steps over the oracle, and about 12 of them come from over-trust, whichever order we use. Estimation error contributes almost nothing, because the microphone array is right that the loudest sound comes from the decoy. So the failure is in reasoning, not in perception. And H4 was not supported: real acoustic errors along a route hurt no more than the same errors shuffled.

## Slide 15 · Scorecard
*≈ 35 s*

Here is the scorecard. H1, H1b, and H2 parts one and two are supported. H2 part three is only partly supported, because detection delays are censored when a decoy is never caught. H3 is half supported: walls do hurt the audio, but they make it more valuable. H1a and H4, the two predictions about consistency and correlation of errors, were not supported. We think the negative results are informative: in this setting what matters is how much the agent trusts a reading, not the temporal structure of the errors.

## Slide 16 · Don’t trust sound fully, and don’t stop listening
*≈ 40 s*

To conclude: honest audio helps a lot, even through walls. But a fully trusting robot can be fooled into being slower than one that never listens. Treating each reading as true with some probability keeps the benefit almost everywhere, and vision is a useful lie detector, though only for lies that point at places the robot has already checked. Most of the damage comes from reasoning, not perception. The main limits are that this is a 2D simulation with four speech clips, and that our calibrated agent knows the attack setting. The natural next step is to estimate trust online, and to test with real recordings.

## Slide 17 · Thank you! Questions?
*≈ 10 s*

Thank you. We are happy to take questions. The code, all result files and the report are in our repository.

## Slide 18 · Appendix · Since the update (backup)
*≈ 30 s*

This backup slide lists how we addressed the open issues from our project update. The biggest changes are the audio front end, which now uses real speech and walls that block sound; choosing trust on separate tuning layouts; and the mixture form of trust, which fixed our over-confident likelihood. We also compared the checkers at several false-alarm rates and matched actual error sizes for H1a. We did not change the all-or-nothing fallback or the window-based temporal check.

## Slide 19 · Appendix · Limitations (backup)
*≈ 30 s*

Backup slide on limitations, in case of questions. The acoustics are a 2D image-source simulation with three reflections and no diffraction, so some positions are silent. We use four speech clips. The calibrated agent knows the attack. Its selected trust level jumps between neighboring settings because the tuning curve is flat. The empty room geometry is shared across splits, and only our four pre-specified tests are corrected for multiple comparisons.

## Likely questions (short answers)

**Why not an LLM/VLM agent?** We needed trust to be a variable we can set and sweep. A belief-map agent makes λ = 0 exactly audio-blind and λ = 1 exactly full trust. The optional VLM pilot from the proposal was not run.

**The calibrated agent knows the attack. Isn't that cheating?** Yes, which is why we call it a reference, not a defense. It shows how much calibrated trust could recover; estimating λ online is our main next step.

**Why did the coherent decoy look worse in the update but not now?** The update compared decoys at the same nominal offset, not the same actual error. Once we match the actual error size, the difference disappears (+0.25 steps, CI [−4.5, 4.9]).

**Is the audio realistic?** It is real speech rendered through the actual room geometry, with reflections and blocking, then SRP-PHAT on six microphone channels. It is still 2D, order 3, without diffraction, and uses four speech clips.

**Why does the map check only help sometimes?** It can only reject a direction that points exclusively at cells the robot has already seen empty. A decoy pointing into unexplored space looks plausible to it.
