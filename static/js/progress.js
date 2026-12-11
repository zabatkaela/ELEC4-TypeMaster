'use strict';
const mode = document.getElementById('progress-mode');
const duration = document.getElementById('progress-duration');
if (mode && duration) {
  const sync = () => {
    if (mode.value === 'practice') duration.value = 'all';
    // Keep the all option enabled and submitted by the form.
    for (const option of duration.options) option.disabled = mode.value === 'practice' && option.value !== 'all';
  };
  mode.addEventListener('change', sync);
  sync();
}

const historyBody=document.querySelector('.progress-history tbody');
if(historyBody)window.paginate(Array.from(historyBody.rows),document.getElementById('progress-pages'),rows=>historyBody.replaceChildren(...rows));
