// Ask the Ledger: sends a question to /api/ask and shows the answer. Used by ask.html and the home page box.
function askLedger(o) {
  var LABEL = { econ: 'Yearly figures', president: 'President', congress: 'Congress', election: 'Election', wage: 'Minimum wage', item: 'Law or ruling' };
  function show(text, muted, sources) {
    o.out.hidden = false; o.ans.textContent = text; o.ans.className = 'ans' + (muted ? ' muted' : ''); o.srcs.innerHTML = '';
    (sources || []).forEach(function (s) {
      var p = s.split(':'), c = document.createElement('span'); c.className = 'chip';
      c.textContent = (LABEL[p[0]] || 'Source') + ' · ' + (p[1] || ''); o.srcs.appendChild(c);
    });
    o.out.scrollIntoView({ block: 'nearest' });  // on phones the answer can open under the timeline bar
  }
  o.form.addEventListener('submit', function (e) {
    e.preventDefault(); var text = o.input.value.trim(); if (!text || o.button.disabled) return;
    o.button.disabled = true; o.button.textContent = 'Looking it up…'; show('Checking the Ledger…', true);
    fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: text }) })
      .then(function (r) { return r.json().then(function (j) { return [r.status, j]; }); })
      .then(function (x) {
        var s = x[0], j = x[1];
        if (s === 200) show(j.answer, j.declined, j.sources);
        else if (s === 503) show(j.message || 'Ask the Ledger isn\'t switched on yet. Check back soon.', true);
        else show(j.message || 'Something went wrong. Please try again.', true);
      })
      .catch(function () { show('Could not reach the server. Please try again.', true); })
      .then(function () { o.button.disabled = false; o.button.textContent = 'Ask'; });
  });
}
