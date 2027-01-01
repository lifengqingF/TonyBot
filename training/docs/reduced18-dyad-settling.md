# La Candeur | Absolute clock, dyad settling and opening transfer

## Corrected count

I wrote 39 performed bars in the prior lower-staff report. Both v1 JSON files already encode **38**. Rechecking the double repeat, first and second endings and final bar on printed page 2 of the 1851 Paris Benoît aîné edition (plate 410 B, BnF IMSLP 888592, PDF p.3) gives the following order. Neither staff fixture was changed. The earlier text remains available at f3ffd05.

| Played bars | Written bars | Eighth offset, inclusive start and exclusive end |
|---|---|---|
| 1–8 | 1–8 | 0–64 |
| 9–16 | 1–8 | 64–128 |
| 17–24 | 9–15 then 16 | 128–192 |
| 25–32 | 9–15 then 17 | 192–256 |
| 33–38 | 18–23 | 256–304 |

Both hands span 304 eighths, 273.6 s at the practice clock of 900 ms/eighth before any setup. The shared clock checks all 23 written measures, each voice including the two in RH 13, and both endings. It merges adjacent tie continuations per voice and pitch. RH 16 holds six eighths. LH 3–4 holds sixteen, LH 8 six, and LH 22–23 carries G3 for nine eighths while C3 enters separately. Rest events occupy time without generating attacks. The resulting 249 right and 159 left planned pitch attacks are score counts only. The isolated LH 17 execution clock still has its own 1.35 s preparation, while this schedule places the same chord at offset 248. No simultaneous two-arm simulation has been run.

## Control and measurements

The command path still uses direct three-view semantics, calibrated rail marks, existing permissions and the common 18-current controller. Each trial uses one assembly with its fixed 7 mm mounting, bed, rail, passive support and mixed caps. No release, drive, 4 N, 0.005 rad, 1 mm, ±20 ms, synchronization or one-span gate changed. Positive mirror pull polarity remains a hardware assumption.

The opt-in dyad profiles collect index and ring marker heights at −210, −190 and −170 ms. They require two confident views per digit, synchronized observations, age ≤45 ms and bounded descent. These exposures precede first contact on the development cases. Only the first and last heights enter the 40 ms velocity difference. The middle exposure is required for continuity. The diagnostic is available after first touch in many trials. Thus this shapes subsequent loading and cannot guarantee prevention of first impact. Missing data latches an abort. An existing later optical index fit relative to measured rail height modulates follow-through, without feedback from key events or contact.

Increasing early current worsened repeated contact. Strong reduction removed splits in some cases but delayed the ring onset by up to 87.5 ms on reference 20313410. The taper1 candidate reduces early index demand by 68 mA and later by 47 mA before velocity adjustment and downstream scaling. The ring uses 70% of that waveform. The estimated index trim gates up to 75 and 93 mA of renewed index and ring demand respectively. This is a hand-tuned intervention tested against tail5.

On reused 20313420–21 × reference20/stackHi40 all three earlier failures passed. The formerly passing 20313421 reference now failed. Strict success changed from 1/4 to 3/4. The two index spans on that regression end and start at physics steps 2742 and 2744. Step 2743 (1371.5 ms) has a 0.5 ms interruption. There are still exactly two note-ons and two releases. The sequence fails the physical gate.

## Independent comparison and decision

Freeze 24312db, then use disjoint right and left mechanics and camera noise seeds. Each seed is evaluated with reference20 and stackHi40, with matched controls within the same hand. The right trial uses the real 7200 ms written RH 10 dyad, the left the 3600 ms LH 17 dyad and full rest. These are distinct gestures and each sample is small.

| Cohort | tail5 | taper1 | Candidate failures |
|---|---|---|---|
| LH 20313620–21 | 2/4 | 1/4 | One 42 ms timing error with short holds and two seven-span rebounds |
| RH 20313630–31 | 2/4 | 0/4 | Three split trials and one 20.5 ms timing error |

The eight candidate trials all produced both key-on/off pairs, with only one strict pass. Maximum force 1.745 N, peak current 0.65959 A, penetration 0.7111 mm, joint excursion 0.00354 rad, minimum finger gap 6.845 mm and minimum case gap 3.1878 mm. No clipping. On RH 20313631 reference the in_index_flex_return branch first went slack at 1383.5 ms with 21 slack steps recorded and six spans. Reject taper1. Its pre-contact speed multipliers on development cases were close to unity and the later index estimate poorly predicts ring behaviour. For example the original 20313620 stackHi and 20313420 reference baseline trims were both near −0.1, with index attacks 11.5 ms late and 17 ms early respectively. Stronger common compensation is poorly supported. A next experiment should independently measure the ring's approach and constrain differential take-up before changing drive demand. Existing unsafe fault recovery limits remain.

## Real left opening

The isolated opening uses a separate, fixed D3-centred keyboard registration (MIDI 35–65), ascending keys and anatomical targets derived from the lower staff clock. The left action maps surveyed lateral positions into the common camera frame. The initial attempt raised KeyError on long thumb load before any result file. The fix maps this load to M10 and is regression tested. Both completed simulations failed.

* On 20313600 reference m1 alone, little C3, middle E3, thumb G3 all registered and released. Onset errors +1.5, +7.5 and +191.5 ms produced a 190 ms spread. There were 16 spans, middle_bend2 excursion 0.005988 rad, and G3 thumb recontact at 8672.5–8694.5 ms after key-off at 8562.5 ms.
* In continuous m1–2 the same three notes occurred. No second chord sounded. The controller aborted at 8411 ms with 22 spans and middle_bend2 excursion 0.005939 rad. M2 needs a fresh C3, index F3 and thumb A3. At receipt 8400 ms the thumb was at −86.375 px versus target −108.230 px, outside the required 8 px. With the inferred fingering, the same thumb must hold G3 until approximately 8550 ms yet be ready one white key farther by 8410 ms. The little finger must release and rearm C3 across that same bar line. A distinct hand position or finger substitution and a physical rearticulation test are needed. Do not remove readiness or count the first chord as accompaniment success.

## Verification

321 reduced18 tests passed. A sparse archive of 24312db independently replayed both taper1 cases for 20313421, one pass and one split, with identical records except runtime. The 52 completed trials including development failures are indexed in reduced18-balance-results.csv. The original score files, earlier right-hand milestone and physical gates remain unchanged.

```powershell
python -m openhand_rl.candeur_clock
python -m openhand_rl.candeur_duet out/match --seed 20313420 20313421 --segment lh17 --shape taper1 taper2 --base reference stackHi
python -m openhand_rl.candeur_duet out/left --seed 20313620 20313621 --segment lh17 --shape taper1 tail5 --base reference stackHi
python -m openhand_rl.candeur_duet out/right --seed 20313630 20313631 --segment chord --shape taper1 tail5 --base reference stackHi
python -m openhand_rl.candeur_duet out/triads --seed 20313600 --segment lh1 lh12 --shape fine --base reference
python -m openhand_rl.survey_audit out/results.csv 'balance-*/[lc]*.json'
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
