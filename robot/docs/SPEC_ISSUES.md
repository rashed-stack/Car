# Spec issues found while writing the founder documents

Each item: what the sources say, the evidence, and what these documents did instead. Nothing in `design/` was edited.

1. **Open decisions have no dates or owners.** `spec.json` `open_decisions` is a list of plain strings. The task asks for "what happens if it is not decided by its date". Used: dates read from the twelve-week plan (`plan.weeks`) and the decision text itself (e.g. "Decide in month 4", "in week 1", "before leg hardware is built", "before anything is printed"). Each date in FOUNDER_DECISIONS.md is marked as read from the plan.

2. **Legs in public: two rules conflict.** `open_decisions[0]` and `mobility.week_12_video` treat the week-12 film, with Wade walking in simulation and a leg on the rig, as a candidate "first public proof". `undercarriages.wade.cost` (MASTER_SPEC 9.9) says "legs are not mentioned in public until gate GL5 is passed". Used: both quoted; the founder decides (FOUNDER_DECISIONS.md item 1). WEEK_12_FILM.md marks the leg segment "internal unless the founder decides otherwise".

3. **Wheel motor figures.** Spec: rated 0.2 N-m, stall 0.25 N-m (placeholder), 250 g. Research brief 06 (listings): 0.25 N-m rated, 0.85 N-m locked-rotor, about 260 g; noise up to 48 dB(A) against the 35 dB(A) gate; supply range conflicts (11-22 V or 9-28 V). Used: spec figures in all budgets; brief 06 quoted beside them; noise and the low-voltage test added to the gate G0 checklist in BUILD_GUIDE.md as brief 06 suggests.

4. **Desk-edge margin at 0.35 m/s.** Spec stop distance 37.6 mm against a 40 mm sensor lead (2.4 mm margin). Simulation: 0.7 mm. Used: day-one default stays 0.20 m/s; 0.35 m/s only where the depth sensor confirms 300 mm of floor (spec rule), and the sim finding listed in SAFETY_AND_COMPLIANCE.md and RISKS.md.

5. **Knock force.** Spec `contact_forces_N`: 8 N at the bill tip. Simulation: 9.1 N steady but 18-31 N peak at impact, because a torque cap does not bound an impact. Used: 8 N quoted as the spec's steady figure, the sim peak quoted beside it, and a force-plate measurement added to the safety checks.

6. **Brake margin.** Spec 2.99 (pitch-over 5.98 m/s2 / brake 2.0 m/s2). Simulation: 2.5 when the brake is applied as a step. Used: both quoted; the sim's ramp recommendation added to the first-motion checks.

7. **Gateway running cost is missing.** `open_decisions[6]` calls the gateway "the only recurring cost we would carry", but no figure is given anywhere in the spec or briefs. Used: "not given in the sources" in FOUNDER_DECISIONS.md and BUSINESS.md.

8. **Trademark search, counsel and workstation costs are missing.** Needed for decisions 2, 9 and 10. Used: "not in our sources; get a quote".

9. **Model identifiers in the spec and briefs.** The spec and briefs name specific model tiers and versions (e.g. in `brain.model_routing`, `plan.weeks`). The document rules forbid model identifiers in these files. Used: "the small fast model" and "a larger model" in every document.

10. **Gulf certification figure.** Brief 05 gives USD 8,000-20,000 for three Gulf countries in its headline and USD 1,000-3,000 per country in section 2.4, and flags the mismatch itself. Used: both, with the brief's own note.

11. **Founders' batch inventory cash is not stated.** The spec gives landed cost per unit and the batch size (200-300) but no cash figure. Used: the product, computed in BUSINESS.md by `check_docs.py`'s derived-value table and labelled as arithmetic on spec estimates.

12. **Spec `price.contribution_usd` for USD 1,399 is not given.** Decision 3 offers USD 1,399 but the spec computes contribution only at USD 1,499. Used: computed in BUSINESS.md with the same per-unit costs and labelled as derived.
