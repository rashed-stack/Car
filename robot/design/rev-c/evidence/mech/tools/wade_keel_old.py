"""Runs cad/wade_keel.py with the revision B keel pattern (comparison only)."""
import os, sys
sys.path.insert(0, os.getcwd())
from risha_cad.core import SPEC
SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"] = [[40, 25], [40, -25], [-40, 25], [-40, -25]]
import wade_keel
sys.exit(wade_keel.main())
