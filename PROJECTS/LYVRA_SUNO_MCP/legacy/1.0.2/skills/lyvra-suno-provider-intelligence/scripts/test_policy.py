import unittest
from policy import decision, REGISTRY
class PolicyTests(unittest.TestCase):
 def test_unknown(self): self.assertEqual(decision('unknown',{'unknown'},authenticated=True),'READBACK_PENDING')
 def test_no_auth(self): self.assertEqual(decision('account-me',{'account-me'}),'READBACK_PENDING')
 def test_read(self): self.assertEqual(decision('account-usage',{'account-usage'},authenticated=True),'READ_ALLOWED')
 def test_no_discovery(self): self.assertEqual(decision('account-me',set(),authenticated=True),'READBACK_PENDING')
 def test_write(self): self.assertEqual(decision('audio-create',{'audio-create'},authenticated=True),'WRITE_BLOCKED')
 def test_price(self): self.assertEqual(decision('audio-create',{'audio-create'},authenticated=True,approved=True),'WRITE_BLOCKED')
 def test_review(self): self.assertEqual(decision('audio-create',{'audio-create'},authenticated=True,approved=True,cost_known=True),'REVIEW_REQUIRED')
 def test_internal(self): self.assertEqual(decision('audio-embed-session',{'audio-embed-session'},authenticated=True,approved=True,cost_known=True),'BLOCKIERT')
 def test_catalog(self): self.assertIn('sequence-generate',REGISTRY); self.assertIn('audio-analysis',REGISTRY)
if __name__=='__main__': unittest.main()
