"""Configuration for the product-mode application.

Two files, both in risha_brain/data/:
  model_routing.json  the only file in this package that names language models (spec brain.model_routing)
  app_defaults.json   paths, speech chunking, local stop words and other decisions of this package

Environment overrides: RISHA_PERSONA_DIR, RISHA_MEMORY_DIR, RISHA_STATE_DIR, RISHA_SKILLS_DIRS (os.pathsep
separated), RISHA_MODEL_ROUTING (path of another routing file).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from ..paths import data_dir

ROBOT_DIR = Path(__file__).resolve().parents[3]          # .../robot


def _load(name: str, env: str | None = None) -> dict:
    path = Path(os.environ[env]) if env and os.environ.get(env) else data_dir() / name
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_routing() -> dict:
    return _load("model_routing.json", "RISHA_MODEL_ROUTING")


@dataclass
class RoleModel:
    """One row of model_routing.json: which model plays a role and how it is called."""
    role: str
    model: str
    thinking: str = "disabled"
    effort: str | None = None
    max_turns: int = 12
    context_guard_tokens: int | None = None
    per_task_budget_usd: float | None = None
    needs_spoken_confirmation: bool = False

    def sdk_kwargs(self) -> dict:
        kw: dict = {"model": self.model, "max_turns": self.max_turns}
        if self.thinking == "disabled":
            kw["thinking"] = {"type": "disabled"}
        elif self.thinking == "adaptive":
            kw["thinking"] = {"type": "adaptive"}
        if self.effort:
            kw["effort"] = self.effort
        if self.per_task_budget_usd:
            kw["max_budget_usd"] = self.per_task_budget_usd
        return kw


@dataclass
class AppConfig:
    defaults: dict
    routing: dict
    persona_dir: Path
    memory_dir: Path
    skills_dirs: list[Path] = field(default_factory=list)
    state_dir: Path = Path("~/.local/share/risha/state").expanduser()
    trusted_skills_dirs: list[Path] = field(default_factory=list)   # shipped with the package (persona/skills)

    def role(self, name: str) -> RoleModel:
        row = self.routing["roles"][name]
        return RoleModel(role=name, model=row["model"], thinking=row.get("thinking", "disabled"),
                         effort=row.get("effort"), max_turns=row.get("max_turns", 12),
                         context_guard_tokens=row.get("context_guard_tokens"),
                         per_task_budget_usd=row.get("per_task_budget_usd"),
                         needs_spoken_confirmation=bool(row.get("needs_spoken_confirmation")))

    @property
    def sdk_env(self) -> dict:
        return dict(self.routing.get("tool_loading", {}).get("env", {}))

    @property
    def always_load(self) -> bool:
        return bool(self.routing.get("tool_loading", {}).get("always_load_servers", True))


def load_config(*, persona_dir=None, memory_dir=None, skills_dirs=None, overrides: dict | None = None,
                state_dir=None) -> AppConfig:
    d = _load("app_defaults.json")
    if overrides:
        d.update(overrides)
    p = persona_dir or os.environ.get("RISHA_PERSONA_DIR") or (ROBOT_DIR / "persona")
    m = memory_dir or os.environ.get("RISHA_MEMORY_DIR") or d["memory_dir"]
    if skills_dirs is None:
        env = os.environ.get("RISHA_SKILLS_DIRS")
        skills_dirs = env.split(os.pathsep) if env else list(d["skills_dirs"])
    persona = Path(p).expanduser()
    dirs = [Path(s).expanduser() for s in skills_dirs]
    trusted = []
    if (persona / "skills").is_dir():
        trusted.append(persona / "skills")
        if (persona / "skills") not in dirs:
            dirs.append(persona / "skills")
    st = state_dir or os.environ.get("RISHA_STATE_DIR") or d.get("state_dir", "~/.local/share/risha/state")
    return AppConfig(defaults=d, routing=load_routing(), persona_dir=persona,
                     memory_dir=Path(m).expanduser(), skills_dirs=dirs, state_dir=Path(st).expanduser(),
                     trusted_skills_dirs=trusted)
