"""Transport-free tests. Nothing here imports a native driver or probes a desktop."""
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import skydive_cli as c
import scoped71 as ui

class Window:
    identity=(7,14,'calculatorapp.exe',1,(0,0,350,400))
    title='계산기'
    app=identity[2]
    def __init__(self):
        self.button=Mock(Name='7',IsEnabled=True,IsPassword=False,IsOffscreen=False,ProcessId=14)
        self.rows=[(('7','ButtonControl',1,2,3,4),self.button)]
    def guard(self):
        pass
    def controls(self):
        return self.rows

class Tests(unittest.TestCase):
    def setUp(self):
        self.win=Window()
        self.q={'scope':'nonclinical-only','window':'계산기','request':'계산기에서 7 눌러줘'}
        self.m=SimpleNamespace(get_physical_cursor_pos=lambda:(55,55),is_escape_pressed=lambda:False,
                               invoke_uia_background_action=None)
        self.batch=dict(self.q,buttons=['7'],snapshot=ui.snapshot(self.win,self.win.rows))

    def test_literal(self):
        self.assertEqual(c.routes(['창에서 찾기 버튼 위치 알려줘',self.q['request'],'첫 사진','엑셀 매출 집계'])['routes'],
                         ['inspect','invoke_preview','local_viewer/first_photo','local_file'])
        self.assertEqual(c.route('비식별 경과기록 초안'),'draft_only')

    def test_review_scope(self):
        rows=[((n,'ButtonControl'),None) for n in ['확대','축소','임의의 창 문구']]
        self.assertEqual(ui.suggestion(rows,'확대 위치 알려줘'),dict(path='local',index=1))
        r=ui.suggestion(rows,'크게 보는 버튼이 어디야')
        self.assertEqual(r['model'],'gpt-5.6-luna')
        self.assertFalse(r['model_called'] or r['grants_permission'])
        self.assertNotIn('임의',str(r))
        self.assertEqual(ui.suggestion(rows*2,'확대 위치 알려줘')['path'],'clarify')

    def test_order_draft(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'form.html'
            q=dict(output=str(p),deidentified=True,sections={},orders=['</textarea><script>alert(1)</script>'])
            r=c.draft(q)
            self.assertFalse(r['chart_saved'] or r['issued'])
            self.assertIn('&lt;script&gt;',p.read_text(encoding='utf8'))
            self.assertEqual(p.read_text(encoding='utf8').count('<script>'),1)
            p=p.with_suffix('.txt')
            q.update(output=str(p),orders=['검토 문구 A','검토 문구 B'])
            self.assertEqual(c.draft(q)['orders'],2)
            self.assertIn('[오더 원문 · 미발행]\n검토 문구 A\n검토 문구 B',p.read_text(encoding='utf8'))
            with self.assertRaises(c.Stop):
                c.draft(dict(q,orders=['성명 예시']))

    def test_protected(self):
        for s in ('OCS','ＥＭＲ','P A C S','오 씨 에 스','의무기록','진료 중','인증번호','환자','경과기록지','처방','전자차트'):
            self.assertEqual(c.route(s+' 버튼 눌러줘'),'protected')
            with patch.object(ui,'engine',side_effect=AssertionError),self.assertRaises(c.Stop):
                ui.desktop('batch',dict(self.batch,window=s))

    def test_interrupt(self):
        for s in ('정지','그만','아니 잠깐만','손을 떼','찾기 버튼 눌러줘\n중단','stop'):
            self.assertEqual(c.routes(['다음 사진',s])['routes'],['stop'])
        with self.assertRaises(c.Stop):
            c.routes(['x']*65)

    def test_scope(self):
        for update in ({'scope':None},{'request':'7 버튼 위치만 알려줘'},{'request':'7 눌러서 전송해'},
                       {'request':'7 버튼 누르지 마'},{'request':'메뉴 클릭하지 말고 7 버튼 눌러줘'},
                       {'request':'7 눌러줘 멈춰'},{'buttons':['7','7']},{'buttons':['8']},
                       {'human_approved':True},{'request':'계산기 7 눌러줘. 환자 명단 조회'}):
            with self.subTest(update=update),self.assertRaises(c.Stop):
                ui.validate('batch',dict(self.batch,**update))

    def test_duplicate(self):
        with self.assertRaises(c.Stop):
            ui.find(self.win,self.win.rows*2,'7')
        self.assertFalse(ui.allowed('excel.exe','7'))
        for name in ('발송','결제','로그인','삭제','확인','저장','실행','Submit'):
            self.assertFalse(ui.allowed(self.win.app,name))

    def test_read_only(self):
        with patch.object(ui,'call',side_effect=AssertionError):
            r=ui.run(self.m,self.win,'perceive',self.q)
        self.assertEqual(r['execution'],'none')
        self.assertEqual(r['snapshot'],self.batch['snapshot'])

    def test_expired(self):
        self.win.title='다른 창'
        with self.assertRaisesRegex(c.Stop,'stale_snapshot'):
            ui.run(self.m,self.win,'batch',self.batch)

    def test_shortlist(self):
        rows=[(('항목'+str(i),'ButtonControl',1,2,3,4),None) for i in range(60)]
        self.assertEqual(len(ui.shortlist(rows,'메뉴 위치 알려줘')),5)
        self.assertEqual(ui.shortlist(rows,'항목57 버튼 위치 알려줘')[0],rows[57])
        self.win.rows=rows
        r=ui.run(self.m,self.win,'perceive',dict(self.q,request='항목57 버튼 위치 알려줘'))
        self.assertNotIn('snapshot',r)
        self.assertLessEqual(len(r['buttons']),5)

    def test_act(self):
        self.assertEqual(ui.validate('act',self.q),dict(names=['7']))
        self.assertEqual(ui.validate('act',dict(self.q,window='메모장',request='메모장에서 아래로 3칸 스크롤해줘')),{'scroll':-3})
        for text in ('계산기에서 7 버튼 위치 알려줘','7 눌러줘 그리고 전송','위로 9칸 스크롤','계산기에서 7 눌러줘 멈춰','계산기에서 7 누르지 마'):
            with self.assertRaises(c.Stop):
                ui.validate('act',dict(self.q,request=text))

    def simulate(self):
        def batch(m,args):
            self.assertIn('background',args)
            m.invoke_uia_background_action('계산기','7','invoke','')
            return dict(status='completed')
        with patch.object(ui,'call',batch):
            return ui.run(self.m,self.win,'batch',self.batch)

    def test_invoke(self):
        self.assertEqual(self.simulate()['invoked'],1)
        self.win.button.GetInvokePattern.return_value.Invoke.assert_called_once()

    def test_fail_closed(self):
        self.win.button.IsPassword=True
        self.assertEqual(self.simulate()['invoked'],0)
        self.win.button.GetInvokePattern.return_value.Invoke.assert_not_called()

    def test_no_retry(self):
        f=self.win.button.GetInvokePattern.return_value.Invoke
        f.side_effect=RuntimeError()
        r=self.simulate()
        self.assertTrue(r['uncertain'])
        self.assertFalse(r['retry'])
        f.assert_called_once()

    def test_takeover(self):
        self.m.get_physical_cursor_pos=Mock(side_effect=[(10,30),(59,30)])
        self.assertEqual(self.simulate()['error'],'user_override')
        self.win.button.GetInvokePattern.return_value.Invoke.assert_not_called()

    def test_veto(self):
        w=object.__new__(ui.Window)
        w.title='계산기'
        w.gui=SimpleNamespace(IsWindowVisible=lambda h:True,GetWindowText=lambda h:'O.C.S',
                              EnumWindows=lambda cb,arg:cb(5,arg))
        with self.assertRaisesRegex(c.Stop,'clinical_context'):
            w.locate()

    def test_untrusted_engine(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'engine.py'
            p.write_text('raise AssertionError()')
            with self.assertRaisesRegex(c.Stop,'engine_version_mismatch'):
                c.engine(p)

    def test_draft(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'draft.txt'
            q=dict(output=str(p),deidentified=True,sections={'S':'제공된 문구'})
            with patch.object(c,'engine',side_effect=AssertionError):
                self.assertEqual(c.draft(q)['missing'],['O','A','P'])
                self.assertEqual(p.read_text(encoding='utf8').count('[미제공]'),3)
                with self.assertRaises(FileExistsError):
                    c.draft(q)
                for row in ({'S':'성명 예시'},{'O':'010-0000-0000'},{'S':'등록번호'}):
                    with self.assertRaises(c.Stop):
                        c.draft(dict(q,sections=row))

if __name__=='__main__':
    unittest.main()
