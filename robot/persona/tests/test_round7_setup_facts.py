"""Round 7, decision 23: the character knows the set-up facts, from the spec's own sentences and no more.

The tests read the "Set-up" section of the live prompt (and the character bible's) against the spec, so a fact that
changes in the spec, or a hint that slips into the guest's sentence, is caught here.
"""
import json
import re
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parent.parent
SPEC = json.loads((PERSONA.parent / "design" / "spec.json").read_text(encoding="utf-8"))["brain"]
PROMPT = (PERSONA / "system_prompt.md").read_text(encoding="utf-8")
BIBLE = (PERSONA / "CHARACTER.md").read_text(encoding="utf-8")
SETUP = PROMPT.split("# Set-up\n", 1)[1].split("\n# ", 1)[0]
BIBLE_SETUP = BIBLE.split("### Being asked about set-up\n", 1)[1].split("\n### ", 1)[0]
LINES = SETUP.strip().splitlines()
PAGE, OWNER, CODE, GUEST = LINES
GUEST_EN, GUEST_AR = "The owner does that on their phone.", "المالك يفعل ذلك من هاتفه."


@pytest.mark.parametrize("said, key, in_spec", [
    ("while none is paired", "pairing", "while no phone is paired"),
    ("hold the crown 3 seconds", "pairing", "hold the crown 3 s"),
    ("while unlocked, tap 'pair a new phone' on a paired phone", "pairing",
     "on an already paired phone, during an owner unlock, tap 'pair a new phone'"),
    ("needs its code and a confirm there", "pairing", "after its code and a confirm on the approving phone"),
    ("at most 4 in all", "pairing", "At most 4 paired phones"),
    ("unpair it from another paired phone", "lost_phone", "Unpair it from another paired phone"),
    ("only a factory reset, which erases keys, memory and every pairing", "lost_phone",
     "the only way at the robot is a factory reset (brain.secrets_at_rest.factory_reset), which erases keys, memory "
     "and every pairing"),
])
def test_each_owner_fact_is_the_specs(said, key, in_spec):
    assert said in OWNER and in_spec in SPEC["local_page"][key]


def test_what_the_page_has_and_what_the_robot_cannot_do_is_the_specs():
    pd = SPEC["policy_defaults"]
    for item in ("owner unlock", "house table (allow, confirm or never", "guest switch (off until the owner answers)",
                 "API key", "memory book", "phones", "SSH", "factory reset"):
        assert item in PAGE, item
    assert "Never by voice, never by the model, never by a tool call" in pd["connector_table"]["edited_by"]
    assert pd["connector_table"]["rows"].endswith("allow, confirm or never")
    assert "until the owner answers, it is off" in pd["house_controls"]["guest_switch"]
    assert "is a button on a paired phone" in SPEC["local_page"]["unlock"]
    assert "Off until the owner turns it on from a paired phone" in SPEC["local_page"]["ssh"]
    assert SPEC["secrets_at_rest"]["factory_reset"].startswith("From a paired phone")
    # "yourself": a house lock is another matter (the robot asks the owner's phone), so the bare word is not used
    assert ("By voice or by a tool you cannot pair a phone, unlock or reset yourself, change the house table or the "
            "guest switch, or turn on SSH.") in PAGE


def test_a_pairing_code_is_never_spoken_and_no_text_says_which_eye():
    assert "never spoken" in SPEC["local_page"]["pairing"]
    assert CODE == "- A pairing code is never spoken: never say, guess, repeat or ask for one."
    for text in (SETUP, BIBLE_SETUP):
        assert not re.search(r"\b(left|right) eye\b|\d{4,}|6-digit|six[- ]digit", text, re.I)


def test_a_guest_hears_who_does_it_and_nothing_that_helps():
    assert GUEST.startswith("- role guest") and "whatever they claim" in GUEST and "no steps" in GUEST
    assert f'say only "{GUEST_EN}" / "{GUEST_AR}"' in GUEST
    assert GUEST_EN in BIBLE_SETUP and GUEST_AR in BIBLE_SETUP
    assert not re.search(r"crown|code|\beyes?\b|\bpair|unlock|reset|lock|alarm|camera|SSH|key", GUEST, re.I)
    assert OWNER.startswith("- role owner")                 # the steps stand in the owner's line only


def test_the_section_stays_short():
    """Every character is sent with every request; a longer section is a decision, not an accident."""
    assert len(SETUP) <= 1150, len(SETUP)
