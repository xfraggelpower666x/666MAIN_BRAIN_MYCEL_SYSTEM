import unittest
from engine import card_mycel as c, portable, daemon_cli, creator_learning

class CardMycelTests(unittest.TestCase):
    def intent(self):
        return {'genre':'Dark Psychedelic, Dark Forest Psytrance, Dark Psytrance',
                'story':'machine memory','mid':'motif mutation','high':'stereo orbit',
                'motor':'dry kick, rolling psybass','lyrics':'remember'}
    def test_native_genre_guard(self):
        r=c.review(self.intent(),portable.CARDS)
        self.assertEqual(r['genre']['status'],'PASS')
        self.assertTrue(r['genre_links'])
        self.assertFalse(r['automatic_genre_change'])
    def test_foreign_genre_hold(self):
        r=c.review({**self.intent(),'genre':'pop, rock, jazz'},portable.CARDS)
        self.assertEqual(r['status'],'HOLD')
        self.assertEqual(r['genre_links'],[])
    def test_negation_not_card_activation(self):
        r=c.review({'genre':self.intent()['genre'],'story':'no machine'},portable.CARDS)
        self.assertNotIn('cyber-material',[n['id'] for n in r['cards']])
    def test_context_edges_and_fields(self):
        r=c.review(self.intent(),portable.CARDS)
        self.assertTrue(r['edges'])
        self.assertTrue(any(n['field_links'] for n in r['cards']))
        self.assertFalse(r['automatic_promotion'])
    def test_output_witnesses(self):
        r=daemon_cli.preanalysis({'device':'PC_SUNO_BROWSER','intent':self.intent()})
        out=r['device_output']
        self.assertEqual(out['card_output_review']['status'],'CREATOR_REVIEW')
        self.assertTrue(any('lyrics' in w['output_fields'] for w in out['card_output_review']['witnesses']))
    def test_creator_surprise_is_independent(self):
        p={'track_id':'a','decision_id':'memory-return','category':'ARRANGEMENT','rating':'MIXED',
           'intent_summary':'return','observed_outcome':'unexpected','creator_confirmed':True,'surprise':True}
        row=creator_learning.prepare(p)
        r=c.review({**self.intent(),'track_id':'a'},portable.CARDS,feedback=[row])
        card=next(x for x in r['cards'] if x['id']=='memory-return')
        self.assertEqual(card['outcomes'][0]['rating'],'MIXED')
        self.assertTrue(card['outcomes'][0]['surprise'])
        self.assertFalse(r['automatic_promotion'])
