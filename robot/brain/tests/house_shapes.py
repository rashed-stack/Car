"""Round 7 (the lead's note N1): the house system's own assistant tools as a real house server declares them
(design/rev-c/round7/HOUSE-SERVER-TRIAL.md, section 2), for the tests of the house rule. Written here a second time on
purpose, not imported from the brain, so that a wrong entry in the brain's own list is found."""

SEL, DOM, ALL = {"name", "area", "floor"}, {"name", "area", "floor", "domain"}, {"name", "area", "floor", "domain",
                                                                                "device_class"}
DECLARED = {
    "HassTurnOn": ALL, "HassTurnOff": ALL, "HassToggle": ALL,
    "HassSetPosition": ALL | {"position"}, "HassLightSet": DOM | {"brightness", "color", "temperature"},
    "HassClimateSetTemperature": SEL | {"temperature"}, "HassClimateGetTemperature": SEL,
    "HassFanSetSpeed": DOM | {"percentage"}, "HassMediaPause": ALL, "HassMediaUnpause": ALL, "HassMediaNext": ALL,
    "HassMediaPrevious": ALL, "HassSetVolume": ALL | {"volume_level"}, "HassSetVolumeRelative": SEL | {"volume_step"},
    "HassMediaPlayerMute": ALL | {"is_volume_muted"}, "HassMediaPlayerUnmute": ALL | {"is_volume_muted"},
    "HassMediaSearchAndPlay": SEL | {"search_query", "media_class"}, "HassVacuumStart": DOM,
    "HassVacuumReturnToBase": DOM, "HassSetState": set(), "HassCallService": set(), "HassEntityAction": set(),
}


def undeclared(tool: str, args: dict) -> bool:
    """The call carries an argument, at any depth, that the real tool does not take: it needs the owner's phone."""
    if tool not in DECLARED:
        return False

    def nested(v):
        return isinstance(v, dict) or isinstance(v, (list, tuple)) and any(map(nested, v))
    return any(k not in DECLARED[tool] or nested(v) for k, v in args.items())
