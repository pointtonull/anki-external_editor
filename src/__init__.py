import io
import os
import tempfile
import subprocess
import sys

from .utils import is_executable, find_executable
try:
    from aqt import gui_hooks, mw
    from aqt.operations.note import update_note
    from aqt.qt import QKeySequence
    from aqt.utils import showWarning, tooltip
except ImportError:  # outside Anki: the unit tests import this package
    gui_hooks = None

# On macOS Qt maps "Ctrl" to ⌘ and "Meta" to the Control key, so this is ⌃⇧X there,
# next to Anki's own ⌘⇧X (the field's inline HTML view); Meta is the Windows key elsewhere.
DEFAULT_SHORTCUT = "Meta+Shift+X"


def get_config():
    return mw.addonManager.getConfig(__name__) or {}


def get_editor():
    config = get_config()
    user_choice = config.get("editor")
    if is_executable(user_choice):
        return user_choice
    editors = [
        user_choice,
        user_choice + ".exe",
        "notepad++.exe",
        "notepad.exe",
        "code --wait",
        "gvim -f",
        "vim -gf",
        "atom",
        "atom.exe",
        "gedit",
    ]
    if sys.platform == "darwin":
        editors.append("open -t")
    for editor in editors:
        command = find_executable(editor)
        if command:
            return command

    raise RuntimeError("Could not find external editor")


def edit(text):
    editor = get_editor()
    filename = tempfile.mktemp(suffix=".html")

    with io.open(filename, 'w', encoding='utf-8') as file:
        file.write(text)

    cmd_list = editor.split() + [filename]
    proc = subprocess.Popen(cmd_list, close_fds=True)
    proc.communicate()
    if proc.returncode:
        raise RuntimeError("The editor ({}) exited with code {}, so the field was "
                           "left as it was.".format(editor, proc.returncode))

    with io.open(filename, 'r', encoding='utf-8') as file:
        return file.read()


def edit_field_externally(editor):
    """Open the focused field (or the last one focused) in the external editor and
    put what it saved back into the note, the way Anki's own HTML editor does."""
    if not hasattr(editor, "note"):  # the experimental new editor has no note object
        tooltip("External Editor needs Anki's standard editor: turn the "
                "experimental new editor off.", parent=editor.widget)
        return
    note = editor.note
    field = editor.currentField
    if field is None:
        field = editor.last_field_index
    if note is None or field is None:
        tooltip("Click into a field first.", parent=editor.widget)
        return
    text = note.fields[field]
    try:
        new_text = edit(text)
    except RuntimeError as error:
        showWarning("External Editor: {}\n\nSet the editor in Tools > Add-ons > "
                    "External Editor for Anki > Config.".format(error),
                    parent=editor.widget)
        return
    if new_text == text:
        return
    note.fields[field] = new_text
    if not editor.addMode:  # a note being added is saved by the Add button
        update_note(parent=editor.widget, note=note).run_in_background(initiator=editor)
    editor.loadNote(focusTo=field)


def add_editor_button(buttons, editor):
    keys = get_config().get("shortcut") or DEFAULT_SHORTCUT
    # Anki registers `keys` for the button but leaves it out of the tooltip.
    native = QKeySequence(keys).toString(QKeySequence.SequenceFormat.NativeText)
    buttons.append(editor.addButton(
        None,
        "external_editor",
        edit_field_externally,
        tip="Edit the field's HTML in your external editor ({})".format(native),
        label="✎",
        keys=keys,
    ))


if gui_hooks:
    gui_hooks.editor_did_init_buttons.append(add_editor_button)
