import io
import os
import tempfile
import subprocess

from .utils import is_executable, find_command, vim_has_gui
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
    """The editor's argv without the file: the executable (whose path may hold spaces) and its options."""
    config = get_config()
    user_choice = config.get("editor")
    if is_executable(user_choice):
        return [user_choice]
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
    # `open -t` is not a guess: it returns before the file is edited, so nothing would change, silently.
    for editor in editors:
        # Only a vim built with a GUI can run `-g`; macOS's own /usr/bin/vim cannot and exits 2 at once.
        # Asked only when the guess gets this far, so a configured editor never pays for the probe.
        if editor == "vim -gf" and not vim_has_gui():
            continue
        command = find_command(editor)
        if command:
            return command

    raise RuntimeError("Could not find external editor")


def edit(text):
    editor = get_editor()

    # The field's contents go in a private (0700) directory that is removed on every way out, the
    # editor's own side files (backups, swap) with the field's file; mktemp left both behind.
    with tempfile.TemporaryDirectory(prefix="anki-external-editor-") as directory:
        filename = os.path.join(directory, "field.html")

        with io.open(filename, 'w', encoding='utf-8') as file:
            file.write(text)

        proc = subprocess.Popen(editor + [filename], close_fds=True)
        proc.communicate()
        if proc.returncode:
            raise RuntimeError("The editor ({}) exited with code {}, so the field was "
                               "left as it was.".format(subprocess.list2cmdline(editor), proc.returncode))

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
