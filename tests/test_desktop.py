"""Drive the actual Qt Quick controls without using the user's desktop."""

import os
from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QMouseEvent
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

from manim_teacher import assets, models, preferences, server, ui, videos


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

    click("nav1")
    QTest.qWait(250)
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
    choose("keep_preview", 1)
    assert ctrl.keepPreview and not ctrl.values["keep_preview"]
    click("save")
    assert not ctrl.dirty and preferences.load()["progress"] is False
    assert not ctrl.keepPreview and preferences.load()["keep_preview"] is False
    click("nav2")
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
    monkeypatch.setattr(models, "catalog", lambda: [
        dict(name="派蒙", version="v2", tones=["说话","平静"]),
        dict(name="新包", version="v2Pro", tones=["旁白"])])
    monkeypatch.setattr(models, "installed", lambda: True)
    click("nav3")
    QTest.qWait(240)
    assert not find(window.contentItem(), "speaker").isEnabled()
    click("expandVoice")
    QTest.qWait(220)
    choose("speaker", 0)
    assert not ctrl.dirty
    choose("tone", 1)
    assert ctrl.values["tone"] == "平静" and ctrl.dirty
    click("save")
    assert preferences.load()["tone"] == "平静"
    choose("tone", 0)
    click("save")
    assert preferences.load()["tone"] == "说话"
    choose("speaker", 1)
    assert ctrl.values["speaker"] == "新包" and ctrl.values["tone"] == "旁白"
    choose("speaker", 0)
    assert not ctrl.dirty and ctrl.values["tone"] == "说话"
    assert find(window.contentItem(), "listen").isEnabled()
    click("nav1")
    click("nav3")
    QTest.qWait(240)
    assert not find(window.contentItem(), "speaker").isEnabled()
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
    nav = find(window.contentItem(), "nav2")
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
    window.resize(454, 330)
    status = {
        "state": "rendering",
        "mode": "silent",
        "stages": ["validating", "reading", "rendering"],
        "cue_count": 8,
        "progress": {"label": "绘制动画", "done": 3, "total": 8},
    }
    monkeypatch.setattr(ui.pipeline, "get_status", lambda job: status)
    ctrl.poll_job()
    ring = find(window.contentItem(), "overallProgress")
    filled = set()
    seen = []

    def watch_until(condition, limit=350):
        for _ in range(limit):
            QTest.qWait(20)
            index = window.property("cursor")
            if not seen or seen[-1] != index:
                seen.append(index)
            if window.property("fill") == 1:
                filled.add(index)
            if condition():
                return
        pytest.fail("Progress animation stalled")

    watch_until(lambda: window.property("cursor") == 2 and window.property("fill") == 3 / 8)
    assert seen == [0, 1, 2] and filled == {0, 1}
    bar = find(window.contentItem(), "progressFill")
    assert bar.x() == 0 and bar.width() == pytest.approx(
        bar.parentItem().width() * 3 / 8, abs=1
    )
    assert window.flags() & Qt.WindowStaysOnTopHint
    rendering = ctrl.status["steps"][2]
    assert ring.property("value") == pytest.approx(
        rendering["start"] + rendering["span"] * 3 / 8
    )
    shine = find(window.contentItem(), "progressShine")
    x = shine.x()
    QTest.qWait(130)
    assert x != shine.x() and shine.parentItem().clip()
    # All four post-production stages finished between two polls.
    status["stages"].extend(["timing", "subtitling", "composing", "publishing"])
    status.update(state="succeeded", progress={})
    ctrl.poll_job()
    assert not ctrl.timer.isActive()
    watch_until(lambda: window.property("ok"))
    assert seen == list(range(7)) and filled == set(seen)
    assert ring.property("value") == 1
    assert not find(window.contentItem(), "progressShine").isVisible()
    watch_until(lambda: ring.property("reveal") == 1)
    assert ring.property("stroke") == 1 and window.isVisible()
    watch_until(lambda: not window.isVisible())
    ctrl.cleanup()


def test_progress_failure(app, monkeypatch):
    status = dict(
        state="failed", stage="voicing", mode="gpt-sovits", stages=["validating", "voicing"]
    )
    monkeypatch.setattr(ui.pipeline, "get_status", lambda job: status)
    ctrl = ui.Controller("0" * 32, os.getpid())
    engine = ui.create_view(ctrl)
    window = engine.rootObjects()[0]
    ctrl.poll_job()
    QTest.qWait(950)
    assert window.property("cursor") == 1 and window.property("failed")
    assert not window.property("ok") and window.property("fill") == 0
    ring = find(window.contentItem(), "overallProgress")
    assert ring.property("value") < 1 and ring.property("stroke") == 0
    window.close()
    QTest.qWait(450)
    assert not window.isVisible()
    ctrl.cleanup()


def test_progress_read_interruption(app, monkeypatch):
    status = dict(
        state="rendering", mode="silent", stages=["validating", "reading", "rendering"]
    )
    monkeypatch.setattr(ui.pipeline, "get_status", lambda job: status)
    ctrl = ui.Controller("0" * 32, os.getpid())
    ctrl.started -= 12
    ctrl.poll_job()

    def interrupted(job):
        raise OSError("Cannot read job")

    monkeypatch.setattr(ui.pipeline, "get_status", interrupted)
    ctrl.poll_job()
    assert ctrl.timer.isActive() and ctrl.status["state"] == "rendering"
    ctrl.started -= 9
    ctrl.poll_job()
    assert not ctrl.timer.isActive() and ctrl.status["state"] == "failed"
    assert ctrl.status["current"] == 2 and len(ctrl.status["steps"]) == 3
    ctrl.cleanup()


def test_video_titles(tmp_path, monkeypatch):
    monkeypatch.setattr(ui.pipeline, "ROOT", tmp_path)
    base = tmp_path / "examples"
    lesson = base / "lessons" / "first_hop"
    lesson.mkdir(parents=True)
    ui.pipeline.write(base / "config.json", dict(
        projects_root="lessons", output_root="../output"
    ))
    job = "a" * 32
    folder = tmp_path / "output" / "first_hop" / "preview" / job
    folder.mkdir(parents=True)
    (folder / "final.mp4").touch()
    data = dict(job_id=job, state="succeeded", project="first_hop", quality="preview")
    ui.pipeline.write(folder / "manifest.json", data)
    assert videos.catalog()[0]["title"] == "first_hop"
    script = lesson / "narration.json"
    ui.pipeline.write(script, dict(title="  跨网段通信的第一跳  "))
    row, = videos.catalog()
    assert row["title"] == "跨网段通信的第一跳"
    assert row["project"] == "first_hop" and videos.locate(row) == folder
    ui.pipeline.write(folder / "manifest.json", dict(data, title="原课程名"))
    ui.pipeline.write(script, dict(title="新课程名"))
    assert videos.catalog()[0]["title"] == "新课程名"
    for invalid in ('{"title":42}', '{"title":"  "}', '{'):
        script.write_text(invalid, encoding="utf8")
        assert videos.catalog()[0]["title"] == "原课程名"


def test_video_library(app, tmp_path, monkeypatch):
    monkeypatch.setattr(preferences, "FILE", tmp_path / "prefs.json")
    root = tmp_path / "output"
    monkeypatch.setattr(videos, "root", lambda: root)
    dest = root / "lesson" / "preview"
    latest = dest / "latest.json"
    old, new = "a" * 32, "b" * 32
    for job in (old, new):
        path = dest / job
        path.mkdir(parents=True)
        (path / "final.mp4").write_bytes(b"fixture")
        data = dict(project="lesson", title="勾股定理", quality="preview", state="succeeded", job_id=job)
        ui.pipeline.write(path / "manifest.json", data)
        ui.pipeline.write(latest, data)

    ctrl = ui.Controller()
    engine = ui.create_view(ctrl)
    window = engine.rootObjects()[0]
    QTest.qWait(280)
    assert len(ctrl.movies) == 2
    assert find(window.contentItem(), "videoTitle_" + new).property("text") == "勾股定理"

    def click(name):
        item = find(window.contentItem(), name)
        point = item.mapToScene(QPointF(item.width()/2, item.height()/2))
        QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, point.toPoint())
        QTest.qWait(130)

    monkeypatch.setattr(videos, "recycle", lambda path: path.rename(tmp_path / path.name))
    actions = []
    monkeypatch.setattr(ctrl, "run", actions.append)
    click("videoFilter")
    click("videoFilter_2")
    assert find(window.contentItem(), "produce_" + new) is None
    click("videoFilter")
    click("videoFilter_1")
    click("produce_" + new)
    QTest.qWait(180)
    title = find(window.contentItem(), "finalTitle")
    date = find(window.contentItem(), "previewDate")
    assert title.property("text") == "勾股定理"
    assert date.y() >= title.y() + title.height() and not date.property("truncated")
    assert "保留" in find(window.contentItem(), "previewPolicy").property("text")
    click("cancelFinal")
    assert not actions
    ctrl.choose("keep_preview", False)
    ctrl.save()
    long_title = "ARP 如何找到下一跳的 MAC 地址" + "以及路由器如何继续转发数据包"
    ui.pipeline.write(dest / new / "manifest.json", dict(data, title=long_title))
    ctrl.refreshVideos()
    QTest.qWait(80)
    click("produce_" + new)
    QTest.qWait(180)
    assert title.property("lineCount") >= 2 and not title.property("truncated")
    assert date.y() >= title.y() + title.height() and not date.property("truncated")
    assert "回收站" in find(window.contentItem(), "previewPolicy").property("text")
    click("startFinal")
    assert actions == ["final-" + new]
    assert not find(window.contentItem(), "select_" + new).isVisible()
    click("manageVideos")
    assert not find(window.contentItem(), "deleteVideos").isEnabled()
    click("selectAllVideos")
    assert find(window.contentItem(), "select_" + old).property("checked")
    click("manageVideos")
    click("manageVideos")
    assert not find(window.contentItem(), "select_" + old).property("checked")
    click("selectAllVideos")
    click("select_" + old)
    click("deleteVideos")
    click("cancelDelete")
    assert (dest / new).exists()
    click("deleteVideos")
    assert (dest / new).exists()
    click("confirmDelete")
    assert not (dest / new).exists()
    assert ui.pipeline.read(latest)["job_id"] == old
    assert len(ctrl.movies) == 1
    row = ctrl.movies[0]
    guard = dest / ".busy"
    guard.mkdir()
    with pytest.raises(ValueError):
        videos.remove(row)
    guard.rmdir()
    extra = dest / old / "notes.txt"
    extra.write_text("keep")
    with pytest.raises(ValueError):
        videos.remove(row)
    extra.rename(tmp_path / extra.name)

    def occupied(path):
        raise PermissionError("busy")

    with monkeypatch.context() as patch:
        patch.setattr(videos, "recycle", occupied)
        with pytest.raises(PermissionError):
            videos.remove(row)
        assert ui.pipeline.read(latest)["job_id"] == old
    for job in ("c" * 32, "d" * 32):
        path = dest / job
        path.mkdir()
        (path / "final.mp4").touch()
        ui.pipeline.write(path / "manifest.json", dict(data, job_id=job))
    (path / "notes.txt").write_text("keep")
    ctrl.refreshVideos()
    QTest.qWait(100)
    click("manageVideos")
    click("selectAllVideos")
    click("videoFilter")
    click("videoFilter_0")
    assert not find(window.contentItem(), "deleteVideos").isEnabled()
    click("selectAllVideos")
    click("deleteVideos")
    click("confirmDelete")
    assert [r["job"] for r in ctrl.movies] == [job]
    assert (path / "notes.txt").exists()
    assert ui.pipeline.read(latest)["job_id"] == job
    monkeypatch.setattr(ctrl, "scan", lambda: None)
    click("nav4")
    QTest.qWait(250)
    click("clearCache")
    click("confirmClear")
    assert actions[-1] == "clear-cache"
    window.close()
    ctrl.cleanup()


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


def test_cache_scope(tmp_path):
    base = tmp_path / "examples"
    base.mkdir()
    ui.pipeline.write(base / "config.json", {"output_root": "../output"})
    cache = tmp_path / "cache"
    for key in ("voice", "python", "kokoro"):
        (cache / key).mkdir(parents=True)
        (cache / key / "keep").write_bytes(b"keep")
    wav = cache / "voice" / ("b" * 64 + ".wav")
    wav.write_bytes(b"test")
    guard = tmp_path / "output/ip/preview/.busy"
    guard.mkdir(parents=True)
    with pytest.raises(ValueError):
        assets.clean_cache(tmp_path)
    assert wav.exists()
    guard.rmdir()
    assets.clean_cache(tmp_path)
    assert not wav.exists() and len(list(cache.glob("*/keep"))) == 3


def test_final_worker_policy(app, tmp_path, monkeypatch):
    monkeypatch.setattr(preferences, "FILE", tmp_path / "prefs.json")
    ui.pipeline.write(preferences.FILE, {"voice": "off"})
    monkeypatch.setattr(ui.pipeline, "JOBS", tmp_path / "jobs")
    process = Mock(stdin=None, returncode=0)
    spawn = Mock(return_value=process)
    monkeypatch.setattr(ui, "spawn", spawn)
    ctrl = ui.Controller()
    monkeypatch.setattr(ctrl, "scan", Mock())
    refresh = Mock()
    monkeypatch.setattr(ctrl, "refreshVideos", refresh)
    messages = []
    ctrl.message.connect(messages.append)
    job = "a" * 32
    ctrl.movies = [dict(job=job, quality="preview")]
    ctrl.choose("keep_preview", False)
    ctrl.video(job, "produce")
    assert spawn.call_args.args == ("manim_teacher.videos", [job])
    ctrl.poll()
    assert ctrl.save()
    ctrl.video(job, "produce")
    assert spawn.call_args.args == ("manim_teacher.videos", [job, "--delete-preview"])
    process.returncode = videos.CLEANUP_FAILED
    ctrl.poll()
    assert refresh.call_count == 2 and "成品已保存，预览未完全清理" in messages[-1]
    ctrl.cleanup()


def test_produce(tmp_path, monkeypatch):
    monkeypatch.setattr(videos, "root", lambda: tmp_path)
    job = "a" * 32
    source = tmp_path / "topic/preview" / job
    source.mkdir(parents=True)
    (source / "final.mp4").touch()
    ui.pipeline.write(source / "manifest.json", dict(
        job_id=job, project="topic", quality="preview", state="succeeded",
        mode="gpt-sovits", speaker="派蒙", tone="平静", burn_in=True))
    monkeypatch.setattr(ui.pipeline, "build_video", lambda project, **opts: opts)
    assert videos.produce(job) == dict(quality="final", voice=True, engine="gpt-sovits", tone="平静",
        mock=False, speaker="派蒙", burn=True, show_progress=True, preview_job=job)
    dest = tmp_path / "topic/final" / ("b" * 32)
    dest.mkdir(parents=True)
    (dest / "final.mp4").touch()
    ui.pipeline.write(dest / "manifest.json", dict(job_id=dest.name, project="topic",
        quality="final", state="succeeded", preview_job=job))
    assert sorted(r["quality"] for r in videos.catalog()) == ["final", "preview"]
    assert videos.produce(job)["preview_job"] == job


@pytest.mark.parametrize("case", ["keep", "delete", "failed", "occupied", "mismatch", "extra"])
def test_final_preview_policy(tmp_path, monkeypatch, case):
    root = tmp_path / "output"
    monkeypatch.setattr(videos, "root", lambda: root)
    monkeypatch.setattr(ui.pipeline, "JOBS", tmp_path / "jobs")
    job, other, final = "a" * 32, "b" * 32, "c" * 32
    previews = root / "topic/preview"
    latest = previews / "latest.json"
    for key in (other, job):
        src = previews / key
        src.mkdir(parents=True)
        (src / "final.mp4").touch()
        data = dict(job_id=key, project="topic", quality="preview", state="succeeded",
                    mode="kokoro", burn_in=False)
        ui.pipeline.write(src / "manifest.json", data)
        ui.pipeline.write(latest, data)
    work = ui.pipeline.JOBS / job
    media = work / "media"
    partial = media / "videos/scene/480p15/partial_movie_files/Demo"
    partial.mkdir(parents=True)
    (partial / "uncached_00001.mp4").touch()
    ui.pipeline.write(work / "status.json", data)
    ui.pipeline.write(work / "plan.json", {"plan": {"intro": {"audio": "0.wav"}}})
    for name in ("0.wav", "0.f32", "notes.txt"):
        (work / name).touch()
    if case == "extra":
        (media / "custom.txt").touch()
    dest = root / "topic/final" / final

    def build(project, **opts):
        assert src.exists() and opts["preview_job"] == job
        if case == "failed":
            return dict(state="failed")
        dest.mkdir(parents=True)
        (dest / "final.mp4").write_bytes(b"video")
        result = dict(job_id=final, project=project, quality="final", state="succeeded",
                      preview_job=other if case == "mismatch" else job)
        ui.pipeline.write(dest / "manifest.json", result)
        return result

    def recycle(path):
        if case == "occupied":
            raise PermissionError("busy")
        path.rename(tmp_path / path.name)

    monkeypatch.setattr(ui.pipeline, "build_video", build)
    monkeypatch.setattr(videos, "recycle", recycle)
    result = videos.produce(job, delete_preview=case != "keep")
    assert ("preview_cleanup_error" in result) == (case in ("occupied", "mismatch", "extra"))
    assert (dest / "final.mp4").exists() == (case != "failed")
    assert (previews / other).is_dir() and (work / "status.json").exists()
    assert (work / "notes.txt").exists()
    assert ui.pipeline.read(latest)["job_id"] == (other if case == "delete" else job)
    for path in (src, media, work / "0.wav", work / "0.f32"):
        assert path.exists() == (case != "delete")
    assert {r["job"] for r in videos.catalog()} == (
        {other, job} if case == "failed" else {final, other} if case == "delete"
        else {final, other, job}
    )
