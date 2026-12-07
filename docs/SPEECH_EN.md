# FogSearch Final Presentation — Speaker Script (English, plain-language version)
Matches `FogSearch Final presentation.pptx` slide by slide; the same text is in each slide's speaker notes. Written for an audience with no background: no jargon, everyday analogies, and only one or two key numbers per slide. Statistical detail is in the Q&A section at the end. Main talk: slides 1–22, about 15–16 minutes. Slides 23–25 are backup.

## Slide 1 · Title
*≈ 30 s*

Hi everyone, we're Xiao Feng and Yang Ji. Imagine a robot searching a building for a person. Very often it can hear the person before it can see them. But what if someone plays a fake voice through a loudspeaker, to lead the robot the wrong way? Our project asks a simple question: when should a robot stop believing what it hears? And can it use its own eyes to catch the fake?

## Slide 2 · The question
*≈ 25 s*

Here is the bigger idea. Many AI systems today combine several senses: cameras, microphones, GPS. Combining them is great when every sense is honest. But if one of them is lying, a system that keeps believing it can end up doing worse than a system that never listened at all. We want to find out exactly when that flip happens, and what helps.

## Slide 3 · Why it matters
*≈ 55 s*

Why should we care? First, it is practical. Rescue robots work in smoke, in rubble, and behind walls, where sound is often the first clue. Second, sound is cheap to fake: a loudspeaker is enough. And tricks like this already work on real systems. Fake GPS signals can steer self-driving cars off course, fake audio can fool AI models that use sound and images together, and fake sounds can mislead robots that learned to navigate by sound. Why is it interesting? Because it goes against the intuition that more information is always better. And earlier robot studies trained black-box policies, so you could not see where the trust went wrong. We turned trust into a dial we can control, we simulate how sound really travels through a room, and we let the robot's eyes check its ears.

## Slide 4 · Setup
*≈ 50 s*

Here is our test world, seen from above. It is a small room, six by six meters, split into a grid of squares. The dark bars are walls, each with a door. The orange dot is the robot. It can only see two squares around it, the blue area, and it cannot see through walls. It remembers which squares it has already checked. The dashed circle is the hidden person. The orange diamond is the attacker's loudspeaker, playing a different voice, a bit louder. The cone shows where the robot thinks the sound is coming from, and here it points at the fake, not at the person. We count how many steps the robot needs to find the person.

## Slide 5 · How the robot hears
*≈ 45 s*

How does the robot hear? We do not just make up a direction. We take real recorded speech, simulate how it bounces around this exact room, and record it with six virtual microphones on the robot. Sound reaches each microphone at a slightly different time, and from those tiny differences the robot works out where the sound came from. Walls matter a lot. In an open room, the direction is off by only about one degree. With two or three walls in the way, it is off by about twenty degrees, and about a third of the time the robot cannot tell the direction at all. Before the main experiment, we checked that this simulation behaves correctly.

## Slide 6 · The robot and the attacker
*≈ 65 s*

The robot keeps a map of guesses: for every square, how likely is it that the person is there? Squares it has seen empty drop to zero. Each time it hears a direction, squares in that direction become more likely. The key part is a trust dial, which we call lambda. Think of a stranger pointing down the street and saying 'she went that way'. Lambda is how much you believe them. At one, the robot believes every sound. At zero, it ignores sound completely. The attacker has two styles. A random decoy jumps to a new spot every time. A fixed decoy stays in one place, so its lies are consistent. We also give the robot two lie detectors. The time check asks: do my last four directions all point to one spot? The map check asks: is this sound pointing only at places I have already checked and found empty? If so, it is probably fake.

## Slide 7 · Our predictions
*≈ 35 s*

Going in, we made a few predictions. First, honest sound should help, but a strong enough attack should make listening worse than not listening. Second, a fixed decoy should be more dangerous than a random one, and setting the trust dial carefully should beat trusting everything. Third, the map check should catch more fakes than the time check, because your own eyes can contradict even a very consistent lie. We also predicted that walls would make sound less useful. Let us see which of these held up.

## Slide 8 · Who we compare
*≈ 45 s*

To make fair comparisons, we run several versions of the robot on exactly the same maps. One cheats: it knows where the person is, so it shows the best possible result. One never listens; that is our baseline. One trusts every sound. One has its trust dial tuned in advance on separate practice maps. Note that it knows which attack to expect, so it is a reference point, not a real defense. Others use the lie detectors. And a few versions are given perfect inputs, so we can tell whether problems come from hearing wrong or from believing wrong. In total we ran about thirty-three thousand searches, and the practice maps and the test maps never overlap.

## Slide 9 · Honest sound helps
*≈ 25 s*

First question: with no attacker, does listening help? Yes, a lot. Without sound, the robot needs about twenty-three steps. With sound, about thirteen. The cheating robot needs nine. So honest sound cuts the search by about forty-three percent. And this is a solid result: the gap is much bigger than the normal variation from map to map. Turning on the lie detectors here costs almost nothing.

## Slide 10 · When listening backfires
*≈ 45 s*

Now we turn on the attacker. Each square in this chart is one attack setting. Going right, the attacker fakes the sound more often. Going down, the fake comes from further away from the real person. Blue means listening still helps. Red means listening now makes the robot slower than not listening at all. On the left is the random decoy, on the right the fixed one. When attacks are rare, it is all blue. When fakes are frequent and far off, it turns red. In the worst case, the robot needs twenty-three extra steps. 'n.s.' means the difference is too small for us to be sure about.

## Slide 11 · Comparing the attacks
*≈ 60 s*

Here is the same result drawn as curves, which makes it easier to compare the attacks. Going right, the sound is faked more often. Higher means listening saves more steps. Below the red line, listening is worse than not listening at all. On the far left, with no attack, listening saves about ten steps. Every line goes down as the attacker fakes more often. Three things stand out. The most damaging attack is a random decoy on the opposite side from the real person, the dark solid line: when half of the sounds are fake, the robot already loses eleven steps. A random decoy close to the real person, the top line, barely hurts. And the three dashed lines, the fixed decoy, almost lie on top of each other: for a fixed decoy, how often it lies matters much more than where it stands.

## Slide 12 · Three lessons about trust
*≈ 35 s*

Three things to remember. One: a robot that trusts everything is in trouble in almost half the settings, eleven out of twenty-four. Two: turning the trust dial down, but not all the way to zero, fixes most of it. The tuned robot saves almost eight more steps on average, and only two settings stay red. Interestingly, the best choice was never 'ignore sound completely'. Three, a surprise: the fixed decoy was not more dangerous than the random one, once we compared them at the same amount of error.

## Slide 13 · Do the lie detectors work?
*≈ 40 s*

Here are the lie detectors in action. Same kind of chart as before, now one for each defense. From the left: no defense, the time check, the map check, both together, and the tuned trust dial. The detectors shrink the red area, and using both together works best. But there is still a big gap. A perfect lie detector, which we can simulate because we know which sounds were fake, would do more than twice as well. So the hard part is spotting the fake, not deciding what to do once you have spotted it.

## Slide 14 · Comparing the defenses
*≈ 60 s*

Now the defenses, against the strongest attack: a decoy on the opposite side from the real person. On the left a random decoy, on the right a fixed one. The orange line is the robot that trusts everything, and it falls fastest. The blue lines are the lie detectors; they slow the fall, and using both checks is best. Against the fixed decoy, both checks keep the robot close to zero even when every sound is fake, while trusting everything loses nine steps. Against the random decoy, they cut the loss roughly in half, from twenty-three steps to eleven. The grey dashed line is the tuned trust dial, which knows the attack in advance. The green dotted line is a perfect lie detector: it stays above zero everywhere. The gap between the blue lines and the green line is how much better lie detection could still get.

## Slide 15 · Three lessons about lie detectors
*≈ 35 s*

Three takeaways. One: eyes beat the clock. When the fake points at an area the robot has already checked, the map check catches twice as many fakes as the time check, with the same rate of false alarms. Two: the time check is much better at catching the random decoy, because random lies do not line up with each other, while a fixed decoy's lies do. Three: there is still room to improve, because the map check only helps when the fake points somewhere the robot has already been.

## Slide 16 · Walls: a surprise
*≈ 25 s*

Here is a result we did not expect. Walls make hearing worse, as we predicted. But with more walls, sound becomes more valuable, not less. With no walls, sound saves about eight steps; with two or three walls, eleven or twelve. Why? Walls also block the robot's view, so the robot without sound struggles even more. When you cannot see far, even a rough direction helps a lot.

## Slide 17 · Ears or judgment?
*≈ 35 s*

So when the robot gets fooled, what goes wrong: its ears, or its judgment? We tested this by giving it perfect inputs, one piece at a time. The answer is clear: its judgment. Under a fixed decoy, about twelve of the twenty extra steps come from believing too much. The microphones are actually right: the loudest voice really does come from the fake speaker. We also found that it does not matter whether errors come in streaks or at random; what matters is how big they are.

## Slide 18 · Scorecard
*≈ 30 s*

Here is how our predictions did. Most held up: honest sound helps, strong attacks reverse that, tuning the trust dial helps, and the map check beats the time check. The wall prediction was half right. Two predictions failed: the fixed decoy was not worse than the random one, and streaks of errors were not worse than random errors. We think the failures teach us something too: what matters most is how much the robot trusts each sound.

## Slide 19 · Extra: fooling the eyes too
*≈ 65 s*

Our professor asked: what if the attacker fools the eyes too? So we ran an extra, exploratory test on the same two hundred maps. This chart works like before: higher means listening saves more steps, and zero means no attack. The first two panels fool only the eyes. Either the person is camouflaged, or the camera is fed fake 'empty room' views. Here listening becomes even more valuable, saving up to twenty-three steps instead of ten. When you cannot trust your eyes, your ears matter more. The third panel is the sneaky one. The attacker fakes 'empty' views exactly in the direction of the real person, and plays a fake voice. Now the map check thinks the true sound points at an empty area, and throws it away. The last panel lures the robot away and hides the person at the same time. In every case, the perfect lie detector, the green dotted line, still stays above zero.

## Slide 20 · Extra: three lessons
*≈ 55 s*

Three lessons from this extra test. One: when the eyes are fooled, the ears come to the rescue. With fake empty rooms, a robot that does not listen finds the person only seventy percent of the time; a robot that listens still finds them ninety-six percent of the time. Two: a lie detector can be turned against you. When the attacker also fakes the map, the map check throws away about half of the true sounds, up from eight percent. At a weak attack, the robot with the map check does even worse than the robot that trusts everything. Three: telling real from fake is still the key. A perfect lie detector saves steps under every attack we tried. Remember, this was a quick exploratory test, and this attacker knows where the person is.

## Slide 21 · Conclusion
*≈ 40 s*

To wrap up. Listening helps a lot, even through walls. But believing every sound can make a robot worse than ignoring sound altogether. The fix is not to stop listening, but to believe each sound only partly. The robot's own eyes make a good lie detector, but only for places it has already seen. And most mistakes come from judgment, not from hearing. Our limits: this is a two-dimensional computer simulation, with only four voice recordings, and our tuned robot knew the attack in advance. Next, we would like a robot that adjusts its own trust on the fly, and tests with real recordings.

## Slide 22 · Thank you
*≈ 5 s*

Thank you! We are happy to take questions.

## Slide 23 (backup) · Appendix: since the project update
*≈ 35 s*

This backup slide shows what we changed since our project update. The biggest change is the sound: we now use real recorded speech and walls that really block sound, instead of made-up noise. We also tune the trust dial on separate practice maps, and we changed how trust works so that partial trust actually changes the robot's behavior. Two things we did not change: a flagged sound is still ignored completely, and the time check still looks at the last four sounds together.

## Slide 24 (backup) · Appendix: limitations
*≈ 30 s*

Backup slide, in case someone asks about limitations. The sound simulation is two-dimensional and simplified: sound does not bend around corners or pass through walls, so some spots are completely silent. We used only four voice recordings. The tuned robot knew the attack in advance, and its best dial setting jumps around between similar attacks. And only our four main predictions were checked with the stricter statistics; the rest of the chart is exploratory.

## Slide 25 (backup) · Appendix: references
*≈ 15 s*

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
