import json
import os
import struct
import tempfile
import unittest
import wave
from unittest.mock import patch
from aura.motion import Joint, load_joints, Motion, Simulation
from aura.gestures import perform
from aura.conversation import Gemini, Offline, extract_text
from aura.audio import envelope, speak
from aura.__main__ import main


class Clock:
    def __init__(self): self.t = 0
    def __call__(self): return self.t
    def sleep(self, duration): self.t += duration


def spec(**changes):
    return dict({'channel':0,'start_us':1000,'end_us':2000,'neutral':0,'calibrated':False}, **changes)


def fake_response(text='Hello'):
    return {'candidates':[{'content':{'parts':[{'text':text}]}}]}


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.backend = Simulation()
        self.motion = Motion(load_joints('config/simulation.json'), self.backend, clock=self.clock, sleep=self.clock.sleep)

    def test_mapping(self):
        self.assertEqual(Joint(spec()).pulse(.25), 1250)
        self.assertEqual(Joint(spec(start_us=2000,end_us=1000)).pulse(.25), 1750)

    def test_invalid_limits(self):
        for value in [-1, 1.1, float('nan'), True]:
            with self.assertRaises(ValueError): Joint(spec()).pulse(value)
        with self.assertRaises(ValueError): Joint(spec(start_us=400))
        with self.assertRaises(ValueError): Joint(spec(channel=16))

    def test_rate_limit(self):
        self.motion.set('jaw',1)
        self.assertLessEqual(self.motion.positions['jaw'], .014001)
        self.clock.sleep(.1)
        self.motion.set('jaw',1)
        self.assertLessEqual(self.motion.positions['jaw'], .084001)

    def test_pose_and_release(self):
        self.motion.pose({'jaw':.5},1.0)
        self.assertAlmostEqual(self.motion.positions['jaw'], .5)
        self.motion.stop()
        self.assertTrue(self.backend.released)
        with self.assertRaises(RuntimeError): self.motion.set('jaw',0)

    def test_gesture(self):
        perform(self.motion,'wave')
        self.assertGreater(self.backend.writes,10)
        self.assertAlmostEqual(self.motion.positions['right_wrist'],.5)

    def test_unknown_gesture_never_moves(self):
        with self.assertRaises(ValueError): perform(self.motion,'arbitrary')
        self.assertEqual(self.backend.writes,0)

    def test_missing_joint_never_moves(self):
        del self.motion.joints['right_wrist']
        with self.assertRaises(ValueError): perform(self.motion,'wave')
        self.assertEqual(self.backend.writes,0)

    def test_hardware_guard(self):
        with patch('aura.__main__.PCA9685') as hw:
            with self.assertRaises(SystemExit): main(['--hardware','gesture','nod'])
            hw.assert_not_called()

    def test_duplicate_channels(self):
        with tempfile.NamedTemporaryFile(mode='w',suffix='.json') as f:
            json.dump({'joints':{'jaw':spec(),'eye':spec()}},f); f.flush()
            with self.assertRaises(ValueError): load_joints(f.name)


class ConversationTests(unittest.TestCase):
    def test_history_bound_and_roles(self):
        requests=[]
        def transport(payload): requests.append(payload); return fake_response()
        ai=Gemini('fake','test-model',transport)
        for i in range(9): self.assertEqual(ai.ask('hello'),'Hello')
        self.assertEqual(len(ai.history),12)
        self.assertEqual(requests[-1]['contents'][0]['role'],'user')
        self.assertEqual(len(requests[-1]['contents']),13)
        self.assertNotIn('fake',json.dumps(requests))

    def test_no_history_on_error(self):
        ai=Gemini('fake','test-model',lambda p:{})
        with self.assertRaises(RuntimeError): ai.ask('hi')
        self.assertEqual(ai.history,[])

    def test_thought_excluded(self):
        self.assertEqual(extract_text({'candidates':[{'content':{'parts':[{'text':'hidden','thought':True},{'text':'spoken'}]}}]}),'spoken')

    def test_audio_payload(self):
        captured=[]
        ai=Gemini('fake','test-model',lambda p: captured.append(p) or fake_response('words'))
        self.assertEqual(ai.transcribe(b'x'*100),'words')
        self.assertEqual(captured[0]['contents'][0]['parts'][1]['inlineData']['mimeType'],'audio/wav')
        self.assertEqual(ai.history,[])

    def test_offline_is_explicit(self):
        self.assertIn('offline simulation',Offline().ask('hi'))

    def test_no_model_motion(self):
        with patch('builtins.input',side_effect=['hi','/quit']), patch('aura.__main__.Gemini') as ai, patch('aura.__main__.speak',return_value=1) as speech, patch('aura.__main__.perform') as perform_mock:
            ai.return_value.ask.return_value='/gesture wave'
            self.assertEqual(main(['chat','--gemini']),0)
            self.assertEqual(speech.call_args[0][0],'/gesture wave')
            perform_mock.assert_not_called()


class AudioTests(unittest.TestCase):
    def make_wav(self,path):
        with wave.open(path,'wb') as w:
            w.setparams((1,2,16000,0,'NONE','not compressed'))
            w.writeframes(struct.pack('<'+'h'*3200,*([0]*640+[15000]*1280+[0]*1280)))

    def test_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,'a.wav'); self.make_wav(p)
            dt,values=envelope(p)
            self.assertEqual(len(values),5)
            self.assertEqual(values[0],0)
            self.assertGreater(values[2],values[1])
            self.assertLess(values[-1],values[2])
            self.assertTrue(all(0<=v<=1 for v in values))

    def test_speech_closes_jaw(self):
        clock=Clock(); backend=Simulation()
        motion=Motion(load_joints('config/simulation.json'),backend,clock=clock,sleep=clock.sleep)
        with patch('aura.audio.synthesize',side_effect=lambda text,path,engine:self.make_wav(path)):
            self.assertEqual(speak('hello',motion),5)
        self.assertAlmostEqual(motion.positions['jaw'],0)
        self.assertGreater(backend.writes,5)


if __name__=='__main__': unittest.main()
