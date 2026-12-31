'use strict';

// Activity text comes from outside sources (GitHub, RSS and notes).
// Put it in the page only through textContent, never as HTML.

const SOURCES = ['github', 'pixelfed', 'blog', 'note'];
const LINK_PROTOCOLS = ['http:', 'https:'];
// The time after which the page asks again for a stream that the server refused.
const STREAM_RETRY_MS = 10_000;
// The keep-alive interval of the service, and the time with no stream event before "Not live".
const PING_SECONDS = 15;
const LIVE_TIMEOUT_MS = 3 * PING_SECONDS * 1000;

const container = document.getElementById('activityContainer');
const streamState = document.getElementById('streamState');
const lastReading = document.getElementById('lastReading');
const loadingCard = document.getElementById('loadingCard');
const failedCard = document.getElementById('failedCard');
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

// Show the mark of this state of the event stream, and hide the other marks.
function showState(state) {
  for (const mark of streamState.children) mark.hidden = mark.dataset.state !== state;
}

// Keep the time of the last answer of the server. The mark "Not live" shows it.
function noteReading() {
  const time = new Date().toISOString().slice(0, 16).replace('T', ' ');
  lastReading.textContent = `, last reading ${time} UTC`;
}

// The stream gave an event, so the mark is "Live" until no event comes for three ping intervals.
let liveTimer = null;

function markLive() {
  noteReading();
  showState('live');
  clearTimeout(liveTimer);
  liveTimer = setTimeout(markNotLive, LIVE_TIMEOUT_MS);
}

function markNotLive() {
  clearTimeout(liveTimer);
  showState('not-live');
}

// Hide the loading panel and remove the empty notice, because the page has a card to show.
function removePlaceholders() {
  loadingCard.hidden = true;
  document.getElementById('emptyNotice')?.remove();
}

// Add a card of the list at the position that its published time gives.
function addCardInOrder(item) {
  if (document.getElementById(`card-${item.id}`)) return;
  removePlaceholders();
  const card = renderCard(item);
  const time = Date.parse(item.published_at);
  const older = [...container.querySelectorAll('.activity-card')].find(
    (other) => Date.parse(other.querySelector('time')?.dateTime) < time,
  );
  if (older) older.before(card);
  else container.append(card);
}

// Add the card of a stream event at the top, because the stream is the newest activity.
function addCardAtTop(item) {
  if (document.getElementById(`card-${item.id}`)) return;
  removePlaceholders();
  container.prepend(renderCard(item));
}

// Merge the list with the cards on the page. An activity that the event stream gave before stays.
async function loadActivities() {
  try {
    const res = await fetch('/api/activities?limit=25');
    if (!res.ok) throw new Error(`/api/activities gave HTTP ${res.status}`);
    const data = await res.json();
    noteReading();
    loadingCard.hidden = true;
    failedCard.hidden = true;
    for (const item of data) addCardInOrder(item);
    if (!container.querySelector('.activity-card') && !document.getElementById('emptyNotice')) {
      container.append(renderEmptyNotice());
    }
  } catch (err) {
    console.error('Error fetching activities:', err);
    loadingCard.hidden = true;
    failedCard.hidden = false;
  }
}

function setupSSE() {
  if (!window.EventSource) {
    markNotLive();
    return;
  }
  const evtSource = new EventSource('/api/stream/events');
  evtSource.addEventListener('open', () => {
    markLive();
    // The list holds each activity that was stored while the page had no connection.
    loadActivities();
  });
  evtSource.addEventListener('ping', markLive);
  evtSource.addEventListener('error', () => {
    markNotLive();
    // After a lost connection, the browser connects again by itself. After an answer with an error
    // status, such as during a deployment, it closes the stream for ever, so the page opens a new one.
    if (evtSource.readyState === EventSource.CLOSED) setTimeout(setupSSE, STREAM_RETRY_MS);
  });
  evtSource.addEventListener('message', (e) => {
    markLive();
    try {
      const item = JSON.parse(e.data);
      if (item && item.id) addCardAtTop(item);
    } catch {
      console.debug('SSE packet:', e.data);
    }
  });
}

loadActivities();
setupSSE();
