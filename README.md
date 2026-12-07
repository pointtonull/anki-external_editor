# External Editor for Anki

![Editing](/screenshots/editing.png)

Edits a field's HTML in the editor of your choice.

I created this add-on because I spent lot of time copying from Anki to
vim, editing, and copying back.

It allows you to specify your editor of preference.

# Usage

Click into a field, then press the ✎ button in the editor's toolbar or
Control+Shift+X (Windows key+Shift+X on Windows and Linux). The field opens in
your editor; save and close it, and the field shows what you saved. Anki waits
while the editor is open.

Anki's own Ctrl+Shift+X (⌘⇧X on macOS) still shows the field's HTML inline.
Earlier versions of this add-on took over the HTML dialog that key used to
open; Anki 26 no longer opens that dialog, so the add-on has its own button and
key.

# Installation

In Anki, menu: *Tools/Add-ons*, click *Get Add-ons...*, and enter:
```
16727059
```

Restart Anki to finish installation.

You can change the editor and the shortcut by clicking in "Config".

![Configuration](/screenshots/configuration.png)
