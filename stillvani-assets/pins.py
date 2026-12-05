import numpy as np
from PIL import Image, ImageDraw, ImageFont
F='fnt/'; INTER='/usr/share/fonts/opentype/inter/'
gold=(224,180,112); cream=(246,234,208); soft=(214,186,140)
pins=[
 ('reflection-4-quiet-minute','FREE JOURNAL · PDF',None,['30 Day','Calm Reset'],'A month of guided reflections','pin-30-day-calm-reset'),
 ('reflection-3-sound','FREE GUIDE · PDF',None,['Calm','Breathing'],'7 days of short, gentle practices','pin-7-days-calm-breathing'),
 ('reflection-2-depth','SLEEP · SOUND','ॐ',['Om Chanting','for Better Sleep'],'Let the night grow quiet','pin-om-chanting-sleep'),
 ('reflection-1-breathe','MANTRA · MEANING','गायत्री मन्त्र',['Gayatri','Mantra'],'Meaning, benefits & practice','pin-gayatri-mantra'),
]
W,H=1000,1500
for art,tag,dev,title,sub,out in pins:
    im=Image.open(f'pinart/{art}.webp').convert('RGB')
    a=np.asarray(im,np.float32)/255
    yy=np.arange(H,dtype=np.float32)[:,None]
    shade=np.clip((yy-H*0.55)/(H*0.3),0,1)**1.2*0.75
    a=a*(1-shade[...,None])
    im=Image.fromarray((a*255).astype(np.uint8)); d=ImageDraw.Draw(im)
    def c(y,t,f,fill,sp=0):
        w=sum(d.textlength(ch,font=f) for ch in t)+sp*(len(t)-1) if sp else d.textlength(t,font=f)
        x=(W-w)/2
        if sp:
            for ch in t: d.text((x,y),ch,font=f,fill=fill); x+=d.textlength(ch,font=f)+sp
        else: d.text((x,y),t,font=f,fill=fill)
        return w
    # top tag pill
    ft=ImageFont.truetype(INTER+'Inter-SemiBold.otf',24)
    tw=sum(d.textlength(ch,font=ft) for ch in tag)+5*(len(tag)-1)
    d.rounded_rectangle([(W-tw)/2-28,64,(W+tw)/2+28,118],radius=27,outline=gold,width=2,fill=(12,9,6))
    c(76,tag,ft,gold,5)
    y=930
    if dev:
        fd=ImageFont.truetype(F+'tiro.ttf',80)
        from PIL import ImageFilter
        sh=Image.new('L',(W,H),0); sd=ImageDraw.Draw(sh); w=sd.textlength(dev,font=fd); sd.text(((W-w)/2,y-125),dev,font=fd,fill=255)
        sh=sh.filter(ImageFilter.GaussianBlur(10)); im.paste((0,0,0),mask=sh.point(lambda v:int(v*0.85)))
        d=ImageDraw.Draw(im); c(y-125,dev,fd,(240,196,124))
    ftl=ImageFont.truetype(F+'cg-600-normal.ttf',118 if max(len(t) for t in title)<=10 else 100)
    for t in title:
        c(y,t,ftl,cream); y+=ftl.size*1.0
    fs=ImageFont.truetype(F+'cg-400-italic.ttf',44); c(y+18,sub,fs,soft)
    d.line([(W/2-50,y+105),(W/2+50,y+105)],fill=gold,width=2)
    fu=ImageFont.truetype(INTER+'Inter-Medium.otf',26); c(1390,'STILLVANI.COM',fu,soft,6)
    im.save(f'pins/{out}.jpg',quality=92); im.save(f'pins/{out}.webp',quality=88,method=6)
