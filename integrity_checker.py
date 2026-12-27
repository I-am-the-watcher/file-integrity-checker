import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

# Saved hashes live next to this script
DB_PATH = Path(__file__).with_name("hashes.json")


def calculate_hash(path):
    """Return the SHA-256 hash of a file as 64 hex characters."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:              # "rb" = read raw bytes
        while chunk := f.read(4096):         # 4 KB at a time
            sha256.update(chunk)
    return sha256.hexdigest()


def load_database():
    """Read the saved records, or start empty on the first run."""
    if not DB_PATH.exists():
        return {}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_database(database):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(database, f, indent=4)


def save_hash(path, force=False):
    database = load_database()
    key = str(path.resolve())                # full path, so names don't clash

    if key in database and not force:
        print("A record already exists. Use --force to replace it.")
        return 2

    database[key] = {
        "sha256": calculate_hash(path),
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }
    save_database(database)
    print(f"Saved hash for {path.name}:\n{database[key]['sha256']}")
    return 0


def check_file(path):
    record = load_database().get(str(path.resolve()))

    if record is None:
        print("No saved hash for this file. Run 'save' first.")
        return 2
    if not path.is_file():
        print(f"ALERT: {path.name} is missing!")
        return 1

    current = calculate_hash(path)
    if current == record["sha256"]:
        print(f"OK: {path.name} is unchanged since {record['saved_at']}.")
        return 0

    print(f"ALERT: {path.name} has CHANGED since {record['saved_at']}!")
    print(f"Original: {record['sha256']}")
    print(f"Current:  {current}")
    return 1


def main():
    args = sys.argv[1:]
    force = "--force" in args
    args = [a for a in args if a != "--force"]

    if len(args) != 2 or args[0] not in ("save", "check"):
        print(__doc__)
        return 2

    command, path = args[0], Path(args[1])
    try:
        if command == "check":
            return check_file(path)
        if not path.is_file():
            print(f"File not found: {path}")
            return 2
        return save_hash(path, force)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Error: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())