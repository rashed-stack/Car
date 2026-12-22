"""risha_setup: the set-up program (setupd) of the robot, run as the Linux user `setup`.

Round 7, stage S1 (the core): the HTTPS page, pairing, sessions, the owner unlock record, the request checks, the
audit of set-up, the atomic store and the client side of the link to the brain (mindd). The design is
`design/rev-c/round7/DESIGN-SETUP.md`; section numbers in comments are that file's. Nothing in this package talks
to the spine, changes a limit, a speed or a time budget, or changes how the robot drives."""

__version__ = "0.1.0"
