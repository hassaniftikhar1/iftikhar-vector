from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import plistlib
from quanth import activate as A

class Activation(TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as tmp, patch.object(A,'PRIVATE',Path(tmp)/'.env'):
            A.PRIVATE.write_text('# private\nOTHER=1\n')
            c={'OPENAI_API_KEY':"mock key's # $()", 'QUANTH_ASTRA':'0'}
            A.save(c)
            self.assertEqual(A.read(A.PRIVATE),dict(c,OTHER='1'))
            self.assertEqual(A.PRIVATE.stat().st_mode & 0o777,0o600)
    def test_login(self):
        with TemporaryDirectory() as tmp,patch.object(A,'agent_path',return_value=Path(tmp)/'item.plist'),patch.object(A.subprocess,'run') as command:
            A.mac_service()
            result=plistlib.loads(A.agent_path().read_bytes())
            self.assertTrue(result['RunAtLoad'])
            self.assertEqual(result['ProgramArguments'][-1],'--worker')
            self.assertEqual(list(result['EnvironmentVariables']),['PYTHONPATH'])
            A.mac_service(True)
            self.assertFalse(A.agent_path().exists())
    def test_no_keys(self):
        with patch.object(A.getpass,'getpass',return_value=''):
            self.assertFalse(A.gather({},A.KEYS))
