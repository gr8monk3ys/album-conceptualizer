"""Tests for the `album-conceptualizer` command line, run through main()."""

import sys

import pytest

from album_conceptualizer import __version__, cli
from album_conceptualizer.export.formats import AlbumExporter, ExportFormat, ExportResult
from album_conceptualizer.models.album import Album, Song


def _run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["album-conceptualizer", *args])
    cli.main()


def _album_file(tmp_path):
    album = Album(title="Test Album")
    album.add_song(Song(title="Opener", track_number=1))
    path = tmp_path / "album.json"
    path.write_text(album.model_dump_json())
    return path


def test_version_is_the_package_version(monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run(monkeypatch, "--version")
    assert exc_info.value.code == 0
    assert capsys.readouterr().out.split()[-1] == __version__


def test_new_then_export(monkeypatch, tmp_path, capsys):
    _run(monkeypatch, "new", "My Album", "-o", str(tmp_path))
    _run(monkeypatch, "export", str(tmp_path / "album.json"), "-o", str(tmp_path / "out"))
    assert (tmp_path / "out" / "My Album" / "album.json").exists()
    assert "Export complete" in capsys.readouterr().out


def test_export_says_why_a_file_failed_and_exits_1(monkeypatch, tmp_path, capsys):
    failed = ExportResult(
        ExportFormat.MIDI, tmp_path / "Opener.mid", False, "MIDIUtil library is required [music]"
    )
    monkeypatch.setattr(AlbumExporter, "export_album", lambda *a, **k: {"midi": [failed]})
    with pytest.raises(SystemExit) as exc_info:
        _run(monkeypatch, "export", str(_album_file(tmp_path)))
    assert exc_info.value.code == 1
    out = capsys.readouterr().out
    assert "MIDIUtil library is required [music]" in " ".join(out.split())
    assert "Export complete" not in out


@pytest.mark.parametrize("command", [["export"], ["index", "lyrics", "--path"]])
def test_a_file_that_is_not_an_album_is_an_error_message(monkeypatch, tmp_path, capsys, command):
    path = tmp_path / "bad.json"
    path.write_text('{"songs": 3}')
    with pytest.raises(SystemExit) as exc_info:
        _run(monkeypatch, *command, str(path))
    assert exc_info.value.code == 1
    assert "not a valid album file" in " ".join(capsys.readouterr().out.split())


def test_index_offers_no_source_it_cannot_index(monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run(monkeypatch, "index", "custom")
    assert exc_info.value.code == 2
    assert "invalid choice" in capsys.readouterr().err
