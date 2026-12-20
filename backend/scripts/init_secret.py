"""Generate a local signing key once without printing it."""

from pathlib import Path
from secrets import token_hex

from app.db import Settings


def main():
    path = Path(__file__).resolve().parents[2] / ".env"
    if Settings().jwt_secret:
        print("JWT_SECRET already configured. No changes made.")
        return
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    entry = "JWT_SECRET=" + token_hex(32)
    for index, line in enumerate(lines):
        if line.partition("=")[0].strip() == "JWT_SECRET":
            lines[index] = entry
            break
    else:
        lines.append(entry)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Configured local JWT_SECRET.")


if __name__ == "__main__":
    main()
