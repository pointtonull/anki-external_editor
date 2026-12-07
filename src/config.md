### External editor: Advanced Configuration

**editor** [string]: The text editor to use, some common values are:

- **vim -gf** ideal for old-school users
- **open -t** leaves MacOS make the decision
- **code** common handler for [VSCode](https://code.visualstudio.com/Download)
- **atom** for lightweight editor [atom](https://atom.io/)
- **notepad++.exe** Windows' popular [Notepad++](https://notepad-plus-plus.org/downloads/)

If the specified editor could not be found, it'll try to make an educated guess.
The editor must wait until you are done (`code --wait`, `gvim -f`), or the field
is read back before you have edited it. On macOS, Anki started from the Dock only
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
