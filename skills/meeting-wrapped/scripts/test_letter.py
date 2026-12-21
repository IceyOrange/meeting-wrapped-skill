import unittest
from build_report import letter_paragraphs,letter_blocks


class LetterTests(unittest.TestCase):
    def test_soft_wraps(self):
        for sep in ('\n','\r','\r\n',r'\n',r'\r\n','<br>','<BR />','\u2028'):
            self.assertEqual(letter_paragraphs('  新'+sep+'  年快乐。'+sep+sep+'  再见！  '),['新年快乐。','再见！'])

    def test_paragraph_spacing(self):
        text='\n\n你还\u200b记得吗？\n　\n\nCoffee\n time\u2029新年快乐。'
        self.assertEqual(letter_paragraphs(text),['你还记得吗？','Coffee time','新年快乐。'])

    def test_message_only(self):
        blocks=letter_blocks(dict(message='明天见。\n\n新年快乐。'))
        self.assertEqual([b['text'] for b in blocks],['明天见。','新年快乐。'])

    def test_all_fields(self):
        closing=dict(response='回\n忆。\n\n回应。',messageIntro='后来，\n我们',message='结\n尾',
                     quote=dict(text='原\n话'),everyday=dict(text='随\n记'))
        blocks=letter_blocks(closing)
        self.assertEqual([p['text'] for p in blocks],['原话','回忆。','回应。','随记','后来，我们','结尾'])
        self.assertFalse(blocks[1]['last'])
        self.assertTrue(blocks[2]['last'])
