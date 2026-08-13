"""Women's Protection & Legal Advocacy Advisor — skill engine library.

A modular skill-registry pattern with a chain-of-thought router, specialized
sub-advisors, reusable tools, and a lifecycle hooks pipeline.

Public API (import from ``lib``):

    from lib import load_config, SkillEngine, SkillRequest, SkillResponse

The engine is fully deterministic (no external LLM calls) so it can be tested
and packaged offline. Sub-advisor "generation" assembles structured,
guardrail-compliant responses from grounded references and templates.
"""

from .config import load_config, Config, ConfigError  # noqa: F401
from .engine import SkillEngine, load_engine  # noqa: F401
from .registry import Registry, RegistryError  # noqa: F401

__all__ = ["load_config", "Config", "ConfigError", "SkillEngine", "load_engine", "Registry", "RegistryError"]
__version__ = "1.0.0"
