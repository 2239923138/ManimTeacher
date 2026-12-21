# Manim 常见问题

以下写法适用于本项目的 Manim Community 0.22.1 和 Cairo。

## 图层突然消失或读数停住

1. 先看类型。图像用 `ImageMobject`，与曲线、文字混排用 `Group`。`VGroup` 只接收矢量对象。传给动画的是对象实例，注意别把函数名、数值或 NumPy 数组当成对象。
2. 再看顺序。新建 `Group(field)` 并拿去播放动画时，Manim 可能把位图重新加入场景顶层，遮住之前的点和线。先建好稳定分组，按背景、数据、标注的顺序排列，必要时用 `set_z_index` 明确层级。避免同时对整组和子对象分别做 Transform。
3. 再看哪些对象每帧重绘。Cairo 会复用静态底图。回调修改闭包中的其他对象时，它们可能仍在底图里。把关联对象放入同一个动画组，或把 updater 挂到实际变化的对象上。项目的 `--disable_caching` 针对片段缓存，无法保证每个对象都重绘。

```python
field.set_z_index(-2)
points.set_z_index(0)
labels.set_z_index(1)
live = Group(field, points, labels)
self.add(live)
# 每一帧在 update_scene 中更新这三个对象
self.play(UpdateFromAlphaFunc(live, update_scene), run_time=2)
```

普通位图可正常淡入淡出。动态替换像素时，保留独立的原始 RGBA，避免对上帧透明度反复相乘。若直接替换像素改变了透明度，后续 `set_opacity` 仍可能使用创建时保存的 alpha。必要时重建图像或全程从原数组计算透明度。

## 文字、公式和布局

- 普通文字用 `lesson_text("损失 Loss")`，中文宋体，英文和数字 Times New Roman。公式用 `MathTex(r"2\times x")`，注意 Python 会转义普通字符串中的反斜线。百分号用 `r"\%"`。混排用 `VGroup(label, formula).arrange(RIGHT)`。
- 点坐标写成三维 `[x, y, 0]`。数组判空用 `is None` 或 `.size`。二次贝塞尔可以用 `ParametricFunction(lambda t: (1-t)**2*p0 + 2*(1-t)*t*p1 + t*t*p2, t_range=[0, 1])`，三个点均为 NumPy 向量。
- 多个独立标签就位后调用 `self.check_layout(loss=loss_label, rate=rate_label)`。默认检查屏幕左右、上沿和字幕区上沿 y = −2.4。可传 `bottom=-2.2` 留更多空白。该值只适合近似估算，字体与播放器都会影响实际字幕。
- 仅在关键状态检查。外框、内部文字和故意叠放的对象分开检查，或加 `check_overlap=False`。检测基于当前轴对齐边界框，旋转和空心形状可能误报，无法判断实际像素遮挡。
