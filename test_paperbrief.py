import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import reader as app
from output import export


class TestPaperBrief(unittest.TestCase):
    def setUp(self):
        self.rows = app.index(app.SAMPLE)
        self.slides = app.draft(self.rows, True)

    def test_evidence(self):
        self.assertIn(4, app.search(self.rows, '4.2'))
        self.assertEqual(self.rows[4][0], 3)

    def test_missing_text(self):
        with self.assertRaises(ValueError):
            app.index(['', ' '])

    def test_invalid_id(self):
        self.slides[0]['ids'] = [999]
        with self.assertRaises(ValueError):
            app.parse(json.dumps({'slides': self.slides}), self.rows)

    def test_numeric_warning(self):
        self.slides[2]['point'] = '999 g/g'
        self.assertIn('999', app.check(self.slides[2], self.rows))

    def test_agent_recovery(self):
        valid = json.dumps({'slides': self.slides})
        replies = iter([json.dumps({'search': '吸水'}), json.dumps({'read': 1}),
                        valid.replace('[1]', '[999]'), valid])
        def fake(messages, key, model):
            return next(replies)
        result = app.agent(self.rows, '页', 5, '', '', '', lambda x: None, fake)
        self.assertEqual(result, self.slides)

    def test_exports(self):
        with tempfile.TemporaryDirectory() as d:
            for ext in ('pptx', 'txt'):
                p = Path(d) / ('test.' + ext)
                export(p, self.slides, self.rows, '页', 'Demo & Test', '虚构示例', 5)
                if ext == 'txt':
                    self.assertIn('E4', p.read_text(encoding='utf-8-sig'))
                else:
                    with ZipFile(p) as deck:
                        self.assertIsNone(deck.testzip())
                        for j in range(1, 6):
                            for prefix in ('slides/slide', 'notesSlides/notesSlide'):
                                xml = deck.read('ppt/' + prefix + str(j) + '.xml')
                                ET.fromstring(xml)
                                self.assertNotIn(b'@@', xml)


if __name__ == '__main__':
    unittest.main()
