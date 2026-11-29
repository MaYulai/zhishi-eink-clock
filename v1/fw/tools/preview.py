# -*- coding: utf-8 -*-
"""按 ui.c 的坐标用 fonts.c 的同一套位图渲染预览图（检查排版用）。"""
import re, sys, os
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,"..","main","fonts.c"),encoding="utf-8").read()
F={}
for name in re.findall(r"const font_t (\w+) =",src):
    bits=bytes(int(x,16) for x in re.findall(r"0x([0-9a-f]{2})",re.search(rf"{name}_bits\[\d+\] = \{{(.*?)\}};",src,re.S).group(1)))
    gl={}
    for cp,off,w,h,xo,yo,adv in re.findall(r"\{0x([0-9a-f]+),(\d+),(\d+),(\d+),(-?\d+),(-?\d+),(\d+)\}",re.search(rf"{name}_g\[\d+\] = \{{(.*?)\}};",src,re.S).group(1)):
        gl[int(cp,16)]=tuple(map(int,(off,w,h,xo,yo,adv)))
    F[name]=(gl,bits)
im=Image.new("1",(400,300),1); px=im.load()
def rect(x,y,w,h):
    for j in range(y,y+h):
        for i in range(x,x+w):
            if 0<=i<400 and 0<=j<300: px[i,j]=0
def width(f,s): return sum(F[f][0].get(ord(c),(0,0,0,0,0,10))[5] for c in s)
def text(f,x,y,s,al=0):
    w=width(f,s); x-= w//2 if al==1 else (w if al==2 else 0)
    gl,bits=F[f]
    for c in s:
        g=gl.get(ord(c))
        if not g: x+=10; continue
        off,w_,h,xo,yo,adv=g; bw=(w_+7)//8
        for j in range(h):
            for i in range(w_):
                if bits[off+j*bw+i//8]&(0x80>>(i%8)):
                    X,Y=x+xo+i,y+yo+j
                    if 0<=X<400 and 0<=Y<300: px[X,Y]=0
        x+=adv
def circle(cx,cy,r):
    for y in range(-r,r+1):
        for x in range(-r,r+1):
            if x*x+y*y<=r*r: rect(cx+x,cy+y,1,1)
text("font_s",16,30,"11月21日 周六")
rect(350,12,30,2);rect(350,25,30,2);rect(350,12,2,15);rect(378,12,2,15);rect(380,16,3,7)
for i in range(3): rect(353+i*6,15,5,9)
text("font_time",200,152,"20:45",1)
rect(16,166,368,3); rect(199,180,2,110)
rect(22,182,8,2);rect(22,182,2,24);rect(28,182,2,24);circle(26,210,6)
text("font_mid",46,256,"23.6"); text("font_unit",190,204,"°C",2); text("font_xs",20,290,"最高 24.8°  最低 19.6°")
circle(224,200,8); rect(224,182,1,8)
text("font_mid",242,256,"48"); text("font_unit",386,204,"%RH",2); text("font_xs",216,290,"最高 56%  最低 41%")
out=sys.argv[1] if len(sys.argv)>1 else "preview.png"
im.convert("L").resize((800,600),Image.NEAREST).save(out); print("saved",out)
