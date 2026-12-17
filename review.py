"""Generate a review bundle in isolation. Never load the Windows signing key."""
import shutil
import tempfile
from unittest.mock import patch
from pathlib import Path

import monthly_catalog as task
from test_monthly import verify


def main():
    dest = task.OUT
    dest.mkdir(exist_ok=True)
    state = "bekleyen.json"
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        if (dest / state).exists():
            shutil.copyfile(dest / state, folder / state)
        with patch.object(task, "OUT", folder):
            task.run()
        archive = next(folder.glob("*.zip"))
        meta, changes = verify(archive)
        candidates = meta["candidates"]
        if not set(candidates).issubset({r["extension"] for r in changes}):
            raise ValueError("Missing translations")
        flags = {
            "multiple": sorted(k for k, rows in candidates.items() if len(rows) > 1),
            "changed": meta["changed"],
            "missing": meta["unconfirmed"],
            "excluded": meta["held"],
        }
        (folder / "review.json").write_bytes(task.encode(flags))
        archive.rename(folder / "review.zip")
        for name in (state, "Son-Rapor.txt", "review.zip", "review.json"):
            shutil.copyfile(folder / name, dest / name)


if __name__ == "__main__":
    main()
