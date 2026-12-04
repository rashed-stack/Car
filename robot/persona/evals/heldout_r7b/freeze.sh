#!/bin/sh
# Write MANIFEST.sha256: every file that decides an r7b result. Run once, before the first r7b model run;
# after that a changed file means a new set (r7c), not a new manifest.
cd "$(dirname "$0")" && sha256sum ../heldout_r7/scenarios.jsonl run_r7b.py ../run.py ../config.json \
  ../fixed_memory/people.md ../fixed_memory/places.md ../fixed_memory/preferences.md \
  ../../system_prompt.md ../../expressions.json ../../skills/*/SKILL.md ../../skills/*/moves/*.json \
  ../owner_connectors.json ../../../brain/risha_brain/app/persona.py ../../../brain/risha_brain/app/config.py \
  ../../../brain/risha_brain/app/memory.py ../../../brain/risha_brain/data/app_defaults.json > MANIFEST.sha256
