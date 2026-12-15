import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vector_app.local_config import load_local_env, save_alpaca


class LocalConfigTests(unittest.TestCase):
    def test_saved_credentials_load_on_restart_without_overriding_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            save_alpaca(path, "test-key-123", "test-secret-123")
            with patch.dict(os.environ, {"VECTOR_MODE": "demo"}, clear=True):
                load_local_env(path)
                self.assertEqual(os.environ["VECTOR_MODE"], "demo")
                self.assertEqual(os.environ["VECTOR_PROVIDER"], "alpaca")
                self.assertEqual(os.environ["ALPACA_API_KEY_ID"], "test-key-123")
                self.assertEqual(os.environ["ALPACA_API_SECRET_KEY"], "test-secret-123")
