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
            if A.os.name!='nt': self.assertEqual(A.PRIVATE.stat().st_mode & 0o777,0o600)
    @patch.object(A.os,'getuid',return_value=1000,create=True)
    def test_login(self,uid):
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

    def test_windows_startup(self):
        with TemporaryDirectory() as t,patch.dict(A.os.environ,LOCALAPPDATA=t):
            folder=Path(t)/'Startup'
            A.windows_login(folder=folder)
            self.assertIn('--worker',(folder/'QUANTH-paper.cmd').read_text())
            self.assertEqual((Path(t)/'QUANTH'/'launcher.txt').read_text(encoding='utf8'),str(A.ROOT/'QUANTH Windows.cmd'))
            A.windows_login(True,folder)
            self.assertFalse((folder/'QUANTH-paper.cmd').exists())
