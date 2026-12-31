# event-stream-sse Specification

## Purpose

What a client of the Server-Sent Events endpoint `/api/stream/events` gets: the names of the events
of the stream and the keep-alive that holds the connection open. It does not cover the page that
reads the stream.

## Requirements

### Requirement: The keep-alive of the stream is an event named ping
`/api/stream/events` SHALL send its keep-alive as an SSE event named `ping`, with a `data` field
that is not empty, each `STREAM_PING_SECONDS` of an idle stream. It SHALL send no keep-alive as an
SSE comment, and it SHALL keep the stream open through the edge proxy that closes a request which
sends no byte for 125 s.

#### Scenario: An idle stream gives a named ping event
- **WHEN** a test sets `STREAM_PING_SECONDS` to a short value, opens `/api/stream/events` on a store
  with no new item, and reads the frames of the stream
- **THEN** a frame holds the line `event: ping` and a `data` line that is not empty
- **AND** the frame arrives in less than three times the ping interval, so the stream stays open
- **AND** no frame is a comment line alone

#### Scenario: An item event keeps its own name and id
- **WHEN** the store gets an item while a client reads the stream
- **THEN** the event of that item has no name, its data is the item as JSON, and its id is the
  SQLite rowid of the item
