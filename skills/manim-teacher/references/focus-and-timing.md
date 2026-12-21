# 强调与时间轴

## 书写和绘图怎样衔接

例如讲到「默认网关」时，先勾出节点，轮廓成形后趁填色写出旁边的名称。等问完目的地址再从接口复制 MAC，不能让答案跟着节点一起出现。

```python
node = Circle(radius=0.45, color=BLUE, fill_opacity=0.35)
from manim_teacher.scene import lesson_text

label = lesson_text("默认网关", font_size=36).next_to(node, RIGHT)
self.play(LaggedStart(
    DrawBorderThenFill(node, run_time=0.8),
    Write(label, run_time=1.2, lag_ratio=0.18, stroke_width=1.2),
    lag_ratio=0.6,
))
```

- **先定总时长。** 按 1080p60 设计，例中书写的 1.2 秒约有 72 帧，包含描边和填充。按字数、笔画密度、重点和讲解速度调整 `run_time`，写完还要留时间读。长句先提炼关键词，复杂公式按推导分组写。480p15 仅供预览，保留成品的细描边、填色和错峰。
- **再调字形。** `Write` 沿字形轮廓绘制，不模拟汉字笔顺。密集中文可减小动画的 `stroke_width`，让字内空隙保持清晰。固定总时长时，增大内层 `lag_ratio` 会拉开起笔间隔，也会压缩单字的绘制时间。若每个字一闪而过，减小间隔或延长书写。
- **最后调对象间的衔接。** 外层 `lag_ratio=0.6` 让标注在节点动画进行到 60% 时起笔。需要先读完再推理时，分开播放并对齐讲稿书签。示例参数只作起点。

## 让观众来得及看

**需要读、算、比较时，让强调留在画面上。** 短暂的闪光适合表示“刚收到一个包”。若要读包里的字段，画完整的框，解释结束才撤掉。默认 `Circumscribe` 和 `ShowPassingFlash` 都会扫过后消失，后接 `wait` 只能等到没有框的画面。

| 时刻 | 写法 | 判断依据 |
|---|---|---|
| 建立 | `Create(SurroundingRectangle(...))`，也可用圆或下划线 | 先让目标可见。绘制约 0.6～1 秒，范围大时给更多时间 |
| 保持 | 保留同一对象，让 `narrate` 补足本段，或等下一个书签 | 完整形状形成后，简单目标可先试留 1.5～3 秒。地址、公式和多项比较要覆盖读完、定位和思考的过程 |
| 转移 | `Transform(box, next_box)` | 讲到另一个对象时再移动。需要同时对比时可保留两处标记 |
| 解除 | `FadeOut(box)`，约 0.3～0.5 秒 | 在解释完成后的过渡处解除。若目标会移动，同步移动框，或先撤框 |

这些时间是起点。以讲解和观察任务为准。若解释很短，可把画框放在引导句里，在下一段保留它。不要在同一个短段里连续画框又撤框。不要每句都加固定等待，或靠重复闪烁吸引注意。

## 连续动作怎样分配时间

先安排整段的快慢，再处理相邻动作怎样接上。连续经过多个位置时保持速度连贯，只在需要观察的地方停稳。避免每一步都从静止加速再刹停。用 updater 时，位置沿路径连续插值，离散事件到达对应进度才触发。只给整数索引加缓动仍会跳变。

按 1080p60 估算最快一段的可用帧数。例如 2 秒内连续完成 40 步，平均每步只有 3 帧，加速后更少。若看不清关键变化，挑出代表性步骤完整演示，其余合并展示整体趋势。480p15 只用于预览。

## 把动作与话放在同一个时刻

- `narrate` 一开始就执行代码。段内动作结束后，系统会按阅读或语音时长补静帧。字幕分段不会自动推迟动作。讲到第二个对象才转移时，在对应的 `self.play` 前写 `cue.wait_until("标记名")`。
- 句内有多个观察任务时，先按意义切字幕。每个 `captions[].text` 原样拼接等于显示稿。首条 `from` 是 `$start`，后面按顺序使用书签。标记词要在 `spoken_text`（省略时为 `text`）中实际出现，重复词指定从 1 开始的 `occurrence`。GPT-SoVITS 按音频实测段长安排，句内书签暂时估算。需要精确停顿时把动作放在段落边界，数字和缩写可写出读法。不要逐字调用 TTS。
- 无声模式也支持书签，按阅读时长估算。一般省略 `duration`。需要看清复杂推导时局部用 `min_duration`。提问后用 `pause_after` 留思考时间，这时图形保留、该段字幕已经结束。若必须继续看题，将必要条件留在板书中。不要用一串手写秒数代替语义定位。
- 出现 `ACTION_OVERRUN`，说明先前动作已经越过标记。把准备动作移到前一段，或拆成两个有意义的讲解段。不要把强调压成一闪而过，也不要删掉关键书签来绕过报错。

## 给动作预留时间

`validate_project` 的 `marker_frames` 从该段开头算起。实际渲染中 `cue.target_frame("lower")` 返回整场绝对帧，省略名字返回计划段末，不含段后停顿。`remaining_frames` 返回剩余帧，`remaining` 返回可用秒数。`pad` 按秒向上取整到帧后扣除。剩余量最少为零，此时不能把零传给 `self.play`。

```python
with self.narrate("look") as cue:
    seconds = cue.remaining("lower", pad=0.4)
    if seconds < 0.5:
        raise ValueError("look 段画框时间不足，请提前引入线段")
    self.play(Create(box), run_time=min(0.8, seconds))
    cue.wait_until("lower")
    self.play(Transform(box, next_box), run_time=0.65)
```

| 字段 | 对时间的影响 |
|---|---|
| `duration` | 替换无声阅读秒数，也改变估算书签的位置。真实配音使用实际语音时长 |
| `min_duration` | 保证段内最少停留时间，原来的书签不动 |
| `pause_after` | 段末字幕消失后再停顿，默认 0.3 秒 |

无声阅读默认用 `max(1.3, len(spoken_text) / chars_per_second)`，默认每秒 5 字，空格也算一字。中英混排可在讲稿顶层或单段加 `"reading_mode": "mixed"`。估算时汉字 1，空白 0.2，英文字母 0.5，数字 0.8，逗号类 0.6，中文句号及问叹号 1.2。段内按累计权重比例放置书签，先四舍五入到 48 kHz 采样点，再向上取整到帧。旧稿默认 `uniform`，切换后先预检。公式和缩写仍优先写清 `spoken_text`。

## 可运行示例：先判断，再对齐

两条线段左右错开。依次引导观察，移动同一个框，停下来让学生预测。下一段才平移线段，学生从两个端点同时重合看出等长。代码与 JSON 分别放在同一工程的 `scene.py` 和 `narration.json` 中。这个小例子演示时机，具体题目按需选用强调方式。

```python
from manim import *
from manim_teacher.scene import TeachingScene


class CompareLengths(TeachingScene):
    def construct(self):
        self.camera.background_color = BLACK
        upper = Line([-4, 1.6, 0], [1, 1.6, 0], color=BLUE_B, stroke_width=10)
        lower = Line([-1, 0, 0], [4, 0, 0], color=GREEN_B, stroke_width=5)
        self.add(upper, lower)
        box = SurroundingRectangle(upper, color=YELLOW, buff=0.22)
        with self.narrate("look") as cue:
            self.play(Create(box), run_time=0.8)
            cue.wait_until("lower")
            self.play(Transform(box, SurroundingRectangle(
                lower, color=YELLOW, buff=0.22
            )), run_time=0.65)
        with self.narrate("ask"):
            self.play(FadeOut(box), run_time=0.35)
        with self.narrate("test") as cue:
            self.play(lower.animate.shift(upper.get_start() - lower.get_start()),
                      run_time=1.3)
            cue.wait_until("right")
            end = Circle(radius=0.25, color=YELLOW).move_to(upper.get_end())
            self.play(Create(end), run_time=0.7)
        with self.narrate("answer"):
            self.play(Indicate(end, scale_factor=1.12), run_time=0.8)
```

```json
{
  "schema_version": 2,
  "scene": "CompareLengths",
  "cues": [
    {
      "id": "look",
      "text": "先看上面这条线段的两个端点。再看下面这条，它的位置偏右。",
      "markers": [{"id": "lower", "spoken": "再看"}],
      "captions": [
        {"from": "$start", "text": "先看上面这条线段的两个端点。"},
        {"from": "lower", "text": "再看下面这条，它的位置偏右。"}
      ]
    },
    {"id": "ask", "text": "下面这条真的更长吗？", "pause_after": 1.2},
    {
      "id": "test",
      "text": "把左端点对齐，线段只平移。注意右端点，也正好重合。",
      "markers": [{"id": "right", "spoken": "注意"}],
      "captions": [
        {"from": "$start", "text": "把左端点对齐，线段只平移。"},
        {"from": "right", "text": "注意右端点，也正好重合。"}
      ]
    },
    {"id": "answer", "text": "所以两条线段一样长。"}
  ]
}
```

## 用三个反例检查自己的分镜

- 问“哪个正数的平方是二十五”时，问号已经变成 5。把变换移到回答段；若要学生先猜拼图，旋转也要等到预测之后。
- “类型字段表示 ARP”出现时，框已消失。让画框起点和字幕共用书签，保留框至解释完毕，再移向下一个字段。
- “路由器拆掉外层帧”出现时，只剩一行总结。恢复原帧，移除外层，留下内层作为下一步查路由的依据。此时增加圈选也无法替代拆帧动作。
