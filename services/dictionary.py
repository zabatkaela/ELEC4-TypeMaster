"""Free Dictionary API client with bounded TTL cache and safe error messages."""
import json
import re
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from threading import Lock
from collections import OrderedDict

class DictionaryError(ValueError):
    def __init__(self,message,status=400):
        super().__init__(message)
        self.status = status

def _definition_paths(nodes, depth=0):
    """Yield every valid entry → meaning → definition path (depth at most two)."""
    if not isinstance(nodes, list):
        return
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if depth == 2:
            definition = node.get('definition')
            if isinstance(definition, str) and definition.strip():
                yield (node,)
        else:
            key = ('meanings', 'definitions')[depth]
            for child in _definition_paths(node.get(key), depth + 1):
                yield (node, *child)


def _first_definition(nodes, depth=0):
    """Compatibility helper: the first valid path, or None."""
    return next(_definition_paths(nodes, depth), None)


def _collect_definitions(paths):
    """Keep distinct provider senses and their part of speech, in provider order."""
    definitions, seen = [], set()
    for entry, meaning, sense in paths:
        text = sense['definition'].strip()
        part = str(meaning.get('partOfSpeech') or '')
        key = (part.casefold(), text.casefold())
        if key in seen:
            continue
        seen.add(key)
        definitions.append({'definition': text, 'part_of_speech': part})
    return definitions


class DictionaryService:
    def __init__(self,clock=time.monotonic):
        self.__cache = OrderedDict()
        self._clock = clock
        self._lock = Lock()

    def lookup(self,word):
        if not isinstance(word,str) or not re.fullmatch(r'[A-Za-z][A-Za-z-]{0,39}',word.strip()):
            raise DictionaryError('Enter one English word (1–40 letters or hyphens).')
        word = word.strip().lower()
        with self._lock:
            cached = self.__cache.get(word)
            if cached and self._clock() - cached[0] < 3600:
                self.__cache.move_to_end(word)
                return dict(cached[1],cached=True)
        try:
            req = Request('https://api.dictionaryapi.dev/api/v2/entries/en/'+word,headers={'User-Agent':'TypeMaster-ELEC4/1.2','Accept':'application/json'})
            with urlopen(req,timeout=5) as response:
                raw = response.read(1_000_001)
                if len(raw)>1_000_000:
                    raise ValueError('Response too large')
                data = json.loads(raw)
            paths = list(_definition_paths(data))
            if not paths:
                raise ValueError('Invalid definition')
            entry, meaning, sense = paths[0]
            definitions = _collect_definitions(paths)
            definition = sense['definition']
            phonetics = entry.get('phonetics', [])
            phonetics = phonetics if isinstance(phonetics, list) else []
            phonetic = entry.get('phonetic') or next((p.get('text') for p in phonetics if isinstance(p,dict) and isinstance(p.get('text'),str) and p['text']), '')
            audio_url = ''
            for p in phonetics:
                audio = p.get('audio') if isinstance(p,dict) else None
                if not isinstance(audio,str): continue
                if audio.startswith('//'): audio='https:'+audio
                try:
                    parts=urlsplit(audio)
                    if parts.scheme=='https' and parts.hostname and not parts.username and not parts.password:
                        audio_url=audio; break
                except ValueError:
                    continue
            result = {'phonetic':phonetic if isinstance(phonetic,str) else '', 'audio_url':audio_url,'word':word,'definition':definition,'definitions':definitions,'part_of_speech':str(meaning.get('partOfSpeech','')),
                      'source':'https://dictionaryapi.dev/','source_urls':list(dict.fromkeys(u for e, _, _ in paths for u in (e.get('sourceUrls') or []) if isinstance(u,str) and u.startswith('https://')))[:5],
                      'license':str(entry.get('license',{}).get('name','See source for license'))}
        except HTTPError as exc:
            if exc.code == 404:
                raise DictionaryError('No definition found. Try another word.',404) from exc
            raise DictionaryError('Dictionary service is temporarily unavailable. Try later.',503) from exc
        except (URLError,TimeoutError,OSError,ValueError,KeyError,IndexError,TypeError,AttributeError) as exc:
            raise DictionaryError('Dictionary service is temporarily unavailable. Try later.',503) from exc
        with self._lock:
            self.__cache[word] = (self._clock(),result)
            self.__cache.move_to_end(word)
            while len(self.__cache)>128:
                self.__cache.popitem(last=False)
        return dict(result,cached=False)
