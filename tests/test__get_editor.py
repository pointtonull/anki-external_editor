import subprocess

import pytest

import src
from src.utils import vim_has_gui


def put_vim(directory, probe_exit_code):
    """A fake `vim` on the PATH: the add-on asks it has('gui'), and the exit code is its answer (0 yes, 1 no)."""
    vim = directory / "vim"
    vim.write_text("#!/bin/sh\nexit {}\n".format(probe_exit_code))
    vim.chmod(0o755)
    return vim


@pytest.fixture
def only_path(tmp_path, monkeypatch):
    """A PATH holding just tmp_path, so no real editor can be found; the config names an editor that does not exist."""
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(src, "get_config", lambda: {"editor": "no-such-editor"})
    return tmp_path


def test__vim_has_gui__vim_with_gui(only_path):
    put_vim(only_path, 0)
    assert vim_has_gui()


def test__vim_has_gui__vim_without_gui(only_path):
    put_vim(only_path, 1)  # macOS's /usr/bin/vim
    assert not vim_has_gui()


def test__vim_has_gui__no_vim(only_path):
    assert not vim_has_gui()


def test__vim_has_gui__vim_that_hangs(only_path, mocker):
    put_vim(only_path, 0)
    mocker.patch("src.utils.subprocess.run", side_effect=subprocess.TimeoutExpired("vim", 5))
    assert not vim_has_gui()


def test__get_editor__skips_vim_without_gui(only_path):
    put_vim(only_path, 1)
    with pytest.raises(RuntimeError, match="Could not find external editor"):
        src.get_editor()


def test__get_editor__guesses_vim_with_gui(only_path):
    vim = put_vim(only_path, 0)
    assert src.get_editor() == [str(vim), "-gf"]


def test__get_editor__guesses_no_open_t_on_macos(only_path, mocker):
    # `open -t` returns before the file is edited: guessing it would silently change nothing.
    mocker.patch("sys.platform", "darwin")
    open_t = only_path / "open"
    open_t.write_text("#!/bin/sh\nexit 0\n")
    open_t.chmod(0o755)
    with pytest.raises(RuntimeError, match="Could not find external editor"):
        src.get_editor()


def test__get_editor__the_configured_editor_comes_first(only_path, monkeypatch):
    put_vim(only_path, 0)
    mine = only_path / "mine"
    mine.write_text("#!/bin/sh\nexit 0\n")
    mine.chmod(0o755)
    monkeypatch.setattr(src, "get_config", lambda: {"editor": "{} --wait".format(mine)})
    assert src.get_editor() == [str(mine), "--wait"]


def test__get_editor__a_found_editor_never_runs_the_vim_probe(only_path, monkeypatch, mocker):
    # get_editor runs on Anki's GUI thread at every press: the probe is only for a guess that reaches vim.
    mine = only_path / "mine"
    mine.write_text("#!/bin/sh\nexit 0\n")
    mine.chmod(0o755)
    monkeypatch.setattr(src, "get_config", lambda: {"editor": "{} --wait".format(mine)})
    probe = mocker.patch("src.vim_has_gui")
    src.get_editor()
    probe.assert_not_called()
