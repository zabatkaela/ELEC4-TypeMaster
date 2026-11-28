'use strict';
const dictionaryForm = document.getElementById('dictionary-form');
if (dictionaryForm) dictionaryForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('dictionary-status');
    const definition = document.getElementById('dictionary-definition');
    const source = document.getElementById('dictionary-source');
    const button = dictionaryForm.querySelector('button');
    button.disabled = true; status.textContent = 'Looking up word…'; definition.textContent = ''; source.textContent = '';
    try {
        const word = document.getElementById('dictionary-word').value;
        const response = await fetch('/api/dictionary?word=' + encodeURIComponent(word));
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Lookup failed.');
        status.textContent = data.word + ' · ' + data.part_of_speech + (data.cached ? ' · cached' : '');
        definition.textContent = data.definition;
        source.textContent = [data.source, data.license, ...data.source_urls].join(' · ');
    } catch (error) { status.textContent = error.message || 'Dictionary unavailable.'; }
    finally { button.disabled = false; }
});
