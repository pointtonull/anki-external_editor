import os
import sys

from pytest import fixture

from src.utils import (
    find_command,
    is_executable,
    split_exec_options,
    escaping_end,
)


WINDOWS_PATHEXT = ".COM;.EXE;.BAT;.CMD;.VBS;.VBE;.JS;.JSE;.WSF;.WSH"
FAKE_PATH = os.path.join("tests", "fake_path")


ENVS = [
    {
        "os": "Windows",
        "cmd": "code --wait",
        "patch": {
            "sys.platform": "win32",
            "os.environ": {"PATHEXT": WINDOWS_PATHEXT, "PATH": FAKE_PATH},
            "os.pathsep": ";",
        },
        "result_end": ["code.exe", "--wait"],
    },
    {
        "os": "Linux",
        "cmd": "code --wait",
        "patch": {
            "sys.platform": "linux",
            "os.environ": {"PATH": FAKE_PATH},
            "os.pathsep": ":",
        },
        "result_end": ["code", "--wait"],
    },
]

OPTIONS = [
    {"cmd": "code --wait", "executable": "code", "options": " --wait"},
    {"cmd": "vim -gf", "executable": "vim", "options": " -gf"},
    {"cmd": "vim -g -f", "executable": "vim", "options": " -g -f"},
    {"cmd": r"code\ editor -f", "executable": "code editor", "options": " -f"},
]


@fixture(params=ENVS)
def env_case(request, mocker):
    for key, value in request.param["patch"].items():
        mocker.patch(key, value)
    return request.param


def test__find_command__find_python():
    # We know python is installed
    command = find_command("python")
    assert command
    assert command[0] != "python"
    assert len(command) == 1


def test__find_command__find_extensions(env_case):
    answer = env_case["result_end"]
    cmd = env_case["cmd"]

    result = find_command(cmd)

    assert result[0].endswith(answer[0])
    assert result[1:] == answer[1:]


@fixture(params=OPTIONS)
def with_options(request):
    return request.param


def test__escaping_end__examples():
    assert 1 == escaping_end("command\\")
    assert 2 == escaping_end("command\\\\")
    assert 3 == escaping_end("command\\\\\\")


def test__split_exec_options(with_options):
    cmd = with_options["cmd"]
    good_executable = with_options["executable"]
    good_options = with_options["options"]

    executable, options = split_exec_options(cmd)

    assert good_executable == executable
    assert good_options == options


def test__find_command__with_arguments(env_case):
    cmd = env_case["cmd"]
    answer = env_case["result_end"]

    result = find_command(cmd)

    assert result[0].endswith(answer[0])
    assert result[1:] == answer[1:]


def test__find_command__keeps_a_path_with_spaces_whole(tmp_path):
    # The executable and its options are separate items, so a space inside the path is not a split point.
    directory = tmp_path / "Program Files" / "My Editor"
    directory.mkdir(parents=True)
    editor = directory / "editor"
    editor.write_text("#!/bin/sh\n")
    editor.chmod(0o755)

    escaped = str(editor).replace(" ", "\\ ")
    assert find_command(escaped) == [str(editor)]
    assert find_command(escaped + " --wait -x") == [str(editor), "--wait", "-x"]


def test__find_command__nothing_found():
    assert find_command("no-such-editor --wait") is None
    assert find_command("/no/such dir/editor --wait") is None
