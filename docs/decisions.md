# Decisions

## ADR-001: open the field from our own button and shortcut, not by patching `_onHtmlEdit` (2026-12-07)

**Context.** Up to 2020 the add-on replaced `aqt.editor.Editor._onHtmlEdit`, the dialog Anki opened for
Ctrl+Shift+X. In Anki 26.9.5 the add-on still loads and the patch still applies, but nothing calls that method any
more: Ctrl+Shift+X is handled inside the editor page (it shows the field's HTML inline) and no part of the page sends
the `htmlEdit` command or opens the `onAdvanced` menu. The add-on did nothing.

**Decision.**
- Register a ✎ toolbar button with a shortcut through `gui_hooks.editor_did_init_buttons` and `Editor.addButton`.
  `addButton` saves the page into the note before calling us (`call_after_note_saved`).
- Default shortcut `Meta+Shift+X`, configurable as `shortcut` in the add-on's config: ⌃⇧X on macOS, beside Anki's own
  ⌘⇧X, so the inline HTML view keeps its key. A config saved by an older version has no `shortcut` and gets the
  default.
- Edit the focused field, or the last one focused (`last_field_index`) when a blur has cleared `currentField`.
- Write back as Anki 26's own HTML dialog does: set the field, `update_note(...).run_in_background(initiator=editor)`
  unless the note is being added, then `loadNote(focusTo=field)`. No `note.flush()`. Nothing is written when the text
  comes back unchanged.
- A missing editor or one that exits non-zero shows a warning instead of silently changing nothing (macOS's
  `/usr/bin/vim -gf` exits 2 at once, having no GUI).
- Only the standard (legacy) editor, which the Browser, the Add window and Edit Current build by default. The
  experimental new editor (`NewEditor`, also opened by holding Shift while opening those windows) has no `note` object;
  there the ✎ button still shows, but only says in a tooltip that it needs the standard editor.

**Consequences.** Anki waits while the external editor is open, as before. `tools/check_in_anki.py` (`make check`)
proves, in a throwaway Anki, the shortcut (a real key press) and the button (a real mouse click) in the Browser, the
Add window and Edit Current, an unchanged result and a failing editor (no save), and the tooltip in the new editor.

**Revisit when** Anki makes the new editor the default, or drops `addButton`/`editor_did_init_buttons`.

**Evidence.** Bytecode of Anki 26.9.5's `aqt/editor_legacy.pyc` (`addButton`, `_onHtmlEdit`, `_save_current_note`)
and `aqt/editor.pyc` (`NewEditor`); `make check` ends in `RESULT: ok`.

## ADR-002: the editor guess only offers editors that can work (2026-12-10)

**Context.** With the shipped config (`notepad++.exe`, found nowhere on a Mac) and the PATH of an Anki started from the
Dock (`/usr/bin:/bin:/usr/sbin:/sbin`), `get_editor()` guessed `/usr/bin/vim -gf`. Apple's vim is built without a GUI:
`vim -gf` prints `E25: GUI cannot be used: Not enabled at compile time` and exits 2 at once. ADR-001's warning made that
visible, but the guess itself was wrong, and the same happens on Linux with a `vim` that is not `vim-gtk`. The only guess
after it on macOS was `open -t`, which returns before the file is edited, so `edit()` reads the text back unchanged and
the add-on does nothing, with no message.

**Decision.**
- `vim -gf` is a candidate only when `utils.vim_has_gui()` says the `vim` on the PATH has a GUI. It asks vim itself,
  `vim -es -u NONE -i NONE -c "if has('gui') | qa! | else | cquit | endif"` (exit 0 = GUI), with stdin and output
  discarded and a 5 s timeout, because Anki runs this on its GUI thread. A vim that is missing, cannot run or hangs has
  no GUI.
- `open -t` is no longer guessed. With no usable editor the add-on says "Could not find external editor" and points to
  Config, the warning ADR-001 added, instead of doing nothing.
- An editor the user writes in the config is used as written, with no probe: `vim -gf` there still runs and, if that vim
  has no GUI, ADR-001's exit-code warning names it.

**Consequences.** On a Mac with no configured editor and no editor on the Dock's PATH, the first press of the button
shows a warning instead of opening something that closes at once. The probe runs only when the guess gets as far as
`vim -gf`, so a configured editor that resolves (the config's own, `code --wait`, `gvim -f`) never starts vim.

**Revisit when** a macOS fallback that waits for the file to be edited exists (`open -t` does not; `open -W -n -t`
would wait for the whole app to quit, and TextEdit may open `.html` as rendered text instead of source: neither was
tried here), or a user reports a vim whose `has('gui')` is wrong.

**Evidence.** Under `PATH=/usr/bin:/bin:/usr/sbin:/sbin` on macOS (Darwin 25.6.0, Apple vim): before the change
`get_editor()` returned `/usr/bin/vim -gf` for `{"editor": "no-such-editor"}` and for the shipped `notepad++.exe`; after,
both raise `RuntimeError: Could not find external editor`, and the xvim command in use still resolves unchanged.
`/usr/bin/vim -gf x` exits 2 with E25; the probe exits 1 on it (`vim_has_gui()` is `False`) and 0 for a plain `qa!`.
`tests/test__get_editor.py` covers the probe (GUI, no GUI, no vim, hang) and the guess, with fake `vim` scripts. Not
checked: a vim that really has a GUI (none installed here), so the `has('gui')` true branch is tested only with a fake.

## ADR-003: the editor is an argv list, never a string split on whitespace (2026-12-10)

**Context.** `get_editor()` returned one string (`/path/to/editor --wait`) and `edit()` ran `editor.split()` on it, so
an executable whose path has a space (`C:\Program Files\Notepad++\notepad++.exe`, or `code` found on a PATH entry such as
`C:\Program Files\Microsoft VS Code\bin`) became several arguments and the editor never started. `find_executable` had
already lost where the executable ends: it returned the original string, backslash escapes included, or the found path
glued to the options.

**Decision.** `utils.find_command(cmd)` (was `find_executable`) returns the argv, `[resolved executable] + options`, with
the executable the first item as `split_exec_options` parsed it (first token, `\ ` for a space) and the options split on
whitespace as before. `get_editor()` returns that list, or `[config value]` when the whole config value is an existing
executable. `edit()` runs `editor + [file]` and no longer splits anything.

**Consequences.** A path with spaces works as the whole config value on every OS, and with options through `\ ` on macOS
and Linux. Not changed: quoted options (`--flag "a b"`) are still not supported, and a Windows path followed by options
cannot be written, because `split_exec_options` takes `\` as an escape and drops the separators.

**Revisit when** a user needs a Windows editor path with spaces plus options, or quoted options.

**Evidence.** `tests/test__edit.py` runs fake editors under a `Program Files/My Editor` directory (bare path, found on
PATH with options, `\ `-escaped with options): all three failed before the change and pass after. `make check` ends in
`RESULT: ok`, and Carlos's configured xvim command resolves to the same three arguments as before. Windows itself was
not run: the spaced paths are exercised on macOS only.
