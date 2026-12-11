'use strict';
const dictionaryForm = document.getElementById('dictionary-form');
let pronunciation = null, player = null;
const audioButton = document.getElementById('dictionary-audio');
function stopPronunciation(){if(player){player.pause();player=null;} if('speechSynthesis' in window) window.speechSynthesis.cancel();}
if(audioButton) audioButton.addEventListener('click', async () => {
    const data=pronunciation, notice=document.getElementById('dictionary-audio-status');
    if(!data)return; stopPronunciation(); notice.textContent='';
    if(data.audio_url){try{player=new Audio(data.audio_url);await player.play();return;}catch(e){if(pronunciation!==data)return;}}
    if('speechSynthesis' in window && 'SpeechSynthesisUtterance' in window){const speech=new SpeechSynthesisUtterance(data.word);speech.lang='en-US';speech.onerror=()=>{notice.textContent='Pronunciation unavailable on this device.';};window.speechSynthesis.speak(speech);notice.textContent='Browser pronunciation.';}
    else notice.textContent='Pronunciation unavailable on this device.';
});
function appendSense(list, sense) {
    const item = document.createElement('li');
    if (sense.part_of_speech) {
        const pos = document.createElement('strong'); pos.textContent = sense.part_of_speech + ': ';
        item.appendChild(pos);
    }
    item.appendChild(document.createTextNode(sense.definition || ''));
    list.appendChild(item);
}
if (dictionaryForm) dictionaryForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('dictionary-status');
    const definition = document.getElementById('dictionary-definition');
    const source = document.getElementById('dictionary-source');
    const button = dictionaryForm.querySelector('button');
    stopPronunciation(); pronunciation=null; audioButton.hidden=true; document.getElementById('dictionary-phonetic').textContent=''; document.getElementById('dictionary-audio-status').textContent='';
    button.disabled = true; status.textContent = 'Looking up word…'; definition.textContent = ''; source.textContent = '';
    try {
        const word = document.getElementById('dictionary-word').value;
        const response = await fetch('/api/dictionary?word=' + encodeURIComponent(word));
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Lookup failed.');
        status.textContent = data.word + (data.cached ? ' · cached' : '');
        const senses = Array.isArray(data.definitions) && data.definitions.length
            ? data.definitions : [{definition: data.definition, part_of_speech: data.part_of_speech}];
        const heading = document.createElement('h3'); heading.textContent = 'Meanings';
        definition.appendChild(heading);
        const hint = document.createElement('p'); hint.className = 'muted';
        hint.textContent = 'Choose the meaning that fits the context. The order is provided by the dictionary, not a ranking of common usage.';
        definition.appendChild(hint);
        const list = document.createElement('ol');
        for (const sense of senses.slice(0, 5)) appendSense(list, sense);
        definition.appendChild(list);
        if (senses.length > 5) {
            const more = document.createElement('details');
            const summary = document.createElement('summary');
            summary.textContent = 'Show ' + (senses.length - 5) + ' more meanings';
            more.appendChild(summary);
            const rest = document.createElement('ol'); rest.start = 6;
            for (const sense of senses.slice(5)) appendSense(rest, sense);
            more.appendChild(rest); definition.appendChild(more);
        }
        pronunciation=data; audioButton.hidden=false;
        document.getElementById('dictionary-phonetic').textContent=data.phonetic || '';
        source.textContent = [data.source, data.license, ...data.source_urls].join(' · ');
    } catch (error) { status.textContent = error.message || 'Dictionary unavailable.'; }
    finally { button.disabled = false; }
});
