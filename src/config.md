### External editor: Advanced Configuration

**editor** [string]: The text editor to use, some common values are:

- **vim -gf** ideal for old-school users, with a vim built with a GUI (gvim, MacVim, vim-gtk): macOS's own
  `/usr/bin/vim` has none and exits at once
- **code** common handler for [VSCode](https://code.visualstudio.com/Download)
- **atom** for lightweight editor [atom](https://atom.io/)
- **notepad++.exe** Windows' popular [Notepad++](https://notepad-plus-plus.org/downloads/)

If the specified editor could not be found, it'll try to make an educated guess.
The editor must wait until you are done (`code --wait`, `gvim -f`), or the field
is read back before you have edited it. That rules out macOS's `open -t`: it
returns at once, so the field would be left as it was. On macOS, Anki started from the Dock only
searches `/usr/bin:/bin:/usr/sbin:/sbin`, so give the full path of an editor
installed elsewhere (`/usr/local/bin/zed --wait`).

**shortcut** [string]: the key that opens the field in the editor; the ✎ button
in the editor's toolbar does the same. The default, `Meta+Shift+X`, is
Control+Shift+X on macOS and Windows key+Shift+X elsewhere (`Ctrl` is ⌘ on
macOS). It applies to editors opened after the change.

In Windows remember to escape backslashes, write them twice:

```
{
    "editor": "C:\\Windows\\sol.exe"
}
```

A path with spaces works as it is when it is the whole value (`"C:\\Program Files\\Notepad++\\notepad++.exe"`). With
options after it, put a backslash before each space of the path, written twice in the JSON
(`"/Applications/My\\ Editor/editor --wait"`); that is for macOS and Linux, since Windows paths already use backslashes.
