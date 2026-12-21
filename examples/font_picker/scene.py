import time
from glyph_fill import fill_glyph
from functools import lru_cache
from manim import Scene, Text, Rectangle

UI = "Microsoft YaHei"
CYAN = "#64E5CE"
GRAY = "#ABBBD1"
FONTS = [
    [(UI, "微软雅黑"), ("Noto Sans SC", "思源系黑体"), ("SimHei", "黑体"),
     ("SimSun", "宋体"), ("Noto Serif SC", "思源系宋体"), ("KaiTi", "楷体"),
     ("FangSong", "仿宋"), ("YouYuan", "幼圆")],
    [(f, f) for f in ("Arial", "Calibri", "Century Gothic", "Times New Roman",
                      "Georgia", "Garamond", "Consolas", "Comic Sans MS")],
]
SAMPLES = ["第 3 次实验，光穿过水面后弯向了哪里？", "Why does light bend in water?  0123456789"]
TABS = ["中文", "English", "搭配预览"]


class FontPicker(Scene):
    def construct(self):
        self.tab = 2
        self.picks = [3, 3]
        self.dirty = True
        self.quit_interaction = False
        win = self.renderer.window
        win.title = "Manim  /  SimSun + Times New Roman"
        while not win.is_closing and not self.quit_interaction:
            if self.dirty:
                self.dirty = False
                self.draw_page()
                self.renderer.update_frame(self)
                print("Rendered", self.tab, self.picks, flush=True)
                win.swap_buffers()
                self.renderer.update_frame(self)
            win._window.dispatch_events()
            time.sleep(.03)

    @lru_cache(maxsize=160)
    def label(self, value, x, y, size=18, font=UI, color="#F5F7FC"):
        obj = Text(value, font=font, font_size=size, color=color)
        obj.move_to([x + obj.width / 2, y, 0])
        if obj.get_right()[0] > 6.95:
            print("Overflow", font, obj.get_right()[0], flush=True)
        if font in ("SimSun", "Times New Roman"):
            for glyph in obj:
                fill_glyph(glyph)
        return obj

    def draw_page(self):
        self.clear()
        for i, title in enumerate(TABS):
            self.add(self.label(title, -6.6 + i * 1.85, 3.48, 22,
                                color=CYAN if i == self.tab else GRAY))
        self.add(self.label("Tab  切换页面     1–8  选字体     R  复位     Q  退出", .15, 3.48, 16, color=GRAY))
        if self.tab < 2:
            for i, (font, name) in enumerate(FONTS[self.tab]):
                y = 2.68 - .76 * i
                chosen = i == self.picks[self.tab]
                if chosen:
                    self.add(Rectangle(width=13.65, height=.72, stroke_width=0,
                                       fill_color="#1A3943", fill_opacity=1).move_to([0,y,0]))
                ink = CYAN if chosen else GRAY
                self.add(self.label(str(i+1), -6.58, y, 18, "Consolas", ink))
                if self.tab == 0:
                    self.add(self.label(name, -6.05, y+.135, 17, color=ink),
                             self.label(font, -6.05, y-.15, 14, "Segoe UI", ink))
                else:
                    self.add(self.label(name, -6.05, y, 18, "Segoe UI", ink))
                self.add(self.label(SAMPLES[self.tab], -3.25, y, [32, 28][self.tab], font))
        else:
            for i, y in enumerate([2.55, -.53]):
                font = FONTS[i][self.picks[i]][0]
                self.add(self.label(font, -6.48, y, 22, "Segoe UI", CYAN),
                         self.label(["为什么光会弯折？", "Why does light bend?"][i],
                                    -6.48, y-.95, 54, font),
                         self.label(SAMPLES[i], -6.48, y-1.95, 32, font))
        names = "   /   ".join(FONTS[i][j][0] for i,j in enumerate(self.picks))
        self.add(self.label("当前搭配", -6.56, -3.49, 17, color=GRAY),
                 self.label(names, -4.98, -3.49, 19, "Segoe UI", CYAN),
                 self.label("点击行选择，空格查看搭配", 2.83, -3.49, 17, color=GRAY))

    def on_key_press(self, symbol, modifiers):
        from pyglet.window import key
        if symbol in (key.TAB, key.RIGHT, key.LEFT):
            self.tab = (self.tab + (-1 if symbol == key.LEFT else 1)) % 3
        elif symbol == key.SPACE:
            self.tab = 2
        elif 49 <= symbol <= 56 and self.tab < 2:
            self.picks[self.tab] = symbol - 49
        else:
            super().on_key_press(symbol, modifiers)
        self.dirty = True

    def on_mouse_press(self, point, button, modifiers):
        x,y,_ = point
        if y > 3.1 and -6.85 <= x < -1.3:
            self.tab = int((x+6.85)/1.85)
        elif self.tab < 2 and -.38 <= 2.68-y < 5.7:
            self.picks[self.tab] = int((3.06-y)/.76)
        self.dirty = True

    def on_mouse_scroll(self, *args):
        super().on_mouse_scroll(*args)
        self.dirty = True

    def on_mouse_drag(self, *args):
        super().on_mouse_drag(*args)
        self.dirty = True
