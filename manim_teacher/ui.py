"""Qt Quick settings and progress windows. UI never runs on the MCP stdio thread."""

import json
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QBuffer,
    QIODevice,
    QObject,
    Qt,
    QTimer,
    QUrl,
    Signal,
    Slot,
    qVersion,
)
from PySide6.QtGui import QDesktopServices, QFont, QGuiApplication, QIcon, QImage
from PySide6.QtQml import QQmlApplicationEngine

from . import assets, models, pipeline, progress, videos
from . import preferences as pref
from .preview import TEXT

VIEWS = Path(__file__).with_name("views")


parent_alive = progress.alive


def spawn(module, args, stdin=subprocess.DEVNULL, **streams):
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        exe = exe.with_name("python.exe")
    return subprocess.Popen(
        [str(exe), "-m", module, *args],
        cwd=pref.ROOT,
        stdin=stdin,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        **streams,
    )


class Controller(QObject):
    changed = Signal()
    message = Signal(str)
    videosChanged = Signal()
    diskChanged = Signal()
    jobChanged = Signal()
    packsChanged = Signal()
    transferChanged = Signal()
    catalogReady = Signal("QVariantList")

    def __init__(self, job=None, parent_pid=None):
        super().__init__()
        self.saved = pref.load() if not job else {}
        self.draft = self.saved.copy()
        self.process = self.scanner = None
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.transfer = None
        self.voice_import = None
        self.voice_packs = []
        self.work = ""
        self.disks = []
        self.movies = []
        self.pending_removals = []
        self.removed_count = 0
        self.remove_errors = []
        self.job = job
        self.pid = parent_pid
        self.started = time.monotonic()
        self.status = {}
        self.last_job = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(120 if job else 220)

    @Property("QVariantMap", notify=changed)
    def values(self):
        return self.draft

    @Property(bool, notify=changed)
    def keepPreview(self):
        # The confirmation and the worker both use the saved choice, never a draft.
        return self.saved.get("keep_preview", True)

    @Property(bool, notify=changed)
    def dirty(self):
        return self.saved != self.draft

    @Property(str, notify=changed)
    def busy(self):
        return self.work

    @Property("QVariantList", notify=packsChanged)
    def packs(self):
        return assets.packages()

    @Property(int, constant=True)
    def baseSize(self):
        return assets.base_size()

    @Property(bool, notify=transferChanged)
    def transferring(self):
        return self.transfer is not None

    @Slot(str)
    def fetchPack(self, key):
        if self.transfer is not None:
            return
        self.transfer = (
            self.executor.submit(assets.change_pack, key, True)
            if key
            else self.executor.submit(assets.available)
        )
        self.transferChanged.emit()

    def finish_transfer(self):
        future, self.transfer = self.transfer, None
        self.transferChanged.emit()
        try:
            result = future.result()
            self.packsChanged.emit()
            if result is None:
                self.message.emit("资源已安装")
            elif result:
                self.catalogReady.emit(result)
            else:
                self.message.emit("当前目录中的资源已全部安装")
        except FileExistsError:
            self.message.emit("本地已存在同名文件，未覆盖")
        except (OSError, ValueError, HTTPException) as exc:
            self.message.emit(f"下载失败 · {exc}")

    @Property(str, constant=True)
    def sentence(self):
        return TEXT

    @Property(str, constant=True)
    def grain(self):
        rng = random.Random(41)
        data = rng.randbytes(128 * 128)
        tile = QImage(data, 128, 128, QImage.Format.Format_Grayscale8)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        tile.save(buf, "PNG")
        return "data:image/png;base64," + bytes(buf.data().toBase64()).decode()

    @Property(str, constant=True)
    def qtVersion(self):
        return qVersion()

    @Property(bool, notify=changed)
    def downloaded(self):
        return models.installed()

    @Property("QVariantList", notify=changed)
    def voicePacks(self):
        return self.voice_packs

    @Slot()
    def refreshVoices(self):
        self.voice_packs = models.catalog()
        self.changed.emit()

    @Slot(QUrl)
    def importVoice(self, url):
        if self.work or not url.isLocalFile():
            return
        self.work = "import"
        self.voice_import = self.executor.submit(models.import_folder, Path(url.toLocalFile()))
        self.changed.emit()

    def finish_import(self):
        future, self.voice_import = self.voice_import, None
        self.work = ""
        self.refreshVoices()
        try:
            name = future.result()
            self.choose("speaker", name)
            self.message.emit(f"已导入 {name}，保存设置后用于制作")
        except (ValueError, OSError) as exc:
            self.message.emit(f"导入失败 · {exc}")

    @Property("QVariantList", notify=diskChanged)
    def space(self):
        return self.disks

    @Property("QVariantMap", notify=jobChanged)
    def task(self):
        return self.status

    @Slot(str, "QVariant")
    def choose(self, key, value):
        if self.draft.get(key) == value:
            return
        changes = {key: value}
        if key == "speaker":
            pack = next((p for p in self.voice_packs if p["name"] == value), None)
            if not pack or not pack["tones"]:
                return
            changes["tone"] = pack["tones"][0]
        self.draft = pref.checked({**self.draft, **changes})
        self.changed.emit()

    @Slot()
    def reset(self):
        self.draft = pref.DEFAULTS.copy()
        self.changed.emit()

    @Slot(result=bool)
    def save(self):
        if not self.dirty:
            return True
        try:
            pref.save(self.draft)
        except OSError as exc:
            self.message.emit(f"保存失败   {exc}")
            return False
        self.saved = self.draft.copy()
        self.changed.emit()
        self.message.emit("偏好已保存，下次制作生效")
        return True

    @Slot(str, str)
    def resource(self, key, action):
        try:
            if key == "base":
                path = assets.BASE
            elif key == "model":
                path = models.ROOT
                path.mkdir(parents=True, exist_ok=True)
            elif key == "root":
                path = pref.ROOT
            else:
                item = next((p for p in assets.packages() if p["key"] == key), None)
                if not item:
                    self.packsChanged.emit()
                    raise ValueError("资源已不在本地")
                path = Path(item["path"])
            if action == "copy":
                QGuiApplication.clipboard().setText(str(path))
                self.message.emit("已复制路径")
            elif action == "open":
                if not QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(path if path.is_dir() else path.parent))
                ):
                    self.message.emit("无法打开目录")
            elif action == "remove":
                assets.change_pack(key, False)
                self.packsChanged.emit()
                self.message.emit("已卸载本地资源")
        except (OSError, ValueError) as exc:
            self.message.emit(str(exc))

    @Property("QVariantList", notify=videosChanged)
    def moviesList(self):
        return self.movies

    @Slot()
    def refreshVideos(self):
        try:
            self.movies = videos.catalog()
            self.videosChanged.emit()
        except (OSError, ValueError, KeyError) as exc:
            self.message.emit(f"无法读取成片目录 · {exc}")

    @Slot(str, str)
    def video(self, job, action):
        try:
            row = next((r for r in self.movies if r["job"] == job), None)
            if not row:
                raise ValueError("该版本已不存在")
            if action == "produce" and row["quality"] == "preview":
                self.run("final-" + job)
            elif action in ("play", "folder"):
                path = videos.locate(row)
                if action == "play":
                    path /= "final.mp4"
                if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                    self.message.emit("无法打开，请检查默认应用")
        except (OSError, ValueError) as exc:
            self.message.emit(str(exc))
            self.refreshVideos()

    @Slot("QVariantList")
    def removeVideos(self, jobs):
        if self.work or not jobs:
            return
        by_id = {row["job"]: row for row in self.movies}
        keys = list(dict.fromkeys(jobs))
        if any(job not in by_id for job in keys):
            self.message.emit("列表已变化，请重新选择")
            self.refreshVideos()
            return
        self.pending_removals = [by_id[job] for job in reversed(keys)]
        self.removed_count = 0
        self.remove_errors = []
        self.work = "remove-videos"
        self.changed.emit()
        QTimer.singleShot(0, self.remove_next)

    def remove_next(self):
        row = self.pending_removals.pop()
        try:
            videos.remove(row)
            self.removed_count += 1
        except (ValueError, OSError) as exc:
            self.remove_errors.append(str(exc))
        if self.pending_removals:
            QTimer.singleShot(0, self.remove_next)
            return
        self.work = ""
        self.changed.emit()
        self.refreshVideos()
        note = f"已移入回收站 {self.removed_count} 项"
        if self.remove_errors:
            note += f"，{len(self.remove_errors)} 项未删除 · {self.remove_errors[0]}"
        self.message.emit(note)

    @Slot()
    def scan(self):
        if self.scanner is None:
            try:
                self.scanner = spawn(
                    "manim_teacher.assets",
                    [],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
            except OSError as exc:
                self.message.emit(str(exc))

    @Slot(str)
    def run(self, key):
        if self.work in ("remove-videos", "import"):
            return
        if self.process:
            if key == self.work and key == "preview":
                self.process.stdin.close()
                self.work = "stopping"
                self.changed.emit()
            return
        if key == "preview":
            module, args = "manim_teacher.preview", [self.draft["speaker"], self.draft["tone"], "--controlled"]
        elif key.startswith("final-"):
            module, args = "manim_teacher.videos", [key[6:]]
            if not self.keepPreview:
                args.append("--delete-preview")
        elif key == "clear-cache":
            module, args = "manim_teacher.assets", ["--clean"]
        else:
            return
        try:
            pipeline.JOBS.mkdir(exist_ok=True)
            with (pipeline.JOBS / "settings.log").open("wb") as f:
                self.process = spawn(
                    module,
                    args,
                    stdin=subprocess.PIPE
                    if key == "preview"
                    else subprocess.DEVNULL,
                    stdout=f,
                    stderr=f,
                )
            self.work = key
            self.changed.emit()
        except OSError as exc:
            self.message.emit(str(exc))

    def poll(self):
        if self.job:
            self.poll_job()
            return
        if self.voice_import is not None and self.voice_import.done():
            self.finish_import()
        if self.transfer is not None and self.transfer.done():
            self.finish_transfer()
        if self.scanner and self.scanner.poll() is not None:
            try:
                table = json.loads(self.scanner.communicate()[0])
                self.disks = [{"name": k, "size": v} for k, v in table.items()]
                self.diskChanged.emit()
            except ValueError:
                self.message.emit("统计失败，请刷新")
            self.scanner = None
        if self.process and self.process.poll() is not None:
            if self.process.stdin:
                self.process.stdin.close()
            if self.work.startswith("final-") and self.process.returncode == videos.CLEANUP_FAILED:
                self.message.emit("成品已保存，预览未完全清理。详情见 jobs/settings.log")
                self.refreshVideos()
            elif self.process.returncode and self.work != "stopping":
                self.message.emit("操作失败，请检查 jobs/settings.log")
            elif self.work.startswith("final-"):
                self.message.emit("成品已保存 · 1080p 60 帧")
                self.refreshVideos()
            elif self.work == "clear-cache":
                self.message.emit("已清除安装与配音缓存")
            if self.work == "clear-cache" or self.work.startswith("final-"):
                self.scan()
            self.work = ""
            self.process = None
            self.changed.emit()

    def poll_job(self):
        elapsed = int(time.monotonic() - self.started)
        try:
            data = pipeline.get_status(self.job)
            self.last_job = data
        except (OSError, json.JSONDecodeError):
            # A temporary read failure should not discard the drum's current row.
            if elapsed - self.status.get("elapsed", 0) < 8:
                return
            data = dict(self.last_job, state="failed", stage=self.last_job.get("state"))
        if data["state"] not in ("succeeded", "failed") and not parent_alive(self.pid):
            data = dict(data, state="failed")
        state = data["state"]
        info = data.get("progress", {})
        steps, current = progress.window_steps(data)
        self.status = {
            "state": state,
            "project": data.get("project", ""),
            "title": pipeline.lesson_title(data),
            "elapsed": elapsed,
            "steps": steps,
            "current": current,
            "cues": data.get("cue_count", 0),
            "done": info.get("done") or 0,
            "total": info.get("total") or 0,
        }
        self.jobChanged.emit()
        if state in ("succeeded", "failed"):
            self.timer.stop()

    def cleanup(self):
        self.executor.shutdown(wait=False, cancel_futures=True)
        if self.process and self.work == "preview":
            self.process.stdin.close()
        if self.scanner and self.scanner.poll() is None:
            self.scanner.kill()


def create_view(ctrl):
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"backend": ctrl})
    engine.load(
        QUrl.fromLocalFile(
            str(VIEWS / ("Progress.qml" if ctrl.job else "Settings.qml"))
        )
    )
    if not engine.rootObjects():
        raise RuntimeError("Failed to create ManimTeacher window")
    return engine


def main(job=None, parent=None):
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QGuiApplication(["ManimTeacher"])
    app.setApplicationName("ManimTeacher")
    app.setWindowIcon(QIcon(str(VIEWS / "mark.svg")))
    app.setFont(QFont("Microsoft YaHei"))
    ctrl = Controller(job, parent)
    if job:
        ctrl.poll_job()
    engine = create_view(ctrl)
    app.aboutToQuit.connect(ctrl.cleanup)
    app.exec()
    del engine


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(sys.argv[1], int(sys.argv[2]))
    else:
        main()
