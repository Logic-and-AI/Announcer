const status = document.querySelector('#status');
const list = document.querySelector('#notices');
const dateFormat = new Intl.DateTimeFormat('en-GB', {
  dateStyle: 'medium',
  timeZone: 'Europe/Athens',
});

function renderNotice(notice) {
  const details = document.createElement('details');
  const summary = document.createElement('summary');
  const date = document.createElement('time');
  date.dateTime = notice.published;
  date.textContent = dateFormat.format(new Date(notice.published));
  const title = document.createElement('span');
  title.className = 'notice-title';
  title.textContent = notice.title;
  summary.append(date, title);
  details.append(summary);

  const content = document.createElement('div');
  content.className = 'notice-content';
  if (notice.excerpt) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Excerpt. Open the Greek announcement for the full text.';
    content.append(note);
  }
  const translation = document.createElement('div');
  // The publisher removes active content and unsafe URLs before committing this HTML.
  translation.innerHTML = notice.body_html;
  content.append(translation);

  const original = new URL(notice.url);
  if (original.protocol === 'https:' && original.hostname === 'philosophy.uoi.gr') {
    const link = document.createElement('a');
    link.className = 'original-link';
    link.href = original.href;
    link.hreflang = 'el';
    link.textContent = 'Read the Greek original ↗';
    content.append(link);
  }
  details.append(content);
  return details;
}

async function loadAnnouncements() {
  status.hidden = false;
  status.textContent = 'Loading announcements…';
  try {
    const response = await fetch('announcements.json');
    if (!response.ok) throw new Error('Announcements unavailable');
    const snapshot = await response.json();
    if (snapshot.schema !== 1 || !Array.isArray(snapshot.announcements) || snapshot.announcements.length === 0) {
      throw new Error('No announcements were published');
    }
    const cards = snapshot.announcements.map(renderNotice);
    const update = document.createElement('time');
    update.dateTime = snapshot.updated_at;
    update.textContent = dateFormat.format(new Date(snapshot.updated_at));
    list.replaceChildren(...cards);
    const count = cards.length === 1 ? '1 notice' : `${cards.length} notices`;
    status.replaceChildren(`${count} · Translations updated `, update);
    if (snapshot.model === 'utter-project/EuroLLM-9B-Instruct') {
      const link = document.createElement('a');
      link.href = 'https://huggingface.co/utter-project/EuroLLM-9B-Instruct';
      link.textContent = 'EuroLLM-9B-Instruct';
      document.querySelector('footer').replaceChildren('Machine translation by ', link, ' under Apache 2.0.');
    }
  } catch {
    status.textContent = 'English announcements are temporarily unavailable. The Greek archive is available above.';
  }
}

loadAnnouncements();
