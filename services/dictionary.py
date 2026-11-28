"""Free Dictionary API client with bounded TTL cache and safe error messages."""
import json
import re
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from threading import Lock
from collections import OrderedDict

class DictionaryError(ValueError):
    def __init__(self,message,status=400):
        super().__init__(message)
        self.status = status

def _first_definition(nodes, depth=0):
    """Walk the provider's entry → meaning → definition tree, in order.

    Recursion follows one nested list per level, with a fixed maximum depth of
    two recursive calls. Invalid or empty branches cannot hide a later sense.
    Return the first valid path, retaining entry and part-of-speech metadata.
    """
    if not isinstance(nodes, list):
        return None
    found = None
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if depth == 2:
            definition = node.get('definition')
            if isinstance(definition, str) and definition.strip():
                found = (node,)
                break
        else:
            key = ('meanings', 'definitions')[depth]
            child = _first_definition(node.get(key), depth + 1)
            if child is not None:
                found = (node, *child)
                break
    return found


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
            match = _first_definition(data)
            if match is None:
                raise ValueError('Invalid definition')
            entry, meaning, sense = match
            definition = sense['definition']
            result = {'word':word,'definition':definition,'part_of_speech':str(meaning.get('partOfSpeech','')),
                      'source':'https://dictionaryapi.dev/','source_urls':[u for u in entry.get('sourceUrls',[]) if isinstance(u,str) and u.startswith('https://')][:5],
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
