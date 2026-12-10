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


class SpeechRecorder:
    """Pengganti NVDA untuk memeriksa teks yang diucapkan."""

    def __init__(self):
        self.lines = []
        self.interrupts = []

    def speak(self, text, interrupt=False):
        self.lines.append(text)
        self.interrupts.append(interrupt)
        return 0

    @property
    def last(self):
        return self.lines[-1] if self.lines else None


def _attach_speech(player):
    recorder = SpeechRecorder()
    player.speaker = recorder
    player.show()
    player.activateWindow()
    player.playlist_widget.setFocus()
    QTest.qWait(50)
    return recorder


def test_announcements_follow_keyboard_only(player):
    recorder = _attach_speech(player)
    player.volume_slider.setValue(50)
    player.volume_up()  # aksi non-pintasan tidak boleh berbicara
    assert recorder.lines == []
    player.volume_slider.setValue(50)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Up)
    assert recorder.last == 'Volume 55 persen'


def test_volume_and_seek_announcements(player):
    recorder = _attach_speech(player)
    player.volume_slider.setValue(50)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Up)
    assert recorder.last == 'Volume 55 persen'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Down)
    assert recorder.last == 'Volume 50 persen'

    player.set_position(10000)
    QTest.qWait(100)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Right)
    assert recorder.last.startswith('Maju 5 detik, posisi 00:1'), recorder.last
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Left)
    assert recorder.last.startswith('Mundur 5 detik, posisi '), recorder.last


def test_speed_repeat_shuffle_announcements(player):
    recorder = _attach_speech(player)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_S)
    assert recorder.last == 'Lambat, setengah kali'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_D)
    assert recorder.last == 'Kecepatan normal'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_F)
    assert recorder.last == 'Cepat, satu setengah kali'

    QTest.keyClick(player.playlist_widget, Qt.Key.Key_R)
    assert recorder.last == 'Ulangi lagu aktif'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_R)
    assert recorder.last == 'Ulangi lagu mati'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_C)
    assert recorder.last == 'Acak aktif'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_C)
    assert recorder.last == 'Acak nonaktif'


def test_transpose_announcements(player):
    recorder = _attach_speech(player)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_1)
    assert recorder.last == 'Transpose turun 1', recorder.last
    assert player.current_pitch == -1
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_2)
    assert recorder.last == 'Transpose normal'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_3)
    assert recorder.last == 'Transpose naik 1'
    assert player.current_pitch == 1


def test_loop_announcements(player):
    recorder = _attach_speech(player)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_BracketLeft)
    assert recorder.last == 'Titik A loop disetel'
    player.set_position(9000)
    QTest.qWait(100)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_BracketRight)
    assert recorder.last == 'Loop A-B aktif', recorder.last
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Backslash)
    assert recorder.last == 'Loop dibatalkan'


def test_track_boundary_announcements(player):
    recorder = _attach_speech(player)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_G)
    assert recorder.last == 'Tidak ada lagu berikutnya'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_A)
    assert recorder.last == 'Tidak ada lagu sebelumnya'


def test_space_and_help_announcements(player):
    recorder = _attach_speech(player)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Space)
    QTest.qWait(650)
    assert recorder.last == 'Dijeda'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Space)
    QTest.qWait(650)
    assert recorder.last == 'Diputar'

    QTest.keyClick(player.playlist_widget, Qt.Key.Key_H)
    assert recorder.last.startswith('Spasi: mainkan atau jeda.'), recorder.last
    assert 'H: daftar pintasan ini.' in recorder.last


def test_english_announcements(player):
    player.current_language = 'en'
    recorder = _attach_speech(player)
    player.volume_slider.setValue(50)
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_Up)
    assert recorder.last == 'Volume 55 percent'
    QTest.keyClick(player.playlist_widget, Qt.Key.Key_H)
    assert recorder.last.startswith('Space: play or pause.'), recorder.last
    assert 'H: this shortcut list.' in recorder.last


def test_speech_module_is_safe_without_nvda(tmp_path, monkeypatch):
    import speech
    log = tmp_path / 'speech.log'
    monkeypatch.setenv(speech.LOG_ENV, str(log))
    speaker = speech.Speech()
    code = speaker.speak('Uji suara')
    assert code in (0, -1, -2, -3)
    assert 'speak: Uji suara' in log.read_text(encoding='utf-8')


def _silent_wav(path, seconds):
    with wave.open(str(path), 'wb') as w:
        w.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
        w.writeframes(b'\0' * int(44100 * 4 * seconds))


def test_repeat_keeps_looping_after_next_track(player, tmp_path):
    short = tmp_path / 'short.wav'
    _silent_wav(short, 1.2)
    player.playlist_files.append(str(short))
    player.playlist_widget.addItem('short')
    player.toggle_repeat()
    assert player.is_repeat
    player.play_next()
    QTest.qWait(700)
    assert player.current_index == 1
    assert player.is_repeat, 'repeat turned itself off when switching tracks'
    QTest.qWait(1600)
    assert player.current_index == 1, 'repeat did not loop the active track'
    assert player.is_currently_playing()


def test_repeat_setting_survives_restart(player):
    player.toggle_repeat()
    assert player.is_repeat
    second = PCPlayer()
    try:
        assert second.is_repeat is True, 'repeat state was not restored from settings'
        assert 'Repeat: ON' in second.windowTitle(), second.windowTitle()
    finally:
        second.deleteLater()
