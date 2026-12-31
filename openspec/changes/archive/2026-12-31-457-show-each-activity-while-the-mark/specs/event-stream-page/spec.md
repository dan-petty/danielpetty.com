## ADDED Requirements

### Requirement: The timeline page loads the list on each stream open and merges the cards by id
The timeline page SHALL load `/api/activities` at page start and each time its `EventSource` fires
`open`, for the first open and for each reconnection. It SHALL merge the cards of the list with the
cards of the stream by activity id: it SHALL keep a card whose id is `card-<id>` as it is, SHALL
show no id twice, and SHALL NOT replace the whole container with the answer of the list.

#### Scenario: A late list keeps a card of the stream
- **WHEN** the browser test holds the answer of `/api/activities`, gives the stream one event of an
  activity, waits for its card, and then gives the held list, which does not hold that activity
- **THEN** the page holds exactly one card with the id `card-<id>` of that activity
- **AND** no id of a card of the page appears twice

#### Scenario: A card of the list and of the stream is one card
- **WHEN** the stream sends an event of an activity that the answer of `/api/activities` also holds
- **THEN** the page holds exactly one card with the id `card-<id>` of that activity

### Requirement: The timeline page places a list card by its published time
The timeline page SHALL put a card of the list at the position that its published time gives:
before the first card with an earlier `time.dateTime`, or at the end when there is none. It SHALL
show the list also when the stream does not open, with the mark `Not live`.

#### Scenario: A list card goes before an older card
- **WHEN** the page holds the card of an older activity and the list gives a newer activity
- **THEN** the card of the newer activity is before the card of the older activity

#### Scenario: The stream does not open
- **WHEN** the answer of `/api/stream/events` fails, so the stream does not open
- **THEN** the page holds the cards of `/api/activities`
- **AND** the mark reads `Not live`

### Requirement: The timeline page shows each activity stored during a gap of the stream
The timeline page SHALL load `/api/activities` again after each reconnection of the stream and
SHALL show each activity that was stored while the connection was down. It SHALL show that activity
exactly one time.

#### Scenario: A reconnection shows an activity stored during the gap
- **WHEN** the browser test ends the stream, gives the next answer of `/api/activities` one more
  activity, and lets the browser open the stream again
- **THEN** the page holds exactly one card with the id `card-<id>` of the activity of the gap
- **AND** that card is before the card of an older activity

### Requirement: The mark of the stream is live only while events arrive
While the connection is open, the timeline page SHALL show the mark `Live` only when a stream event
came within three ping intervals, and SHALL show `Not live` when no stream event came for three ping
intervals. A ping interval is 15 s, the keep-alive interval of `/api/stream/events`. A stream event
is the open of the stream, an SSE event named `ping`, and an event of an activity. The next stream
event SHALL set the mark to `Live` again. A lost connection SHALL set `Not live` at once.

#### Scenario: No event for three ping intervals expires the mark
- **WHEN** the browser test opens the page with a set clock, the stream opens and sends no event and
  no error, and the clock moves on by more than 45 s
- **THEN** the mark reads `Not live`

#### Scenario: A named ping keeps the mark live
- **WHEN** the browser test opens the page with a set clock, the stream opens and sends one SSE
  event named `ping` 40 s later, and the clock then moves on by 40 s
- **THEN** the mark reads `Live`
- **AND** when the clock moves on by 6 s more, the mark reads `Not live`
