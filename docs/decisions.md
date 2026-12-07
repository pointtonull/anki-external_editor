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
- Only the standard (legacy) editor, which the Browser and the Add window build by default. The experimental new
  editor (`NewEditor`) has no `note` object; there the button only shows a tooltip.

**Consequences.** Anki waits while the external editor is open, as before. `tools/check_in_anki.py` (`make check`)
proves the button, the shortcut (real key press and mouse click), the Add window, an unchanged result and a failing
editor in a throwaway Anki.

**Revisit when** Anki makes the new editor the default, or drops `addButton`/`editor_did_init_buttons`.

**Evidence.** Bytecode of Anki 26.9.5's `aqt/editor_legacy.pyc` (`addButton`, `_onHtmlEdit`, `_save_current_note`)
and `aqt/editor.pyc` (`NewEditor`); `make check` ends in `RESULT: ok`.
