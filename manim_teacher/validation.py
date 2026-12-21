"""Inspect lesson source as data. Never import a lesson or run its construct method."""

import ast
import builtins
import subprocess
import sys
import symtable
import tokenize
from functools import lru_cache
from math import ceil

from . import subtitles, timing


def literal(call, keyword="name"):
    arg = call.args[0] if call.args else next(
        (kw.value for kw in call.keywords if kw.arg == keyword), None
    )
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value
    return None


def method(node, names):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in names)


@lru_cache(maxsize=1)
def manim_names():
    # Keep Manim imports and their console configuration away from MCP stdio.
    try:
        names = subprocess.check_output(
            [sys.executable, "-I", "-c", "import manim; print(' '.join(vars(manim)))"],
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
            encoding="utf8", errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return set(names.split())


def unresolved(tree, source):
    """Advisory only. Resolve wildcard imports from the installed Manim, never user modules."""
    known = set(vars(builtins)) | {"__file__", "__name__", "__package__", "__annotations__"}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            if node.module != "manim" or node.level:
                return []
            names = manim_names()
            if names is None:
                return []
            known.update(names)
    table = symtable.symtable(source, "scene.py", "exec")
    known.update(s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported())

    def check(scope):
        for sym in scope.get_symbols():
            if sym.is_global() and sym.is_referenced() and sym.get_name() not in known:
                yield sym.get_name()
        for sub in scope.get_children():
            yield from check(sub)

    missing = set(check(table))
    lines = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in missing:
            lines[node.id] = min(lines.get(node.id, node.lineno), node.lineno)
    return [f"scene.py:{line} 可能未定义名称 {name}" for name, line in sorted(lines.items())]


def inspect_scene(path, scene, plan, *, lint=False):
    with tokenize.open(path) as stream:
        source = stream.read()
    compile(source, str(path), "exec")
    tree = ast.parse(source, str(path))
    warnings = unresolved(tree, source) if lint else []
    cls = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == scene), None)
    if not cls:
        return warnings + [f"未找到静态类定义 {scene}，请检查场景名或动态生成方式"]
    seen = set()
    dynamic = False
    image_names = {
        target.id for stmt in ast.walk(cls) if isinstance(stmt, ast.Assign)
        and isinstance(stmt.value, ast.Call) and isinstance(stmt.value.func, ast.Name)
        and stmt.value.func.id == "ImageMobject"
        for target in stmt.targets if isinstance(target, ast.Name)
    }
    for node in ast.walk(cls):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "VGroup" and any(
                (isinstance(a, ast.Call) and isinstance(a.func, ast.Name)
                 and a.func.id == "ImageMobject") or (isinstance(a, ast.Name) and a.id in image_names)
                for a in node.args
            ):
                warnings.append(f"scene.py:{node.lineno} 位图和矢量混排请用 Group")
            if node.func.id in ("Tex", "MathTex") and any(
                isinstance(a, ast.Constant) and isinstance(a.value, str)
                and any(ch in a.value for ch in "\t\r\f\b") for a in node.args
            ):
                warnings.append(f"scene.py:{node.lineno} 公式含控制字符，检查 raw 字符串")
        if not isinstance(node, ast.With):
            continue
        for item in node.items:
            call = item.context_expr
            if not method(call, {"narrate"}) or not isinstance(call.func.value, ast.Name) or call.func.value.id != "self":
                continue
            key = literal(call, "key")
            if key is None:
                dynamic = True
                continue
            if key not in plan or key in seen:
                warnings.append(f"scene.py:{call.lineno} 缺失或重复的讲稿段 {key}")
                continue
            seen.add(key)
            if not isinstance(item.optional_vars, ast.Name):
                continue
            for action in ast.walk(node):
                if (method(action, {"wait_until", "target_frame", "remaining", "remaining_frames"})
                        and isinstance(action.func.value, ast.Name)
                        and action.func.value.id == item.optional_vars.id):
                    name = literal(action)
                    if name is not None and name not in plan[key]["offsets"]:
                        warnings.append(f"scene.py:{action.lineno} 未知书签 {key}.{name}")
    if dynamic:
        warnings.append("存在动态讲稿 ID，运行时检查实际调用")
    elif missing := sorted(set(plan) - seen):
        warnings.append("未找到静态 narrate 调用，检查辅助函数或漏用段落 " + ", ".join(missing))
    return warnings


def check_captions(plan):
    for key, cue in plan.items():
        for part in cue["captions"]:
            subtitles.wrapped(part, key)


def estimate_plan(plan, fps):
    rows = []
    warnings = []
    for key, cue in plan.items():
        timing.estimate(cue)
        length = timing.duration_frames(cue, fps, 0)
        marks = {k: timing.frame_for(n, fps) for k, n in cue["anchors"].items()}
        points = [0, *(marks[c["from"]] for c in cue["captions"][1:]), length]
        if any(a >= b for a, b in zip(points, points[1:])):
            warnings.append(f"{key} 无声估算出现零帧字幕，请调整切分或 duration")
        rows.append(dict(id=key, planned_frames=length, marker_frames=marks,
                         pause_frames=ceil(cue["pause_after"] * fps)))
    return rows, warnings
