"""Write a consistent copy of the event store to stdout: `python -m src.backup`.

K8up runs this command in the event-stream container and stores its stdout
(k8s/event-stream/backup.yaml).
"""

import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from src.settings import Settings


def main() -> None:
    """Copy the store into a temporary directory, then stream the copy to stdout.

    The store is in WAL mode, so a copy of the file alone can miss committed rows. The online
    backup API of SQLite reads one consistent state while the service writes. An error ends the
    command before the first byte of output. The copy goes to stdout in chunks, so the memory use
    does not grow with the store.
    """
    # mode=rw makes a missing store an error. The default mode would create an empty one.
    store = f"{Path(Settings().EVENT_DB_PATH).absolute().as_uri()}?mode=rw"
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "events.db"
        with (
            closing(sqlite3.connect(store, uri=True)) as source,
            closing(sqlite3.connect(copy)) as target,
        ):
            source.backup(target)
        with copy.open("rb") as file:
            shutil.copyfileobj(file, sys.stdout.buffer)


if __name__ == "__main__":
    main()
