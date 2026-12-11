import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings

import main
from main import looks_like_executable, is_newer, version_tuple
import subprocess


@pytest.fixture
def player(app, tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'QSettings', lambda *args: QSettings(str(tmp_path / 'settings.ini'), QSettings.Format.IniFormat))
    monkeypatch.setattr(main.PCPlayer, 'prompt_resume_playback', lambda self: None)
    monkeypatch.setattr(main.PCPlayer, 'startup_update_check', lambda self: None)
    p = main.PCPlayer()
    yield p
    p.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('remote,local,expected', [
    ('2.1.2', '2.1.1', True),
    ('v2.1.2', '2.1.2', False),
    ('2.2.0', '2.1.9', True),
    ('2.1.10', '2.1.9', True),
    ('2.0.9', '2.1.0', False),
])
def test_is_newer_compares_numeric_parts(remote, local, expected):
    assert is_newer(remote, local) is expected


def test_version_tuple_pads_missing_parts():
    assert version_tuple('v2.1') == (2, 1, 0)
    assert version_tuple('2.1.2') == (2, 1, 2)


def test_looks_like_executable_rejects_non_pe_and_small_files(tmp_path):
    good = tmp_path / 'good.exe'
    good.write_bytes(b'MZ' + b'\0' * 1_000_000)
    assert looks_like_executable(str(good))

    text = tmp_path / 'text.exe'
    text.write_bytes(b'PK' + b'\0' * 1_000_000)
    assert not looks_like_executable(str(text))

    tiny = tmp_path / 'tiny.exe'
    tiny.write_bytes(b'MZ' + b'\0' * 10)
    assert not looks_like_executable(str(tiny))
    assert not looks_like_executable(str(tmp_path / 'missing.exe'))


def test_auto_update_is_on_by_default_and_toggle_persists(player):
    assert player.is_auto_update is True
    player.set_auto_update(False)
    assert player.is_auto_update is False
    assert player.settings.value('auto_update', True, type=bool) is False
    player.set_auto_update(True)
    assert player.settings.value('auto_update', False, type=bool) is True


def test_invalid_download_is_discarded_before_install(player, tmp_path):
    bad = tmp_path / 'PC_Player_Update.exe'
    bad.write_bytes(b'not an exe')
    player.on_update_dl_finished(str(bad))
    assert player.pending_update_path is None
    assert not bad.exists()


def test_valid_download_becomes_pending(player, tmp_path, monkeypatch):
    monkeypatch.setattr(main.QMessageBox, 'information', lambda *args, **kwargs: None)
    good = tmp_path / 'PC_Player_Update.exe'
    good.write_bytes(b'MZ' + b'\0' * 1_000_000)
    player.on_update_dl_finished(str(good))
    assert player.pending_update_path == str(good)


def test_update_script_replaces_target_when_old_process_is_gone(player, tmp_path, monkeypatch):
    target = tmp_path / 'PC Player.exe'
    target.write_bytes(b'MZ' + b'old' * 100)
    new = tmp_path / 'PC_Player_Update.exe'
    new.write_bytes(b'MZ' + b'new' * 100)
    monkeypatch.setattr(player, '_update_target_exe', lambda: str(target))

    script = tmp_path / 'apply.bat'
    script.write_text(player._build_update_script(str(new), relaunch=False, pid=999999), encoding='utf-8')
    subprocess.run(['cmd.exe', '/c', str(script)], timeout=60, check=False)

    assert target.read_bytes() == new.read_bytes()


def test_install_is_skipped_outside_frozen_build(player):
    exe = player.settings.fileName()
    assert not getattr(sys, 'frozen', False)
    player.pending_update_path = str(exe)
    player._install_pending_update(relaunch=True)
    assert player._update_applied is False
