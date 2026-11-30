import unittest
from engine import motor_intelligence as m, musical_forces as f, device_output as d, production_quality as q

class MultiFieldTests(unittest.TestCase):
    def intent(self):
        return {'genre':'Dark Psychedelic','motor':'dry kick, rolling psybass',
                'mid':'motor-linked percussion, motif mutation','high':'apparent reversal, stereo orbit',
                'energy':'energy redistribution','structure':'acid answers voice'}
    def test_dual_mid_and_perceptual_time(self):
        r=m.field_authority(self.intent())
        self.assertEqual(r['real_time_authority'],'LOW')
        self.assertTrue(all(x['evidence'] for x in r['fields'].values()))
        self.assertTrue(r['perceptual_evidence'])
        self.assertFalse(r['clock_change_authorized'])
        self.assertIsNone(r['low_stability_measured'])
    def test_drift_hold_and_negation(self):
        self.assertEqual(m.field_authority({'motor':'unstable sub'})['status'],'HOLD')
        self.assertEqual(m.field_authority({'motor':'no unstable sub'})['status'],'CREATOR_REVIEW')
    def test_force_interactions(self):
        r=f.assess(self.intent())
        self.assertEqual({x['relation'] for x in r['field_interactions']},
                         {'PRESSURE_WITHOUT_GLOBAL_GAIN','CONTEXTUAL_SOUND_ACTOR'})
        self.assertFalse(r['audio_verified'])
    def test_output_witnesses(self):
        r=d.translate(self.intent(),'PC_SUNO_BROWSER')
        self.assertTrue(r['field_output_witnesses']['LOW'])
        self.assertTrue(all('style' in x['output_fields'] for x in r['field_output_witnesses']['LOW']))
        self.assertFalse(r['renderer_executed'])
    def test_field_diversity(self):
        r=q.compare({'style':'dry kick, spoken vocal','extended':''},
                    {'style':'hard kick, melodic vocal','extended':''})
        self.assertIn('beat',r['field_diversity']['motor_distinctions'])
        self.assertIn('vocals',r['field_diversity']['expression_distinctions'])
    def test_foreign_rejected(self):
        with self.assertRaises(ValueError): m.field_authority({'system_id':'LYVRA'})
