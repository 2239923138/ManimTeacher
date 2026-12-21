from manim import config
config.renderer = "opengl"
from scene import FontPicker, SAMPLES
from glyph_fill import cross
import numpy as np

picker = FontPicker()
for font, value, size in [("SimSun", SAMPLES[0],32),("SimSun","为什么光会弯折？",54),
                          ("Times New Roman", SAMPLES[1],32),("Times New Roman","Why does light bend?",54)]:
    for ch,g in zip(value.replace(" ",""),picker.label(value,-6.48,0,size,font),strict=True):
        p = g.points[:,:2]
        t = g.get_triangulation()[len(p):].reshape(-1,3)
        a,b,c = p[t].transpose(1,0,2)
        area = abs(cross(b-a,c-a)).sum()
        a,b,c = p.reshape(-1,3,2).transpose(1,0,2)
        d = cross(b-a,c-b)
        expected = abs((cross(a,c)+np.where(g.get_unit_normal()[2]*d<0,d,0)).sum())
        assert np.isclose(area,expected,atol=1e-7), (ch,area,expected)
    print(font, size, "OK")
