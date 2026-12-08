import unittest,tempfile
from pathlib import Path
from datetime import date,timedelta
from unittest.mock import patch
import quiz_logic as q
class QuizTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  self.old=q.DB; q.DB=Path(self.tmp.name)/'test.db'; self.addCleanup(setattr,q,'DB',self.old)
 def play(self,user,day,correct=True):
  a=q.question(day)['answer']; a=a if correct else ('X' if a=='O' else 'O')
  with patch.object(q,'today',return_value=day): q.submit(user,day,a);q.submit(user,day,a)
 def test_streak(self):
  d=date(2026,12,7)
  for i in range(7): self.play('a',d+timedelta(days=i))
  r=q.records('a');self.assertEqual(len(r),7);self.assertEqual(q.wallet_balance('a'),18);self.assertEqual(q.longest(r),7)
  self.play('a',d+timedelta(days=8));self.assertEqual(q.records('a')[0]['streak'],1)
 def test_wallet_retry(self):
  d=date(2026,12,7);self.play('a',d,False);self.assertEqual(q.wallet_balance('a'),0)
  self.assertTrue(q.wallet_event('a','scan-1',1));self.assertTrue(q.wallet_event('a','scan-1',1));self.assertEqual(q.wallet_balance('a'),1)
  d+=timedelta(days=1);self.play('a',d,False);self.assertEqual(q.wallet_balance('a'),0)
  a=q.question(d)['answer'];self.assertFalse(q.retry('a',str(d),'X' if a=='O' else 'O'));self.assertTrue(q.retry('a',str(d),a));q.retry('a',str(d),a)
  self.assertEqual(q.wallet_balance('a'),1);self.assertEqual(q.wallet_balance('b'),0);self.assertFalse(q.wallet_event('a','shop',-2));self.assertTrue(q.wallet_event('a','shop',-1));self.assertEqual(q.wallet_balance('a'),0)
 def test_cycle(self):
  d=date(2026,12,7);self.assertEqual(q.question(d),q.question(d+timedelta(days=66)))
if __name__=='__main__':unittest.main()
