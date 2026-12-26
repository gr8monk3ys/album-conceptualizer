"""The crews the agent endpoints run, with CrewAI replaced by a recorder.

CrewAI is only in the [ai] extra, so these tests stand in for its Agent, Task and Crew.
"""

import importlib
import sys
from types import ModuleType, SimpleNamespace

import pytest

from album_conceptualizer.config import reset_settings
from album_conceptualizer.models.album_bible import AlbumBible


@pytest.fixture
def crew_module(monkeypatch):
    """`album_conceptualizer.agents.crew`, imported against a stand-in for crewai."""
    crewai = ModuleType("crewai")
    crewai.Agent = crewai.Task = crewai.Crew = SimpleNamespace
    crewai.Process = SimpleNamespace(sequential="sequential")
    crewai_tools = ModuleType("crewai.tools")
    crewai_tools.BaseTool = object
    monkeypatch.setitem(sys.modules, "crewai", crewai)
    monkeypatch.setitem(sys.modules, "crewai.tools", crewai_tools)
    for name in [m for m in sys.modules if m.startswith("album_conceptualizer.agents")]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.delenv("LLM", raising=False)
    reset_settings()
    yield importlib.import_module("album_conceptualizer.agents.crew")
    for name in [m for m in sys.modules if m.startswith("album_conceptualizer.agents")]:
        del sys.modules[name]
    reset_settings()


def _crews(module, **kwargs):
    bible = AlbumBible(album_title="Test", logline="A test album.", synopsis="Synopsis.")
    return [
        module.create_album_ideation_crew(concept="A lighthouse", references="", **kwargs),
        module.create_song_development_crew(
            song_title="One", track_number=1, album_bible=bible, **kwargs
        ),
        module.create_coherence_review_crew(album_bible=bible, album_content="Track 1", **kwargs),
    ]


def test_every_agent_runs_on_claude_by_default(crew_module):
    """With no llm, CrewAI picks an OpenAI model, which ANTHROPIC_API_KEY can't pay for."""
    models = {agent.llm for crew in _crews(crew_module) for agent in crew.agents}
    assert models == {"anthropic/claude-sonnet-5-6"}


def test_the_configured_model_is_used(crew_module, monkeypatch):
    monkeypatch.setenv("LLM", '{"model": "claude-opus-5-6"}')
    reset_settings()
    models = {agent.llm for crew in _crews(crew_module) for agent in crew.agents}
    assert models == {"anthropic/claude-opus-5-6"}


def test_an_explicit_llm_wins(crew_module):
    models = {agent.llm for crew in _crews(crew_module, llm="x/y") for agent in crew.agents}
    assert models == {"x/y"}


def test_no_crew_keeps_crewai_memory(crew_module):
    """CrewAI memory needs an OpenAI key and is one store on disk for every user's albums."""
    crews = _crews(crew_module)
    assert not any(vars(crew).get("memory") for crew in crews)
    assert not any(vars(agent).get("memory") for crew in crews for agent in crew.agents)
