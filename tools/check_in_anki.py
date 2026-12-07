#!/usr/bin/env python3
"""Check the add-on inside a real (throwaway) Anki: the ✎ button and the shortcut open a field in an external editor
(a fake one), in the Browser, the Add window and Edit Current, and what it saves reaches the note; in Anki's new editor
it only shows a tooltip. tests/ covers the pure logic.

    python3 tools/check_in_anki.py [--anki PATH] [--addon-folder NAME] [--keep]

Uses a separate Anki profile and base folder (see sandbox.py), never yours. Windows of that Anki flash up for about
half a minute. It never waits forever: if something it waits for does not appear it stops, says what and why, and
leaves PNGs of what was on screen in the sandbox folder it names.
Exit status: 0 all checks passed, 1 a check failed or the run timed out, 2 the harness itself gave up (Anki stuck).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sandbox  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--anki", default=sandbox.DEFAULT_ANKI, help="Anki executable (default: %(default)s)")
    parser.add_argument("--timeout", type=int, default=120, help="seconds for the whole run (default: %(default)s)")
    parser.add_argument("--startup-timeout", type=int, default=45,
                        help="seconds for Anki to open the profile (default: %(default)s)")
    parser.add_argument("--keep", action="store_true", help="keep the sandbox folder (its logs) afterwards")
    parser.add_argument("--addon-folder", default="16727059",
                        help="folder name for the add-on in the sandbox (default: the AnkiWeb id, %(default)s)")
    args = parser.parse_args()
    result = sandbox.run_driver(sandbox.REPO / "tools" / "driver.py", args.anki, args.timeout, args.keep,
                                addon_name=args.addon_folder, startup_timeout=args.startup_timeout)
    print(result.log)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
