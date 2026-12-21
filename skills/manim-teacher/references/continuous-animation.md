# 连续动画

## 让轨迹、点和读数共用一个参数

下例演示函数值如何随位置变化。放在 `TeachingScene.construct` 中，讲稿提供 `sweep`，阅读时间至少 3 秒。先建立坐标系，再让观众同时看到点的位置和数值。

```python
axes = Axes(x_range=[-2, 2, 1], y_range=[0, 4, 1],
            x_length=7, y_length=4, tips=False).move_to(LEFT + UP * 0.5)
point = Dot(axes.c2p(-2, 4), color=YELLOW)
trace = VMobject(color=BLUE)
number = DecimalNumber(4, num_decimal_places=2, edge_to_fix=RIGHT).move_to(RIGHT * 4)
live = Group(trace, point, number)
self.add(axes, live)
path = [axes.c2p(x, x*x) for x in np.linspace(-2, 2, 241)]
last = None

def step(group, alpha):
    nonlocal last
    x = -2 + 4 * alpha
    pos = axes.c2p(x, x*x)
    point.move_to(pos)
    trace.set_points_as_corners(path[:1 + int(alpha * 240)] + [pos])
    value = round(x*x, 2)
    if value != last:
        number.set_value(value)
        last = value

with self.narrate("sweep") as cue:
    self.play(UpdateFromAlphaFunc(live, step, rate_func=linear),
              run_time=cue.remaining(pad=0.3))
```

- 点的位置连续插值，曲线仅绘制已走过的部分。若数据来自训练轨迹，用 `u = alpha * (len(samples)-1)`，在相邻两点间插值。离散事件用实际步数触发。不要让关键转折在几帧里闪过。
- `DecimalNumber` 内置字符缓存，变值仍要重排。先减少无效更新，固定小数位和对齐边，再决定是否要自定义数字组件。避免在每帧创建整条 `MathTex` 公式。
- 热图先用 NumPy 生成规则网格，网格不变时只更新颜色。数组使用固定尺寸的 `uint8` RGBA，例如 `field.pixel_array[:, :, :3] = rgb`。网格分辨率只需足够说明边界变化。先确认横纵轴方向和映射范围，再叠加训练点。
- 同一画面若有四列数字，只突出解释所需的那一列。需要观察临界点时，把连续过程拆成两段，在中间保持结果。
