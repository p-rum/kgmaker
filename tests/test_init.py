import unittest
import tempfile
from pathlib import Path
from kgmaker.cli import init

class InitTests(unittest.TestCase):
    def test_init_generates_all_agent_templates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            init(root)
            
            expected_agents = [
                ".github/agents/kgmaker.agent.md",
                ".github/agents/kgmaker-architect.agent.md",
                ".github/agents/kgmaker-extract.agent.md",
                ".github/agents/kgmaker-orchestrator.agent.md",
                ".github/agents/kgmaker-implementation.agent.md",
                ".github/agents/kgmaker-review.agent.md",
                ".github/agents/kgmaker-test-expert.agent.md",
            ]
            
            for agent in expected_agents:
                self.assertTrue((root / agent).exists(), f"Agent {agent} missing")

    def test_target_instructions_do_not_import_kgmaker_identity(self):
        from kgmaker.cli import bundled_init_files
        for path, content in bundled_init_files().items():
            if str(path).replace('\\\\', '/').startswith('.github/') and str(path).endswith('.md'):
                self.assertNotIn('ABC-007-fix-empty-input', content)
                self.assertNotIn('T003-S02 remains incomplete', content)

    def test_workspace_directory_has_actionable_diagnostic(self):
        from kgmaker.workspace import load_workspace
        from kgmaker.analysis_model import AnalysisError
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(AnalysisError, 'JSON manifest file, not a directory'):
                load_workspace(Path(directory))
