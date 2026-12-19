"""Drive the actual Qt Quick controls without using the user's desktop."""

import os
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QMouseEvent
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

from manim_teacher import assets, models, preferences, server, ui


@pytest.fixture(scope="module")
def app():
    # Set Qt's platform before creating the first window, not for other test processes.
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("QT_QPA_PLATFORM", "offscreen")
        patch.setenv("QT_QUICK_BACKEND", "software")
        patch.setenv("QT_SCALE_FACTOR", "1.5")
        yield QGuiApplication.instance() or QGuiApplication([])


def find(parent, name):
    if parent.objectName() == name:
        return parent
    for child in parent.childItems():
        match = find(child, name)
        if match is not None:
            return match


@pytest.fixture
def catalog(monkeypatch):
    def fetch(name, limit):
        return (assets.ROOT / "resources/catalog" / name).read_bytes()

    monkeypatch.setattr(assets, "fetch", fetch)


def test_settings(app, tmp_path, monkeypatch, catalog):
    monkeypatch.setattr(preferences, "FILE", tmp_path / "prefs.json")
    monkeypatch.setattr(assets, "INSTALLED", tmp_path / "installed")
    ctrl = ui.Controller()
    engine = ui.create_view(ctrl)
    window = engine.rootObjects()[0]
    assert isinstance(window, QQuickWindow)
    window.resize(1130, 764)
    QTest.qWait(250)

    def click(name, button=Qt.LeftButton):
        item = find(window.contentItem(), name)
        pos = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        QTest.mouseClick(window, button, Qt.NoModifier, pos.toPoint())
        app.processEvents()

    save = find(window.contentItem(), "save")
    assert window.grabWindow().width() >= window.width() * 1.5

    def choose(name, index):
        click(name)
        QTest.qWait(130)
        click(f"{name}_{index}")
        QTest.qWait(60)

    def wait_download():
        for _ in range(50):
            if not ctrl.transferring:
                return
            QTest.qWait(50)
        pytest.fail("resource operation did not complete")

    choose("teaching", 0)
    assert not ctrl.dirty and not save.isEnabled()
    choose("teaching", 1)
    assert ctrl.dirty and save.isEnabled()
    choose("teaching", 0)
    assert not ctrl.dirty and not preferences.FILE.exists()
    choose("voice", 1)
    ctrl.reset()
    app.processEvents()
    assert (
        not ctrl.dirty
        and find(window.contentItem(), "voice").property("currentIndex") == 0
    )
    choose("progress", 1)
    click("save")
    assert not ctrl.dirty and preferences.load()["progress"] is False
    click("nav1")
    QTest.qWait(240)
    assert find(window.contentItem(), "pack_geometry") is None
    window.resize(842, 700)
    QTest.qWait(100)
    click("fetchResources")
    wait_download()
    QTest.qWait(100)
    click("download_geometry")
    wait_download()
    assert [item["key"] for item in server.list_resources()["assets"]] == ["geometry"]
    assert find(window.contentItem(), "pack_curves") is None
    QTest.qWait(100)
    click("pack_geometry", Qt.RightButton)
    QTest.qWait(150)
    click("uninstall")
    QTest.qWait(100)
    click("confirmUninstall")
    QTest.qWait(100)
    assert not ctrl.packs and not server.list_resources()["assets"]
    click("nav2")
    QTest.qWait(240)
    click("expandVoice")
    QTest.qWait(220)
    assert not find(window.contentItem(), "speaker").isEnabled()
    click("expandVoice")
    QTest.qWait(220)
    choose("speaker", 0)
    assert not ctrl.dirty
    choose("speaker", 1)
    assert ctrl.dirty
    choose("speaker", 0)
    assert not ctrl.dirty
    window.close()
    ctrl.cleanup()


def test_resource_rows_remain_clear_on_hover(app, tmp_path, monkeypatch, catalog):
    monkeypatch.setattr(assets, "INSTALLED", tmp_path / "installed")
    monkeypatch.setattr(preferences, "FILE", tmp_path / "prefs.json")
    for key in ("network", "curves"):
        assets.change_pack(key, True)
    ctrl = ui.Controller()
    engine = ui.create_view(ctrl)
    window = engine.rootObjects()[0]
    window.resize(1130, 764)
    nav = find(window.contentItem(), "nav1")
    QTest.mouseClick(
        window, Qt.LeftButton, Qt.NoModifier, nav.mapToScene(QPointF(40, 20)).toPoint()
    )
    QTest.qWait(300)
    rows = [find(window.contentItem(), "pack_" + k) for k in ("network", "curves")]
    points = [r.mapToScene(QPointF(r.width() / 2, 10)).toPoint() for r in rows]

    def backgrounds():
        frame = window.grabWindow()
        return [
            frame.pixelColor((QPointF(p) * window.devicePixelRatio()).toPoint())
            for p in points
        ]

    original = backgrounds()
    for point in points:
        event = QMouseEvent(
            QEvent.MouseMove,
            QPointF(point),
            QPointF(window.mapToGlobal(point)),
            Qt.NoButton,
            Qt.NoButton,
            Qt.NoModifier,
        )
        app.sendEvent(window, event)
        for delay in (55, 110):
            QTest.qWait(delay)
            assert backgrounds() == original
    window.close()
    ctrl.cleanup()


def test_progress(app, monkeypatch):
    ctrl = ui.Controller("0" * 32, os.getpid())
    ctrl.timer.stop()
    engine = ui.create_view(ctrl)
    window = engine.rootObjects()[0]
    window.resize(490, 300)
    QTest.qWait(180)
    status = {
        "state": "rendering",
        "progress": {"label": "绘制动画", "done": 3, "total": 8},
    }
    monkeypatch.setattr(ui.pipeline, "get_status", lambda job: status)
    ctrl.poll_job()
    QTest.qWait(300)
    bar = find(window.contentItem(), "progressFill")
    assert bar.x() == 0 and bar.width() == pytest.approx(
        bar.parentItem().width() * 3 / 8, abs=1
    )
    window.close()


def test_assets(tmp_path, monkeypatch, catalog):
    monkeypatch.setattr(assets, "INSTALLED", tmp_path / "resources" / "installed")
    assets.change_pack("network", True)
    item = server.list_resources()["assets"][0]
    path = Path(item["path"])
    assert assets.usage(tmp_path)["资源包"] == path.stat().st_size
    assets.change_pack("network", False)
    assert not path.exists()
    assets.change_pack("network", True)
    path.write_bytes(b"custom")
    with pytest.raises(ValueError):
        assets.change_pack("network", False)
    assert path.read_bytes() == b"custom"
    with pytest.raises(ValueError):
        assets.change_pack("../other", True)


def test_invalid_download(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "INSTALLED", tmp_path / "installed")
    monkeypatch.setattr(assets, "fetch", lambda name, limit: b"{}")
    with pytest.raises(ValueError):
        assets.available()
    with pytest.raises(ValueError):
        assets.change_pack("network", True)
    assert not assets.packages() and not assets.INSTALLED.exists()


def test_shared_model_removal(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "ROOT", tmp_path)
    (tmp_path / "model.onnx").write_bytes(b"model")
    (tmp_path / "extra.txt").write_bytes(b"keep")
    voice = tmp_path / "voice.bin"
    voice.write_bytes(b"sample")
    monkeypatch.setattr(
        models,
        "FILES",
        {name: models.digest(tmp_path / name) for name in ("model.onnx", "voice.bin")},
    )
    voice.write_bytes(b"changed")
    with pytest.raises(ValueError):
        models.remove()
    assert (tmp_path / "model.onnx").exists()
    voice.write_bytes(b"sample")
    models.remove()
    assert [file.name for file in tmp_path.iterdir()] == ["extra.txt"]
