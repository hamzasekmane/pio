"""Synthetic research-label tests, NOT empirical XAUUSD evidence."""
from dataclasses import replace
import math
import unittest
from reaction_research import Bar, Observation, validate, measure, evaluate, wilson


def bars():
    return [Bar(300*(i+1),100,102,98,100,1) for i in range(30)]


def observation(**kw):
    return replace(Observation('1','XAUUSD',300,300,1,99,101,95,'server_00','balanced'),**kw)


class ReactionResearch(unittest.TestCase):
    def test_unknown_contact_path_and_invalidation_precedence(self):
        r=bars();o=observation()
        r[0]=Bar(300,100,120,94,100,1)
        validate(r,[o],.01,5,2)
        x=measure(r,o,5,.01,2)
        self.assertEqual(x['status'],'invalidated')
        self.assertEqual(x['contact_at'],300)
        self.assertEqual(x['mfe'],0)
        self.assertGreaterEqual(x['mae'],6)

    def test_contact_bar_excursion_not_counted_and_later_reaction_is(self):
        r=bars();r[0]=Bar(300,100,120,98,100,1);o=observation()
        x=measure(r,o,5,.01,5)
        self.assertEqual(x['status'],'no_reaction')
        r[1]=Bar(600,100,110,99,105,1)
        x=measure(r,o,5,.01,5)
        self.assertEqual(x['status'],'reaction')
        self.assertEqual(x['time_to_reaction_seconds'],300)
        self.assertEqual(x['mfe'],9)

    def test_quote_spread_controls_contact_and_bearish_excursions(self):
        r=[Bar(300*(i+1),100,101,100,100,200) for i in range(5)]
        x=measure(r,observation(),5,.01,2)
        self.assertEqual(x['status'],'no_contact')
        bear=observation(direction=-1,invalidation=110)
        r=bars();r[1]=Bar(600,100,101,90,95,2)
        x=measure(r,bear,5,.01,2)
        self.assertEqual(x['status'],'reaction')
        self.assertAlmostEqual(x['mfe'],8.98)

    def test_rejects_bad_data_duplicates_and_mixed_timeframes(self):
        r=bars();o=observation()
        for bad in [replace(r[1],time=r[0].time),replace(r[1],spread=-1),replace(r[1],high=math.inf),replace(r[1],low=105)]:
            with self.assertRaises(ValueError):validate([r[0],bad],[o],.01,5,2)
        for obs in [[o,o],[o,observation(id='2',period_seconds=60)],[observation(invalidation=100)]]:
            with self.assertRaises(ValueError):validate(r,obs,.01,5,2)
        self.assertEqual(measure(r[-2:],observation(available_at=r[-2].time),5,.01,2)['status'],'censored')
        self.assertEqual(measure([r[0],r[2],r[3]],o,3,.01,2)['status'],'gapped')

    def test_replay_future_independence_overlap_and_split_purge(self):
        r=bars();o=observation()
        self.assertEqual(measure(r,o,5,.01,2),measure(r[:5],o,5,.01,2))
        obs=[observation(id=str(i),available_at=300*(i+1)) for i in range(14)]
        report=evaluate(r,obs,.01,3,2)
        self.assertTrue(any(x['status']=='overlap_excluded' for x in report['observations']))
        self.assertTrue(any(x['status']=='split_purged' for x in report['observations']))
        self.assertIn('test',report['groups']['partition'])
        self.assertEqual(report,evaluate(r,obs,.01,3,2))
        self.assertIsNone(wilson(0,0))
        self.assertLess(wilson(10,10)[0],1)
        self.assertGreater(wilson(0,10)[1],0)

if __name__=='__main__':unittest.main()
