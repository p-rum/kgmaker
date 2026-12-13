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
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(init(root), 0)
            for path in bundled_init_files():
                if path.parts[0] in {'.github', '.junie', '.agents'} and path.suffix == '.md':
                    with self.subTest(path=path):
                        content = (root / path).read_text(encoding='utf-8')
                        self.assertNotIn('ABC-007-fix-empty-input', content)
                        self.assertNotIn('T003-S02 remains incomplete', content)
                        self.assertNotIn('docs/production-analysis-progress.md', content)
