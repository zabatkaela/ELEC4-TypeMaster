import json
import unittest
from unittest.mock import patch,MagicMock
from urllib.error import HTTPError,URLError
from services.dictionary import DictionaryService,DictionaryError

class TestDictionary(unittest.TestCase):
    def setUp(self):
        self.now=0; self.service=DictionaryService(clock=lambda:self.now)
    @patch('services.dictionary.urlopen')
    def test_success_cache_expiry(self, request):
        response=MagicMock()
        response.read.return_value=json.dumps([{'meanings':[{'partOfSpeech':'noun','definitions':[{'definition':'A sample definition.'}]}]}]).encode()
        request.return_value.__enter__.return_value=response
        self.assertFalse(self.service.lookup(' Accuracy ')['cached'])
        self.assertTrue(self.service.lookup('accuracy')['cached'])
        self.assertEqual(request.call_count,1)
        self.now=3600
        self.assertFalse(self.service.lookup('accuracy')['cached'])
        self.assertEqual(request.call_count,2)
    @patch('services.dictionary.urlopen')
    def test_invalid(self,request):
        for word in ('','two words','a'*41,'https://other.test',None):
            with self.subTest(word=word),self.assertRaises(DictionaryError): self.service.lookup(word)
        request.assert_not_called()
    @patch('services.dictionary.urlopen',side_effect=URLError('offline'))
    def test_network_failure(self,request):
        with self.assertRaises(DictionaryError) as error: self.service.lookup('hello')
        self.assertEqual(error.exception.status,503)
    @patch('services.dictionary.urlopen',side_effect=HTTPError('https://example.test',404,'missing',{},None))
    def test_not_found(self,request):
        with self.assertRaises(DictionaryError) as error: self.service.lookup('unknown')
        self.assertEqual(error.exception.status,404)
    @patch('services.dictionary.urlopen',side_effect=HTTPError('https://example.test',429,'rate limit',{},None))
    def test_rate_limit(self,request):
        with self.assertRaises(DictionaryError) as error: self.service.lookup('hello')
        self.assertEqual(error.exception.status,503)
    @patch('services.dictionary.urlopen')
    def test_bad_response(self,request):
        request.return_value.__enter__.return_value.read.return_value=b'{}'
        with self.assertRaises(DictionaryError) as error: self.service.lookup('hello')
        self.assertEqual(error.exception.status,503)

    @patch('services.dictionary.urlopen')
    def test_nested_definition_fallback(self, request):
        payload = [None, {'meanings': []}, {'meanings': [
            {'definitions': [{'definition': ''}, {}]},
            {'partOfSpeech': 'verb', 'definitions': [None, {'definition': 'To type.'}, {'definition': 'Later sense.'}]}
        ], 'sourceUrls': ['https://example.test/type']}]
        request.return_value.__enter__.return_value.read.return_value=json.dumps(payload).encode()
        result=self.service.lookup('type')
        self.assertEqual(result['definition'], 'To type.')
        self.assertEqual(result['part_of_speech'], 'verb')
        self.assertEqual(result['source_urls'], ['https://example.test/type'])

    @patch('services.dictionary.urlopen')
    def test_nested_definition_missing(self, request):
        request.return_value.__enter__.return_value.read.return_value=json.dumps([{'meanings':[{'definitions':[{}, {'definition': '   '}]}]}]).encode()
        with self.assertRaises(DictionaryError) as error:
            self.service.lookup('type')
        self.assertEqual(error.exception.status, 503)

    @patch('services.dictionary.urlopen')
    def test_multiple_meanings_include_modern_computer_sense(self, request):
        historical = 'A person employed to perform computations; one who computes.'
        modern = 'A programmable electronic device that performs calculations.'
        payload = [{'meanings': [{'partOfSpeech': 'noun', 'definitions': [
            {'definition': historical}, {'definition': modern}]}]},
            {'meanings': [{'partOfSpeech': 'noun', 'definitions': [
                {'definition': modern}, {'definition': '   '}]}]}]
        request.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        result = self.service.lookup('computer')
        self.assertEqual(result['definition'], historical)  # legacy API field
        self.assertEqual(result['definitions'], [
            {'definition': historical, 'part_of_speech': 'noun'},
            {'definition': modern, 'part_of_speech': 'noun'}])
        self.assertEqual(self.service.lookup('computer')['definitions'], result['definitions'])

    @patch('services.dictionary.urlopen')
    def test_multiple_parts_of_speech_and_sources(self, request):
        payload = [None, {'meanings': [{'partOfSpeech': 'noun', 'definitions': [
            {'definition': 'A kind or category.'}]}], 'sourceUrls': ['https://example.test/noun']},
            {'meanings': [{'partOfSpeech': 'verb', 'definitions': [
                {}, {'definition': 'To enter text.'}]}], 'sourceUrls': ['https://example.test/verb']}]
        request.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        result = self.service.lookup('type')
        self.assertEqual([x['part_of_speech'] for x in result['definitions']], ['noun', 'verb'])
        self.assertEqual(result['source_urls'], ['https://example.test/noun', 'https://example.test/verb'])
