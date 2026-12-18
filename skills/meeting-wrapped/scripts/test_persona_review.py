import unittest
from persona_review import review, calibrated


def event(n, side='E', scene='讨论', kind='speakerMapped', bound=False):
    return dict(kind=kind, sourceIds=[str(n)], choice=dict(
        date=f'2026-01-{n:02}', scene=scene, side=side, roleBound=bound))


class TestReview(unittest.TestCase):
    def test_context(self):
        def score(*events):
            return review(dict(key='EI', evidence=events))
        self.assertEqual(score(*([event(1)]*10)), ('E',1))
        self.assertEqual(score(event(1),event(2),event(3)), ('E',2))
        self.assertEqual(score(event(1),event(2),event(3,scene='复盘')), ('E',3))
        self.assertEqual(score(event(1,'I'),event(2),event(3)), ('E',1))
        self.assertEqual(score(event(1,'I',bound=True),event(2)), ('E',1))
        self.assertEqual(score(event(1,kind='crossConversation')), ('E',1))
        self.assertEqual(score(event(1),event(2,'I',kind='crossConversation'),event(3,'I',kind='crossConversation')), ('E',1))
        for pair in [(event(1),event(2,'I')), (event(1),event(1,'I')), (event(1,bound=True),),
                     (event(1,kind='teamContext'),),(event(1,'N'),)]:
            with self.assertRaises(ValueError):
                score(*pair)

    def test_axis(self):
        for key in ('EI','SN','TF','JP'):
            a=dict(key=key,letter=key[1],support=3,evidence=[event(1,key[0])])
            with self.assertRaises(ValueError):
                calibrated(dict(axes=[a]))
            a['letter']=key[0]
            result=calibrated(dict(axes=[a]))['axes'][0]
            self.assertEqual(result['support'],1)
            self.assertNotIn('choice',result['evidence'][0])

    def test_uncoded_highs_and_duplicates(self):
        axes=[dict(key=k,letter=k[0],support=3,evidence=[dict(kind='selfExpression')])
              for k in ('EI','SN','TF','JP')]
        self.assertEqual([a['support'] for a in calibrated(dict(axes=axes))['axes']],[1]*4)
        repeated=[dict(event(i,scene='讨论' if i<3 else '复盘'),excerpt='同一句话') for i in (1,2,3)]
        self.assertEqual(review(dict(key='EI',evidence=repeated)),('E',1))
