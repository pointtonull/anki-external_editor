import os

import pytest

import src


def put_editor(directory, body):
    """A fake editor: a script that gets the field's file as its last argument; it records the path in `seen`."""
    script = directory / "fake-editor"
    seen = directory / "seen"
    script.write_text('#!/bin/sh\necho "$1" >> "{}"\n{}\n'.format(seen, body))
    script.chmod(0o755)
    return script, seen


@pytest.fixture
def temp_root(tmp_path, monkeypatch):
    """tempfile creates its files here, so a test can see what is left behind."""
    root = tmp_path / "tmp"
    root.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(root))
    return root


def use_editor(monkeypatch, script):
    monkeypatch.setattr(src, "get_config", lambda: {"editor": str(script)})


def test__edit__returns_what_the_editor_saved(tmp_path, temp_root, monkeypatch):
    script, seen = put_editor(tmp_path, 'printf "<b>new</b>" > "$1"')
    use_editor(monkeypatch, script)
    assert src.edit("<i>old</i>") == "<b>new</b>"
    assert seen.read_text().strip().endswith(".html")


def test__edit__the_editor_is_given_the_field_text(tmp_path, temp_root, monkeypatch):
    copy = tmp_path / "copy"
    script, _ = put_editor(tmp_path, 'cp "$1" "{}"'.format(copy))
    use_editor(monkeypatch, script)
    src.edit("<i>ñandú</i>")
    assert copy.read_text(encoding="utf-8") == "<i>ñandú</i>"


def test__edit__leaves_no_file_behind(tmp_path, temp_root, monkeypatch):
    script, seen = put_editor(tmp_path, 'printf "new" > "$1"; touch "$1~"')  # an editor's backup file too
    use_editor(monkeypatch, script)
    src.edit("old")
    assert not os.path.exists(seen.read_text().strip())
    assert os.listdir(temp_root) == []


def test__edit__leaves_no_file_behind_when_the_editor_fails(tmp_path, temp_root, monkeypatch):
    script, seen = put_editor(tmp_path, "exit 3")
    use_editor(monkeypatch, script)
    with pytest.raises(RuntimeError, match="exited with code 3"):
        src.edit("old")
    assert not os.path.exists(seen.read_text().strip())
    assert os.listdir(temp_root) == []


def test__edit__leaves_no_file_behind_when_the_editor_cannot_start(tmp_path, temp_root, monkeypatch):
    monkeypatch.setattr(src, "get_editor", lambda: [str(tmp_path / "no-such-editor")])
    with pytest.raises(OSError):
        src.edit("old")
    assert os.listdir(temp_root) == []


def put_spaced_editor(tmp_path):
    """A fake editor in directories named like Windows' `Program Files`; it records its arguments in `argv`."""
    directory = tmp_path / "Program Files" / "My Editor"
    directory.mkdir(parents=True)
    script = directory / "fake-editor"
    argv = directory / "argv"
    # The field's file is the last argument; the ones before it are the configured options.
    script.write_text(
        '#!/bin/sh\nfor file; do :; done\nprintf "%s\\n" "$@" > "{}"\nprintf "<b>new</b>" > "$file"\n'.format(argv))
    script.chmod(0o755)
    return script, argv


def test__edit__an_editor_path_with_spaces(tmp_path, temp_root, monkeypatch):
    script, argv = put_spaced_editor(tmp_path)
    use_editor(monkeypatch, script)
    assert src.edit("<i>old</i>") == "<b>new</b>"
    assert len(argv.read_text().splitlines()) == 1  # only the field's file


def test__edit__options_for_an_editor_found_on_a_path_with_spaces(tmp_path, temp_root, monkeypatch):
    script, argv = put_spaced_editor(tmp_path)
    monkeypatch.setenv("PATH", str(script.parent))
    monkeypatch.setattr(src, "get_config", lambda: {"editor": "fake-editor --wait -x"})
    assert src.edit("<i>old</i>") == "<b>new</b>"
    args = argv.read_text().splitlines()
    assert args[:2] == ["--wait", "-x"]
    assert len(args) == 3


def test__edit__an_escaped_path_with_spaces_and_options(tmp_path, temp_root, monkeypatch):
    script, argv = put_spaced_editor(tmp_path)
    escaped = str(script).replace(" ", "\\ ")
    monkeypatch.setattr(src, "get_config", lambda: {"editor": escaped + " --wait"})
    assert src.edit("<i>old</i>") == "<b>new</b>"
    args = argv.read_text().splitlines()
    assert args[0] == "--wait"
    assert len(args) == 2
