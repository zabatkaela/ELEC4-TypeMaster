import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app
from routes.evidence import dimensions

class TestEvidenceRoutes(unittest.TestCase):
    def test_public_pages_and_no_baseline_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=create_app({'TESTING':True,'DATABASE':str(Path(tmp)/'test.db'),'SECRET_KEY':'test-only'})
            client=app.test_client()
            for path,marker in [('/architecture',b'Key runtime flows'),('/compare',b'Identical scoring contract tests')]:
                response=client.get(path)
                self.assertEqual(response.status_code,200)
                self.assertIn(marker,response.data)
            self.assertEqual(client.get('/comparison-image/app.py').status_code,404)
            self.assertEqual(client.get('/ai-slop/app.py').status_code,404)
    def test_missing_and_matching_image_evidence(self):
        import struct
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            app=create_app({'TESTING':True,'DATABASE':str(root/'test.db'),'SECRET_KEY':'test-only'})
            client=app.test_client()
            with patch('routes.evidence.DOCS',root):
                self.assertIn(b'Screenshot pair incomplete',client.get('/compare').data)
                self.assertEqual(client.get('/comparison-image/before_desktop.png').status_code,404)
                for phase in ('before','after'):
                    folder=root/'screenshots'/phase;folder.mkdir(parents=True)
                    png=folder/f'{phase}_desktop.png'
                    png.write_bytes(b'\x89PNG\r\n\x1a\n'+struct.pack('>I',13)+b'IHDR'+struct.pack('>II',800,600))
                    self.assertEqual(dimensions(png),(800,600))
                self.assertIn(b'Image dimensions match',client.get('/compare').data)
                response=client.get('/comparison-image/before_desktop.png')
                self.assertEqual(response.status_code,200)
                response.close()
