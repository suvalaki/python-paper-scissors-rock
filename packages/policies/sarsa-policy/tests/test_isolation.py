"""Settings and frozen evaluation work with the optional backend unavailable."""

import subprocess
import sys


def test_settings_and_frozen_imports_without_optional_frameworks() -> None:
    code = """
import importlib.abc
import sys
class BlockLearning(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch','skrl','skrl_policy_support'}:
            raise ModuleNotFoundError('optional learning package unavailable', name=fullname)
        return None
sys.meta_path.insert(0, BlockLearning())
from sarsa_policy.settings import SarsaPolicySettings
from sarsa_policy.frozen import FrozenSarsaPolicy
from game_engine.domain.choices import ChoiceCatalogue
from pydantic_settings import SettingsError
assert not {'torch','skrl','skrl_policy_support'} & set(sys.modules)
try:
    SarsaPolicySettings[str]().build(ChoiceCatalogue(('a','b')))
except SettingsError as error:
    assert 'sarsa-policy[learning]' in str(error)
else:
    raise AssertionError('adaptive construction should require optional dependencies')
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", code],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
