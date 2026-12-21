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
                calibrated(dict(axes=[a if k==key else dict(key=k,evidence=[event(1,k[0])])
                                       for k in ('EI','SN','TF','JP')]))

    def test_uncoded_highs_and_duplicates(self):
        axes=[dict(key=k,letter=k[0],support=3,evidence=[dict(kind='selfExpression')])
              for k in ('EI','SN','TF','JP')]
        with self.assertRaisesRegex(ValueError,'choice'):calibrated(dict(axes=axes))
        repeated=[dict(event(i,scene='讨论' if i<3 else '复盘'),excerpt='同一句话') for i in (1,2,3)]
        self.assertEqual(review(dict(key='EI',evidence=repeated)),('E',1))

    def test_continuous_support(self):
        def score(*e):
            return review(dict(key='EI', evidence=e),details=True)
        one=score(event(1))
        self.assertEqual(one['shares'],{'E':100,'I':0})
        self.assertEqual(one['fillPercent'],26.7)
        self.assertEqual(one,score(*[event(1)]*5))
        self.assertLess(score(event(1,kind='crossConversation'))['fillPercent'],one['fillPercent'])
        rows=[event(1),event(2),event(3,'I'),event(4,scene='独处')]
        mixed=score(*rows)
        self.assertEqual(mixed['shares'],{'E':83.3,'I':16.7})
        self.assertEqual(mixed,score(*reversed(rows)))
        self.assertLess(mixed['fillPercent'],score(event(1),event(2),event(4,scene='独处'))['fillPercent'])
        values=[score(*(event(j) for j in range(1,n+1)))['fillPercent'] for n in range(1,10)]
        self.assertEqual(values, sorted(set(values)))
        self.assertLess(max(values),100)

class FourAxisContract(unittest.TestCase):
    def test_all_types_derived_from_choices(self):
        from itertools import product
        keys=('EI','SN','TF','JP')
        for letters in product(*keys):
            axes=[dict(key=k,evidence=[event(1,l)]) for k,l in zip(keys,letters)]
            p=calibrated(dict(axes=axes[::-1]))
            self.assertEqual(p['code'],''.join(letters))
            for axis in p['axes']:
                score=axis['score']
                self.assertTrue(0 < score['fillPercent'] < 100)
                self.assertEqual(sum(score['shares'].values()),100)
                self.assertEqual(axis['letter'],score['letter'])

    def test_joint_resolution(self):
        axes=[dict(key=k,evidence=[event(i,l,scene=str(i))]) for i,(k,l) in enumerate(zip(('EI','SN','TF','JP'),'ENTP'),1)]
        axes[3]['evidence'].append(event(5,'J',scene='5'))
        for i,role,process in [(1,'dominant','Ne'),(2,'auxiliary','Ti')]:
            axes[i]['evidence'][0]['choice'].update(processRole=role,process=process)
        result=calibrated(dict(axes=axes))
        self.assertEqual(result['code'],'ENTP')
        self.assertEqual(result['axes'][3]['score']['basis'],'joint')
        from copy import deepcopy
        axes[3]['evidence']=deepcopy(axes[1]['evidence'])
        del axes[3]['evidence'][0]['choice']['side']
        self.assertEqual(calibrated(dict(axes=axes))['code'],'ENTP')
        axes[2]['evidence'][0]['choice']['process']='Fi'
        with self.assertRaises(ValueError):
            calibrated(dict(axes=axes))
