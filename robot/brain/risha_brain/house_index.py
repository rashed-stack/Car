"""Round 7, the house step, fix round 2 (HOUSE-R101): the owner's table with what depends on it alone worked out once,
when it is loaded, beside the event loop (Policy.prepare_policy_folder in the loader's thread). A question or a decision
about a large house then only looks things up; the stop and the heartbeat never wait for it.

A plain dict in the place of a HouseTable (the in-process door, the tests, the evaluation) has no index: every reader
then walks the rows as it always did, with the same answer. A HouseTable that is changed after it was built drops its
index by itself, so an index never speaks for another table.
"""
from __future__ import annotations

import copy

from .house_rule import area_id_of


class HouseRow(dict):
    """One row of a HouseTable: a change to it tells the table."""

    __slots__ = ("table",)

    def __deepcopy__(self, memo):
        return copy.deepcopy(dict(self), memo)

    def __reduce_ex__(self, protocol):
        return dict, (dict(self),)


class HouseTable(dict):
    """The product's device rows. `names`: a TableIndex; `spoken`: what the question's text needs (confirm_text.Spoken);
    both None until build() and again after any change. `version` counts the changes."""

    __slots__ = ("version", "names", "spoken")

    def __init__(self, rows=()):
        super().__init__()
        self.version, self.names, self.spoken = 0, None, None
        for e, row in dict(rows).items():
            r = HouseRow(row)
            r.table = self
            super().__setitem__(e, r)

    def changed(self):
        self.version += 1
        self.names = self.spoken = None

    def build(self, spoken=None):
        self.names, self.spoken = TableIndex(self), spoken
        return self

    def __deepcopy__(self, memo):
        return {e: copy.deepcopy(r, memo) for e, r in self.items()}

    def __reduce_ex__(self, protocol):
        return dict, ({e: dict(r) for e, r in self.items()},)


def _telling(name: str, tell):
    plain = getattr(dict, name)

    def method(self, *args, **kw):
        try:
            return plain(self, *args, **kw)
        finally:
            tell(self)
    method.__name__ = name
    return method


for _name in ("__setitem__", "__delitem__", "__ior__", "update", "setdefault", "pop", "popitem", "clear"):
    setattr(HouseRow, _name, _telling(_name, lambda row: row.table.changed() if hasattr(row, "table") else None))
    setattr(HouseTable, _name, _telling(_name, HouseTable.changed))


class TableIndex:
    """The rows by name and by area, read as house_rule.row_names and house_rule.area_reach read them."""

    __slots__ = ("by_name", "by_area", "no_area", "by_area_id")

    def __init__(self, table: dict):
        self.by_name: dict[str, list] = {}
        self.by_area: dict[str, list] = {}
        self.no_area: list = []
        self.by_area_id: dict[str, list] = {}              # fix round 3 (HOUSE-R201): house_rule.area_by_id
        for e, row in table.items():
            self.by_name.setdefault(str(row.get("name", "")).strip().lower(), []).append(e)
        for e in sorted(table):
            area = str(table[e].get("area", "")).strip().lower()
            if area:
                self.by_area.setdefault(area, []).append(e)
                self.by_area_id.setdefault(area_id_of(area), []).append(e)
            else:
                self.no_area.append(e)
