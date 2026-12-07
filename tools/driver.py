"""Driver for check_in_anki.py: runs inside the throwaway Anki and opens fields in a fake external editor (see
sandbox.FAKE_EDITORS) from the ✎ button and from the shortcut, with real key presses and mouse clicks. Not part of the
add-on."""
import os

from aqt import dialogs, mw
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from . import driver_kit as kit

ADDON = os.environ["EXTEDIT_ADDON"]
BIN = os.environ["EXTEDIT_BIN"]
SHORTCUT = "Meta+Shift+X"  # the add-on's default; the sandbox's config names no shortcut, as an old config would not

# The ✎ button's rectangle in the editor page, in CSS pixels.
BUTTON_RECT_JS = """(function(){
    var b = document.querySelector('button[data-command="external_editor"]')
         || Array.from(document.querySelectorAll('button')).find(function(x){
                return (x.title || '').indexOf('external editor') >= 0; });
    if (!b) return null;
    var r = b.getBoundingClientRect();
    return {x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled, w: r.width};
})()"""
FIELDS_READY_JS = ("(function(){var n=0;document.querySelectorAll('*').forEach(function(e){if(e.shadowRoot){"
                   "var ed=e.shadowRoot.querySelector('anki-editable');if(ed)n++;}});return n>=2;})()")
FIELDS_JS = ("(function(){var out=[];document.querySelectorAll('*').forEach(function(e){if(e.shadowRoot){"
             "var ed=e.shadowRoot.querySelector('anki-editable');if(ed)out.push(ed.innerHTML);}});return out;})()")


def use_editor(name):
    mw.addonManager.writeConfig(ADDON, {"editor": os.path.join(BIN, name)})


def focus_field(editor, index):
    """Put the caret in field `index` (Anki's own focusField) and give the page keyboard focus."""
    window = editor.parentWindow
    window.activateWindow()
    window.raise_()
    editor.web.setFocus()
    editor.web.eval(f"focusField({index});")
    return kit.wait(lambda: editor.currentField == index and QApplication.focusWidget() is not None,
                    f"field {index} to take the focus")


def press_shortcut():
    """Press the shortcut as the keyboard would: a key event to whatever has the focus."""
    sequence = QKeySequence(SHORTCUT)[0]
    QTest.keyClick(QApplication.focusWidget(), sequence.key(), sequence.keyboardModifiers())


def closed(window):
    try:
        return not window.isVisible()
    except RuntimeError:  # Anki deletes a closed window's Qt object
        return True


def stored(nid, index):
    return mw.col.get_note(nid).fields[index]


def scenario():
    col = mw.col
    basic = col.models.by_name("Basic")
    note = col.new_note(basic)
    note["Front"], note["Back"] = "<b>hello</b>", "world"
    col.add_note(note, col.decks.id("Default"))
    nid = note.id

    kit.step("the shortcut in the Browser")
    browser = dialogs.open("Browser", mw)
    yield kit.wait(lambda: kit.exposed(browser), "the Browser to appear on screen")
    browser.search_for(f"nid:{nid}")
    editor = browser.editor
    yield kit.wait(lambda: editor.note is not None and editor.note.id == nid, "the note to load in the Browser's editor")
    yield kit.js_until(editor.web, FIELDS_READY_JS, "the note's fields to render", 20000)
    yield focus_field(editor, 0)
    press_shortcut()
    yield kit.wait(lambda: stored(nid, 0) == "<b>hello</b> EDITED", "the shortcut to save the edited Front field",
                   10000)
    kit.check("shortcut: the edited text is saved in the collection", True)
    shown = kit.js_until(editor.web, "(function(){var o=%s;return o[0].indexOf('EDITED')>=0?o:null;})()" % FIELDS_JS,
                         "the editor to show the edited Front field")
    yield shown
    # The page's editable keeps a trailing <br> that is not part of the field (the untouched Back shows "world<br>").
    kit.check("shortcut: the editor shows the edited field", shown.value[0].removesuffix("<br>") == "<b>hello</b> EDITED",
              shown.value)
    kit.check("shortcut: the other field is untouched", stored(nid, 1) == "world", stored(nid, 1))

    kit.step("the button in the Browser, by mouse")
    yield focus_field(editor, 1)
    rect = kit.js_value(editor.web, BUTTON_RECT_JS, "the button's position")
    yield rect
    kit.check("button: it is in the toolbar", bool(rect.value), rect.value)
    if not rect.value:
        return
    kit.check("button: it is enabled while a field has the focus", not rect.value["disabled"], rect.value)
    zoom = editor.web.zoomFactor()
    target = editor.web.focusProxy() or editor.web
    QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     QPoint(int(rect.value["x"] * zoom), int(rect.value["y"] * zoom)))
    yield kit.wait(lambda: stored(nid, 1) == "world EDITED", "a click on the button to save the edited Back field",
                   10000)
    kit.check("button: the field that had the focus is the one edited", stored(nid, 0) == "<b>hello</b> EDITED",
              stored(nid, 0))

    kit.step("no field has the focus")
    editor.currentField = None  # as after a blur; the last field focused (Back) is the one to edit
    editor._links["external_editor"](editor)  # what the button's bridge command runs
    yield kit.wait(lambda: stored(nid, 1) == "world EDITED EDITED", "the last focused field to be edited", 10000)
    kit.check("no focus: the last field focused is edited", stored(nid, 0) == "<b>hello</b> EDITED", stored(nid, 0))

    kit.step("an editor that changes nothing")
    use_editor("unchanged")
    before = col.get_note(nid).mod
    yield focus_field(editor, 0)
    press_shortcut()
    yield 1500
    kit.check("unchanged: the note is not saved again", col.get_note(nid).mod == before)

    kit.step("an editor that fails")
    use_editor("fails")
    yield focus_field(editor, 0)
    warning = kit.expect_modal("exited with code 3")
    press_shortcut()
    yield warning
    kit.check("failing editor: a warning names the exit code", "exited with code 3" in warning.value, warning.value)
    kit.check("failing editor: the field is left as it was", stored(nid, 0) == "<b>hello</b> EDITED", stored(nid, 0))
    use_editor("append_edited")
    browser.close()
    yield kit.wait(lambda: closed(browser), "the Browser to close")

    kit.step("the shortcut in the Add window")
    notes_before = col.note_count()
    add = dialogs.open("AddCards", mw)
    yield kit.wait(lambda: kit.exposed(add), "the Add window to appear on screen")
    editor = add.editor
    yield kit.js_until(editor.web, FIELDS_READY_JS, "the Add window's fields to render", 20000)
    editor.note.fields[0] = "draft"
    editor.loadNote(focusTo=0)
    yield kit.js_until(editor.web, "(function(){var o=%s;return o[0].replace(/<br>$/,'')==='draft';})()" % FIELDS_JS,
                       "the draft to show in the Add window")
    yield focus_field(editor, 0)
    press_shortcut()
    yield kit.wait(lambda: editor.note.fields[0] == "draft EDITED", "the shortcut to edit the new note's field", 10000)
    kit.check("add window: the new note holds the edited text", True)
    kit.check("add window: nothing is added to the collection", col.note_count() == notes_before,
              f"{notes_before} -> {col.note_count()}")
    editor.note.fields[0] = ""  # so closing does not ask to discard the draft
    editor.loadNote()
    yield 500
    add.close()


kit.start(scenario)
