import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1600,900
src=Image.open('feat.webp').convert('RGB')
art=src.crop((0,0,600,720)).resize((int(600*900/720),900),Image.LANCZOS)  # 750x900
bg=np.zeros((H,W,3),np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
base=np.array([12,8,6],np.float32)/255
bg[:]=base
# warm ember glow behind title area
g=np.exp(-(((xx-1120)/520)**2+((yy-430)/380)**2))
bg+=g[...,None]*np.array([70,34,10],np.float32)/255*0.55
# place art with right-edge fade
a=np.asarray(art,np.float32)/255
aw=a.shape[1]
fade=np.clip((aw-np.arange(aw))/260,0,1)**1.4
bg[:,:aw]=a*fade[None,:,None]+bg[:,:aw]*(1-fade[None,:,None])
# embers
r=np.random.default_rng(3); e=np.zeros((H,W),np.float32)
n=420; ex=r.integers(560,W,n); ey=r.integers(0,H,n); e[ey,ex]=r.random(n)**3*3
eb=np.asarray(Image.fromarray(np.clip(e/e.max()*255,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)),np.float32)/255*3
bg+=eb[...,None]*np.array([255,170,80],np.float32)/255*0.6
# vignette
d=np.sqrt(((xx-W/2)/(W*0.7))**2+((yy-H/2)/(H*0.7))**2)
bg*= (1-0.45*np.clip(d,0,1)**2)[...,None]
im=Image.fromarray((np.clip(bg,0,1)*255).astype(np.uint8))
dr=ImageDraw.Draw(im)
gold=(222,178,112); cream=(244,230,200); soft=(196,160,112)
F='fnt/'
f_small=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf',22)
f_dev=ImageFont.truetype(F+'tiro.ttf',86)
f_title=ImageFont.truetype(F+'cg-500-normal.ttf',78)
f_sub=ImageFont.truetype(F+'cg-400-italic.ttf',40)
cx=1215
def ctext(y,t,f,fill,spacing=0):
    if spacing:
        w=sum(dr.textlength(ch,font=f) for ch in t)+spacing*(len(t)-1); x=cx-w/2
        for ch in t: dr.text((x,y),ch,font=f,fill=fill); x+=dr.textlength(ch,font=f)+spacing
    else:
        w=dr.textlength(t,font=f); dr.text((cx-w/2,y),t,font=f,fill=fill)
ctext(215,'CALM DEPTHS',f_small,soft,spacing=7)
dr.line([(cx-40,262),(cx+40,262)],fill=(150,110,60),width=1)
ctext(300,'ॐ नमः शिवाय',f_dev,gold)
ctext(440,'Om Namah Shivaya',f_title,cream)
ctext(560,'30 minutes of mantra chanting',f_sub,soft)
ctext(660,'MEDITATION  ·  INNER CALM',f_small,(150,120,85),spacing=5)
im.save('out/featured-om-namah-shivaya-clean.webp',quality=88,method=6)
im.save('out/featured-om-namah-shivaya-clean.jpg',quality=90)
im.resize((800,450),Image.LANCZOS).save('out/featured-om-namah-shivaya-clean-800.webp',quality=84,method=6)
