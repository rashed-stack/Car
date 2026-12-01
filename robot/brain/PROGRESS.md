# Progress (brain core builder)

Done (all with passing tests unless noted):
- risha_brain.link.codec + tests/test_codec_vectors.py (180)
- risha_brain.simtime (SimLoop, run_sim, sim_test)
- risha_brain.virtual_mcu (core.py, server.py, __main__.py) + tests/test_virtual_mcu.py (74), tests/harness.py
- risha_brain.link.link + transport.py + tests/test_link.py (13, real time over TCP + pty)
- risha_brain.body (body.py, devices.py, gestures.py) + tests/test_body.py (18, sim time), tests/simstack.py
- risha_brain.tools + tests/test_tools.py (34), risha_brain.policy + tests/test_policy.py (30)
- risha_brain.reflex written, tests in progress

In progress:
- tests/test_reflex.py

Next: examples/quickstart.py + API.md, README.md, VERIFICATION.md, SPEC_ISSUES.md, final full run
