'use strict';

// Activity text comes from outside sources (GitHub, RSS and notes).
// Put it in the page only through textContent, never as HTML.

const SOURCES = ['github', 'pixelfed', 'blog', 'note'];
const LINK_PROTOCOLS = ['http:', 'https:'];

const container = document.getElementById('activityContainer');
const handleBadge = document.getElementById('handleBadge');
const handleText = handleBadge.querySelector('span');
const handle = handleText.textContent;

handleBadge.addEventListener('click', () => {
  navigator.clipboard.writeText(handle).then(() => {
    handleText.textContent = 'Copied to clipboard!';
    setTimeout(() => { handleText.textContent = handle; }, 2000);
  });
});

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function formatTime(isoStr) {
  if (!isoStr) return '';
  try {
    const date = new Date(isoStr);
    return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  } catch {
    return isoStr;
  }
}

// Return the URL only when it is an absolute http: or https: URL.
// Any other scheme, such as javascript: or data:, gets no link.
function linkUrl(value) {
  try {
    const url = new URL(value);
    return LINK_PROTOCOLS.includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

function cardTop(badgeText, badgeClass, timeElement) {
  const top = element('div', 'card-top');
  top.append(element('span', `phosphor-card__id source-badge ${badgeClass}`.trim(), badgeText), timeElement);
  return top;
}

function renderCard(item) {
  const card = element('article', 'phosphor-card activity-card');
  card.id = `card-${item.id}`;

  const sourceClass = SOURCES.includes(item.source) ? item.source : 'github';
  const time = element('time', 'time-ago', formatTime(item.published_at));
  if (item.published_at) time.dateTime = item.published_at;

  const title = element('h3', 'activity-title');
  const href = linkUrl(item.url);
  if (href) {
    const link = element('a', null, item.title);
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    title.append(link);
  } else {
    title.textContent = item.title ?? '';
  }

  const tags = element('div', 'phosphor-card__tags card-tags');
  for (const tag of item.tags || []) {
    tags.append(element('span', 'tag-pill', `#${tag}`));
  }

  card.append(
    cardTop(item.source, sourceClass, time),
    title,
    element('p', 'activity-content', item.content || ''),
    tags,
  );
  return card;
}

function renderEmptyNotice() {
  const card = element('div', 'phosphor-screen stream-notice');
  card.append(
    cardTop('Node', '', element('span', 'time-ago', 'Initialized')),
    element('h3', 'activity-title', 'Event Stream Initialized'),
    element(
      'p',
      'activity-content',
      'The harvester is standing by. Public GitHub commits and federated updates will appear here automatically.',
    ),
  );
  return card;
}

async function loadActivities() {
  try {
    const res = await fetch('/api/activities?limit=25');
    const data = await res.json();
    if (data.length === 0) {
      container.replaceChildren(renderEmptyNotice());
      return;
    }
    container.replaceChildren(...data.map(renderCard));
  } catch (err) {
    console.error('Error fetching activities:', err);
  }
}

function setupSSE() {
  if (!window.EventSource) return;
  const evtSource = new EventSource('/api/stream/events');
  evtSource.onmessage = function (e) {
    try {
      const item = JSON.parse(e.data);
      if (item && item.id && !document.getElementById(`card-${item.id}`)) {
        container.prepend(renderCard(item));
      }
    } catch {
      console.debug('SSE packet:', e.data);
    }
  };
}

loadActivities();
setupSSE();
