#!/bin/bash
for t in robotA robot; do
  cd /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/poses/$t/brain
  echo "== $t"; timeout 2400 nice -n 19 python3 -m pytest tests/test_body.py tests/test_tools.py tests/test_fix_review_persona.py tests/test_open_proposals.py tests/test_fix_firmware_alignment.py tests/test_reflex.py -q -p no:cacheprovider 2>&1 | grep -E "passed|failed|^FAILED|^ERROR" | tail -n 30
done
