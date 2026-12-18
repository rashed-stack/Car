# PROGRESS (docs builder)

**What this means for you.** The founder documents describe revision C of the design. `check_docs.py` checks every figure in them against the spec, the 3D model, the simulation and the other packages' records, and the 38 founder decisions against the spec; it passes. Nothing here has been tested on hardware.

Done: all documents brought to revision C (STATUS, SAFETY_AND_COMPLIANCE, BUILD_GUIDE, RISKS, FOUNDER_DECISIONS, PRD, VERIFICATION, README, WEEK_12_FILM, BOM, SPEC_ISSUES, BUSINESS, WIRING, COMPETITIVE, NAME, GLOSSARY, ANTHROPIC_QUESTIONS); bom.py, gen_risks.py and check_docs.py updated for revision C; test_check_docs.py planted figures moved to revision C wording.
Earlier: all 13 documents, SPEC_ISSUES, bom.py (BOM.csv/BOM.md), gen_risks.py (RISKS.md), check_docs.py, README, VERIFICATION, .gitignore (revision A); revision B log in PROGRESS_REVB.md.
In progress: nothing.
Next (if resumed): re-run the three scripts after any spec.json change and fix flagged documents.
