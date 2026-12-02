"""Kernel paths resolve from the config file, not the process cwd."""
import asyncio
import tempfile
import unittest
from pathlib import Path

from vira.kernel.config_manager import ConfigManager
from vira.kernel.kernel import Kernel


class KernelPathTests(unittest.TestCase):
    def test_relative_paths_use_the_config_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.yaml"
            config.write_text("kernel:\n  modules_dir: ./vira/modules/core\n", encoding="utf-8")
            manager = ConfigManager(str(config))
            asyncio.run(manager.initialize())
            self.assertEqual(manager.base_dir, root)
            kernel = Kernel(str(config))
            kernel.config_manager = manager
            self.assertEqual(
                Path(kernel._resolve_path("./vira/modules/core")),
                root / "vira" / "modules" / "core",
            )


if __name__ == "__main__":
    unittest.main()
