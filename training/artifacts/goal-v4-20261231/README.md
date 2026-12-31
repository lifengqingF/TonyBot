# V4 learned target + bounded force servo, nominal gate PASSED
Source b4cde3b265a516656136954b95bad7919b4abfd5, 7514 actual simulator observation/action/target transitions from 120 demonstration rollouts, seed8401, 60 epochs. Learned policy state_dict SHA256 2a64c63e3162bd07c66c8d6465221996acc8614af7fd543f81b6ea57c8bd6cc7; archive OpenHand_V4_Hybrid_Training.zip SHA256 0310f7d266684383e76be44bfbe5e0b93b61c050e1dccbf64fd2979e681270a2 (1,782,544 bytes).
Independent developer test 12/12 across all commands/sequence, then preregistered nominal seed20270102:
| Controller | GRASP | HOLD | RELEASE | SEQUENCE | Sequence median seconds (success only) |
|---|---:|---:|---:|---:|---:|
| fixed |20/20|13/20|20/20|13/20|6.50|
| old force|20/20|13/20|20/20|13/20|6.40|
| new teacher|20/20|20/20|20/20|20/20|6.60|
| trained hybrid|20/20|20/20|20/20|20/20|6.60|
Zero nominal drop/unsafe. Hybrid medians GRASP2.45s, HOLD2.00s, RELEASE2.20s. Same physical criteria as V3, same nominal range, fresh independently prescribed seed; no generalization assertion beyond range. Stage motion scripted (1.3s lower/lift; HOLD intentional2s). Semantic geometry from simulator truth, not camera detector. Improvement is reliability (not speed relative to successful rule cases).
Fresh stress seed20002: trained hybrid GRASP8/10, HOLD5/10, RELEASE8/10, sequence3/10 (1 sequence drop, 4 hold drift, 2 no lift); teacher same count. Baselines complete 1/10 each. Two invalid start conditions for individual hold/release counted failures. Pressure test not passed; do not deploy to hardware. This is qualified nominal simulation success. 
Next bounded speed comparison: independent dev seed8442 reference with RELEASE 5.5N vs 6.5N target, both 12/12 release and sequence, medians 2.1 vs 2.2s release and 6.475 vs 6.55s sequence; do not infer trained speed. Train new policy separately and test both on same fresh nominal seed20270103 and stress seed20003 before choosing.
