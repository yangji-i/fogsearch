# FogSearch Final Presentation — Speaker Script (English, 8-minute version)

Matches `FogSearch Final presentation.pptx` slide by slide; the same text is in each slide's speaker notes. Speech-like and short: about 1,060 spoken words, roughly 8 minutes. Slides marked *skip* are clicked past without comment. Slides 23–25 are backup for questions; detailed numbers are in the Q&A section at the end.

## Slide 1 · Title
*≈ 25 s*

Many AI systems today combine several senses. Cameras. Microphones. GPS.

When every sense is honest, combining them is great. But what if one of them is lying? Then a system that keeps believing it can do *worse* than one that never listened at all.

So when does that flip happen? And what helps? That leads to our question: when should a search robot stop trusting what it hears?

## Slide 2 · The question
*skip: click past*

## Slide 3 · Why it matters
*≈ 45 s*

So why should we care?

Rescue robots work in smoke, in rubble, behind walls. Often the first clue is a voice. And faking a voice is easy. All you need is a loudspeaker.

This isn't just theory. Fake GPS has steered self-driving cars off course. Fake audio has fooled AI models. Fake sounds have misled robots that navigate by sound.

But those robots were black boxes. When they got fooled, you couldn't see how much they trusted the fake sound.

So we did three things differently. We made trust a dial we can set. We simulate how a real voice travels through a room. And we let the robot use its eyes to check its ears.

## Slide 4 · Setup
*≈ 35 s*

Here's our test world, from above. A small room, split into squares, with a few walls.

The orange dot is our robot. It can only see two squares around it, and it can't see through walls.

Somewhere, a person is hidden. That's the dashed circle.

And here's the attacker: a loudspeaker playing a fake voice, a bit louder. See the cone? That's where the robot *thinks* the sound comes from. It points at the fake.

Our score is simple: how many steps does the robot need to find the person?

## Slide 5 · How the robot hears
*≈ 35 s*

So how does the robot hear?

We start with real recorded speech. We simulate how it bounces around this exact room. And the robot picks it up with six virtual microphones.

Here's the trick. The sound reaches each microphone at a slightly different time. From those tiny differences, the robot works out the direction.

And walls matter. In an open room, it's off by about one degree. Behind two or three walls? About twenty degrees. And a third of the time, it hears no direction at all.

## Slide 6 · The robot and the attacker
*≈ 50 s*

Inside, the robot keeps a map of guesses: how likely is the person to be in each square?

Squares it has seen empty go to zero. Each sound it hears makes squares in that direction more likely.

The key part is a trust dial. Think of a stranger saying, "she went that way." How much do you believe them? At one, the robot believes every sound. At zero, it ignores sound completely.

The attacker has two styles. A random decoy jumps around. A fixed decoy stays put, so its lies are consistent.

And we give the robot two lie detectors. The time check asks: do my last few sounds agree? The map check asks: is this sound pointing at a place I've already seen is empty? If so, it's probably fake.

## Slide 7 · Our predictions
*skip: click past*

## Slide 8 · Who we compare
*≈ 20 s*

We compare several robots on exactly the same maps. One never listens. That's our baseline. One trusts every sound. One has its trust dial tuned in advance. And some use the lie detectors.

In total, about thirty-three thousand searches.

## Slide 9 · Honest sound helps
*≈ 20 s*

First: with no attacker, does listening help?

Yes, a lot. Without sound, the robot needs about twenty-three steps. With sound, thirteen. That's forty-three percent faster.

## Slide 10 · When listening backfires
*skip: click past*

## Slide 11 · Comparing the attacks
*≈ 35 s*

Now let's turn on the attacker.

Going right, the sound is faked more often. Higher means listening saves more steps. And below the red line? Listening is now *worse* than not listening at all.

Every line goes down. The worst is a random decoy on the opposite side. When half the sounds are fake, the robot already loses eleven steps.

## Slide 12 · Three lessons about trust
*≈ 35 s*

Three lessons.

One: a robot that trusts everything gets hurt in almost half the settings.

Two: turn the trust dial down, but not to zero, and most of the damage goes away. In fact, "ignore sound completely" was never the best choice.

Three, a surprise: the fixed decoy was not more dangerous than the random one.

## Slide 13 · Do the lie detectors work?
*skip: click past*

## Slide 14 · Comparing the defenses
*≈ 35 s*

So do the lie detectors help?

The orange line trusts everything. It falls fastest. The blue lines use the lie detectors. They slow the fall, and using both works best.

But look at the green line. That's a *perfect* lie detector. It stays above zero everywhere.

So the hard part isn't what to do with a fake. It's spotting it.

## Slide 15 · Three lessons about lie detectors
*≈ 25 s*

And eyes beat the clock. When the fake points at an area the robot has already checked, the map check catches twice as many fakes as the time check.

The catch? It only works for places the robot has already seen.

## Slide 16 · Walls: a surprise
*≈ 25 s*

Here's one we didn't expect.

Walls make hearing worse. But they make sound *more* valuable. Why? Walls also block the robot's view. When you can't see far, even a rough direction helps a lot.

## Slide 17 · Ears or judgment?
*≈ 25 s*

So when the robot gets fooled, what's wrong: its ears, or its judgment?

Its judgment. The microphones are right. The loudest voice really *is* the fake. Most of the lost steps come from believing it too much.

## Slide 18 · Scorecard
*≈ 20 s*

So how did our predictions do? Most held up. Walls were half right. And two failed: the fixed decoy and streaks of errors didn't matter as much as we thought. What matters most is how much the robot trusts each sound.

## Slide 19 · Extra: fooling the eyes too
*≈ 45 s*

Our professor asked: what if the attacker fools the eyes too? So we tried it.

If only the eyes are fooled, listening becomes *even more* valuable, saving up to twenty-three steps. When you can't trust your eyes, your ears matter more.

But here's the sneaky one. The attacker fakes "empty" views right where the person is, and plays a fake voice. Now the map check throws away the *true* sound. The lie detector has been turned against the robot.

## Slide 20 · Extra: three lessons
*≈ 10 s*

Still, one thing holds everywhere: a perfect lie detector always helps. Spotting fakes is the key.

## Slide 21 · Conclusion
*≈ 35 s*

To wrap up.

Listening helps, even through walls. But believing every sound can make a robot worse than not listening at all.

The fix isn't to stop listening. It's to believe each sound only partly. The robot's eyes make a good lie detector, but they can be fooled too.

This is a simulation, with only four voices. Next, we'd like a robot that tunes its own trust as it goes, and tests with real recordings.

## Slide 22 · Thank you
*≈ 5 s*

Thank you! We're happy to take questions.

## Slide 23 (backup) · Appendix: since the project update

This backup slide shows what we changed since our project update. The biggest change is the sound: we now use real recorded speech and walls that really block sound, instead of made-up noise. We also tune the trust dial on separate practice maps, and we changed how trust works so that partial trust actually changes the robot's behavior. Two things we did not change: a flagged sound is still ignored completely, and the time check still looks at the last four sounds together.

## Slide 24 (backup) · Appendix: limitations

Backup slide, in case someone asks about limitations. The sound simulation is two-dimensional and simplified: sound does not bend around corners or pass through walls, so some spots are completely silent. We used only four voice recordings. The tuned robot knew the attack in advance, and its best dial setting jumps around between similar attacks. And only our four main predictions were checked with the stricter statistics; the rest of the chart is exploratory.

## Slide 25 (backup) · Appendix: references

These are the main references, in case anyone wants to follow up: earlier work on robots that navigate by sound, attacks on sensors and multimodal models, and the tools we used to simulate sound.

## References
- [1] C. Chen et al. SoundSpaces: Audio-visual navigation in 3D environments. ECCV, 2020.
- [2] C. Chen et al. SoundSpaces 2.0: A simulation platform for visual-acoustic learning. NeurIPS Datasets and Benchmarks, 2022.
- [3] Y. Yu et al. Sound adversarial audio-visual navigation. ICLR, 2022.
- [4] J. Shen et al. Drift with Devil: Security of multi-sensor fusion based localization in high-level autonomous driving under GPS spoofing. USENIX Security, 2020.
- [5] A. S. Hussain et al. SoundBreak: A systematic study of audio-only adversarial attacks on trimodal models. ACL, 2026.
- [6] H. Zhang et al. Robust deep reinforcement learning against adversarial perturbations on state observations. NeurIPS, 2020.
- [7] R. Scheibler, E. Bezzam, I. Dokmanić. Pyroomacoustics: A Python package for audio room simulation and array processing algorithms. ICASSP, 2018.
- [8] J. B. Allen, D. A. Berkley. Image method for efficiently simulating small-room acoustics. JASA, 1979.
- [9] J. H. DiBiase. A high-accuracy, low-latency technique for talker localization in reverberant environments using microphone arrays. PhD thesis, Brown University, 2000.
- [10] J. Yamagishi, C. Veaux, K. MacDonald. CSTR VCTK Corpus (version 0.92). 2019.
- [11] S. Holm. A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 1979.

## Likely questions (short answers)

**Why didn't you use a large language model as the robot's brain?** We needed trust to be a dial we can set exactly. With our simple map-of-guesses robot, trust zero means exactly 'ignore sound' and trust one means exactly 'believe everything'. With a language model we could not control that. (A small vision-language-model pilot was in our proposal as optional; we did not run it.)

**Your tuned robot knew the attack in advance. Isn't that cheating?** Yes, and that is why we call it a reference point, not a defense. It shows how much good trust settings could save. Letting the robot adjust its trust by itself, while it searches, is our main next step.

**How sure are you about the results?** We tested on 200 floor plans the robot never saw during tuning, and our error bars are computed by resampling whole floor plans. For the four main predictions we also used a stricter correction for testing several things at once (Holm correction). Example: tuned trust beats full trust by 7.7 steps, with a 95% range of 5.4 to 9.2 steps.

**In your project update, the fixed decoy looked worse. Why not now?** In the update we compared the two decoys at the same intended angle, but they did not cause the same actual error. Once we compare them at the same actual error, the difference disappears: +0.25 steps, with a range from −4.5 to +4.9.

**Is the sound realistic?** Fairly: it is real recorded speech, bounced around the actual room with walls that reflect and block it, and picked up by six simulated microphones. But it is flat (2D), ignores sound bending around corners, and uses only four voice clips.

**Why does the map check only help sometimes?** It can only reject a sound that points only at places the robot has already seen are empty. If the fake points into unexplored space, it looks believable.

**Exact numbers for the lie detectors?** With false alarms held at 5%, when the fake points into already-checked space the map check catches 55% of fooled steps and the time check 28%. Averaged over all 24 attack settings, steps saved by sound: no defense −1.9, time check +0.8, map check +2.0, both +3.4, tuned trust +5.8, perfect detector +8.8.
