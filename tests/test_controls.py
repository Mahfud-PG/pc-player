import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wave
import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings, QTimer, Qt
from PyQt6.QtTest import QTest
from main import PCPlayer

@pytest.fixture(scope='session')
def app():
    return QApplication([])

@pytest.fixture
def player(app, tmp_path, monkeypatch):
    import main
    monkeypatch.setattr(main, 'QSettings', lambda *args: QSettings(str(tmp_path/'settings.ini'), QSettings.Format.IniFormat))
    monkeypatch.setattr(PCPlayer, 'prompt_resume_playback', lambda self: None)
    monkeypatch.setattr(PCPlayer, 'check_for_updates', lambda *a, **k: None)
    p = PCPlayer()
    media = tmp_path/'silence.wav'
    with wave.open(str(media), 'wb') as w:
        w.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
        w.writeframes(b'\0' * 44100 * 4 * 90)
    p.playlist_files = [str(media)]
    p.playlist_widget.addItem('silence')
    p.play_track(0)
    QTest.qWait(650)
    assert p.is_bass_active and p.is_currently_playing()
    yield p
    for timer in p.findChildren(QTimer):
        timer.stop()
    p.bass_engine.stop()
    p.player.stop()
    p.deleteLater()
    app.processEvents()

def test_rapid_seek_finishes_and_space_still_pauses(player):
    for _ in range(12):
        player.forward_5s()
        QTest.qWait(12)
    QTest.qWait(800)
    assert not any(t.isActive() for t in player.findChildren(QTimer) if t is not player.bass_poll_timer), 'orphan fade timer is still running'
    player.toggle_play()
    QTest.qWait(650)
    assert player.is_currently_paused()

@pytest.mark.parametrize('control', ['playlist_widget', 'timeline_slider', 'volume_slider', 'play_btn'])
def test_keyboard_with_child_focus(player, control):
    player.show()
    player.activateWindow()
    widget = getattr(player, control)
    widget.setFocus()
    QTest.qWait(50)
    player.volume_slider.setValue(50)
    QTest.keyClick(widget, Qt.Key.Key_Up)
    assert player.volume_slider.value() == 55
    QTest.keyClick(widget, Qt.Key.Key_Down)
    assert player.volume_slider.value() == 50
    player.set_position(10000)
    QTest.keyClick(widget, Qt.Key.Key_Right)
    QTest.qWait(250)
    assert player.bass_engine.get_position_ms() >= 15000
    QTest.keyClick(widget, Qt.Key.Key_Left)
    QTest.qWait(250)
    assert player.bass_engine.get_position_ms() < 12000
    QTest.keyClick(widget, Qt.Key.Key_Space)
    QTest.qWait(650)
    assert player.is_currently_paused()

def test_play_after_stop_reopens_audio(player):
    player.stop_media()
    QTest.qWait(650)
    player.toggle_play()
    QTest.qWait(650)
    assert player.is_currently_playing(), 'Play cannot restart freed BASS channel'

def test_two_fast_space_presses_resume(player):
    player.toggle_play()
    QTest.qWait(20)
    player.toggle_play()
    QTest.qWait(650)
    assert player.is_currently_playing(), 'second Space was ignored during fade'
