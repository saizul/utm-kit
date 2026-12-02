import io
import json

from utm_kit.cli import main


def test_build(capsys):
    assert (
        main(
            [
                "build",
                "https://example.com",
                "--source",
                "x",
                "--medium",
                "email",
                "--campaign",
                "Go",
            ]
        )
        == 0
    )
    assert "utm_campaign=go" in capsys.readouterr().out


def test_build_error(capsys):
    assert main(["build", "nope", "--source", "x", "--medium", "email", "--campaign", "c"]) == 2
    assert "utm-kit:" in capsys.readouterr().err


def test_parse(capsys):
    assert main(["parse", "https://example.com/?utm_source=a"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["https://example.com/?utm_source=a"] == {"utm_source": "a"}


def test_strip(capsys):
    assert main(["strip", "https://example.com/?gclid=1&a=2"]) == 0
    assert capsys.readouterr().out.strip() == "https://example.com/?a=2"


def test_strip_stdin(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("https://example.com/?fbclid=1\n\n"))
    assert main(["strip", "-"]) == 0
    assert capsys.readouterr().out.strip() == "https://example.com/"


def test_check_ok_and_fail(capsys):
    good = "https://example.com/?utm_source=a&utm_medium=email&utm_campaign=c"
    assert main(["check", good]) == 0
    assert main(["check", "https://example.com/?utm_source=a"]) == 1
    out = capsys.readouterr().out
    assert "OK" in out and "FAIL" in out


def test_check_json_strict(capsys):
    url = "https://example.com/?utm_source=A&utm_medium=email&utm_campaign=c"
    assert main(["check", url]) == 0
    capsys.readouterr()
    assert main(["check", "--strict", "--json", url]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data[0]["ok"] is True and data[0]["issues"]


def test_check_allow_medium():
    url = "https://example.com/?utm_source=a&utm_medium=email&utm_campaign=c"
    assert main(["check", url, "--allow-medium", "cpc"]) == 1
    assert main(["check", url, "--allow-medium", "email"]) == 0
