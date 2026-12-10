"""Gemini Developer API REST client, with bounded in-memory conversation."""
import base64
import json
import re
import urllib.request
import urllib.error

SYSTEM = ('You are AURA, a conversational humanoid research prototype. Reply in concise plain spoken English, '
          'usually one or two sentences. Be transparent about limitations; do not claim physical abilities. '
          'You have no actuator tools. Do not emit motion commands, markup, or code.')
BASE = 'https://generativelanguage.googleapis.com/v1beta/'


def extract_text(response):
    try:
        candidate = response['candidates'][0]
        parts = candidate['content']['parts']
        text = ' '.join(p['text'] for p in parts if isinstance(p.get('text'), str) and not p.get('thought'))
    except (KeyError, IndexError, TypeError, AttributeError):
        raise RuntimeError('Gemini returned no usable text')
    if not text.strip():
        raise RuntimeError('Gemini returned no usable text')
    return text.strip()[:1200]


class Gemini:
    def __init__(self, key, model, transport=None):
        if not key or not model or not re.fullmatch(r'[A-Za-z0-9_.-]+', model):
            raise ValueError('Set GEMINI_API_KEY and GEMINI_MODEL (without models/ prefix)')
        self.key, self.model = key, model
        self.transport = transport or self._request
        self.history = []

    def _request(self, payload):
        request = urllib.request.Request(BASE + 'models/' + self.model + ':generateContent',
                                         data=json.dumps(payload).encode('utf-8'),
                                         headers={'Content-Type': 'application/json', 'x-goog-api-key': self.key})
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                raw = response.read(2 * 1024 * 1024 + 1)
                if len(raw) > 2 * 1024 * 1024:
                    raise RuntimeError('Response exceeded size limit')
                return json.loads(raw.decode('utf-8'))
        except urllib.error.HTTPError as exc:
            raise RuntimeError('Gemini HTTP {}: verify model access, key, quota and billing'.format(exc.code)) from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise RuntimeError('Gemini connection or response failed') from None

    def ask(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > 2000:
            raise ValueError('Enter 1–2000 characters')
        turn = {'role': 'user', 'parts': [{'text': text.strip()}]}
        payload = {'systemInstruction': {'parts': [{'text': SYSTEM}]},
                   'contents': self.history + [turn], 'generationConfig': {'maxOutputTokens': 500}}
        answer = extract_text(self.transport(payload))
        self.history = (self.history + [turn, {'role': 'model', 'parts': [{'text': answer}]}])[-12:]
        return answer

    def transcribe(self, audio):
        if not isinstance(audio, bytes) or not 44 < len(audio) <= 1024 * 1024:
            raise ValueError('Expected a small WAV recording (max 1 MiB)')
        payload = {'contents': [{'role': 'user', 'parts': [
            {'text': 'Transcribe this audio verbatim. Return only the transcript. If unclear, return [inaudible].'},
            {'inlineData': {'mimeType': 'audio/wav', 'data': base64.b64encode(audio).decode('ascii')}}]}],
            'generationConfig': {'maxOutputTokens': 500}}
        return extract_text(self.transport(payload))


class Offline:
    """Deterministic test double, not a language model."""
    def ask(self, text):
        return 'Hello! I am AURA in offline simulation mode. You said: ' + text[:160]
