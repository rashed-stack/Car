# Progress (brain core builder)

Done (all tested; counts are the last run in this container):
- risha_brain.link.codec + tests/test_codec_vectors.py (180)
- risha_brain.simtime (SimLoop, run_sim, sim_test)
- risha_brain.virtual_mcu (core.py, server.py, __main__.py) + tests/test_virtual_mcu.py (74), tests/harness.py
- risha_brain.link.link + transport.py + tests/test_link.py (13, real time over TCP + pty + subprocess CLI)
- risha_brain.body (body.py, devices.py, gestures.py) + tests/test_body.py (18, sim time), tests/simstack.py
- risha_brain.tools (schema.py, toolbox.py) + tests/test_tools.py (35)
- risha_brain.policy + tests/test_policy.py (30)
- risha_brain.reflex + tests/test_reflex.py (12)
- examples/quickstart.py, examples/measure_latency.py (both run)
- API.md, README.md, SPEC_ISSUES.md, VERIFICATION.md

In progress:
- nothing

Next (for whoever continues): compare the virtual controller with the C++ host build once it exists
(same SIM_INPUT scripts on both); per-connector table for "sends / deletes / shares / pays" in
policy; self-collision check for clips; a brain-alive GPIO driver.
