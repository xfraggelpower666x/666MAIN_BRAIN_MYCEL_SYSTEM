import unittest
from engine import musical_forces, mandala, production_quality, daemon_cli, portable

class R24EvolutionTests(unittest.TestCase):
    def test_micro_events_and_pressure_edges(self):
        intent={'motor':'rhythmic anchor','mid':'micro events','psychoacoustics':'physical pressure, near far contrast','story':'hope'}
        sem={'system_id':'666TDI-001','functions':[]}
        ca={'system_id':'666TDI-001','emergences':[]}
        r=musical_forces.derive(intent,sem,ca)
        self.assertIn('MICRO_EVENT_TRAJECTORY',[e['relation'] for e in r['functional_edges']])
        self.assertIn('EMOTIONAL_DISTANCE',[e['relation'] for e in r['functional_edges']])
        self.assertFalse(r['audio_verified'])
    def test_negated_micro_event_not_promoted(self):
        r=musical_forces.derive({'mid':'no micro events','motor':'rhythmic anchor'},
            {'system_id':'666TDI-001','functions':[]},{'system_id':'666TDI-001','emergences':[]})
        self.assertNotIn('MICRO_EVENT_TRAJECTORY',[e['relation'] for e in r['functional_edges']])
    def test_mandala_does_not_claim_measured_low(self):
        r=mandala.arrange({'system_id':'666TDI-001','mandala_candidate':True,
            'signal_evidence':{'MANTRA':['mantra'],'SPACE':['orbit']},'negated_signals':{}})
        self.assertIsNone(r['low_stable'])
        self.assertFalse(r['audio_measured'])
    def test_distinct_axes_and_unknown_are_separate(self):
        r=production_quality.compare({'style':'dry kick, spoken vocal','extended':''},
            {'style':'dry kick, melodic vocal','extended':''})
        self.assertIn('vocals',r['distinct_axes'])
        self.assertIn('bassline',r['unknown_axes'])
        self.assertTrue(r['whole_track_review_required'])
    def test_output_evidence_bound_to_actual_fields(self):
        r=daemon_cli.preanalysis({'device':'PC_SUNO_BROWSER','intent':{'genre':'Dark Psychedelic','motor':'dry kick, rolling 1/16 bass, straight groove'}})
        out=r['device_output']; e=out['musical_evidence']
        self.assertEqual(e['output_sha256'],portable.sha(out['fields']))
        self.assertEqual(e['forces'],r['preanalysis']['musical_forces'])
        self.assertEqual(e['production_status'],out['production_quality_audit']['status'])
        self.assertFalse(e['automatic_rewrite'])
