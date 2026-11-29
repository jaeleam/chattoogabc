import numpy as np, json, sys
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK as T
OUT=sys.argv[1]
g=np.load(T+'/carved.npy'); rock=np.load(T+'/rock.npy'); wa=np.load(T+'/water.npy')
d=json.load(open(OUT+'/chattooga_resources.json'))
f=1600/g.shape[1]; s=ndimage.zoom(g,f,order=1); cell=2/f
rk=np.array(Image.fromarray(rock).resize((s.shape[1],s.shape[0]),Image.NEAREST))
w=np.array(Image.fromarray(wa.astype('uint8')*255).resize((s.shape[1],s.shape[0]),Image.BILINEAR))>40
gy,gx=np.gradient(s,cell); slope=np.pi/2-np.arctan(np.hypot(gx,gy)); asp=np.arctan2(-gx,gy)
Hs=np.clip(np.sin(np.radians(40))*np.sin(slope)+np.cos(np.radians(40))*np.cos(slope)*np.cos(np.radians(315)-asp),0,1)
pal={1:(196,170,120),2:(205,85,60),3:(110,155,215),4:(95,150,110),5:(150,45,45),6:(160,150,128)}
col=np.zeros(s.shape+(3,))
for k,v in pal.items(): col[rk==k]=np.array(v)/255
col=col*(0.35+0.65*Hs[...,None]); col[w]=(0.2,0.42,0.7)
img=Image.fromarray((np.clip(col,0,1)*255).astype('uint8')); dr=ImageDraw.Draw(img)
sm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
small={'chert_nodule':'white','iron_nodule':'#ff5a3c','coal_float':'#111111'}
for st in d['sites']:
    x,_,z=st['pos_xyz']; px,py=x/cell,z/cell; t=st['type']
    if t in small: dr.ellipse([px-3,py-3,px+3,py+3],fill=small[t],outline='black' if t=='chert_nodule' else None)
    elif t=='cave_entrance' and st['tier']=='major': dr.polygon([(px,py-11),(px-11,py+11),(px+11,py+11)],fill='black',outline='white')
    elif t=='cave_entrance': dr.ellipse([px-7,py-7,px+7,py+7],fill='black',outline='white',width=2)
    elif t=='chert_quarry': dr.polygon([(px,py-10),(px+10,py),(px,py+10),(px-10,py)],fill='white',outline='black',width=2)
    else: dr.rectangle([px-8,py-8,px+8,py+8],fill='#ff5a3c' if t=='iron_outcrop' else '#111111',outline='white',width=2)
L=[((196,170,120),'Plateau sandstone + coal measures'),((205,85,60),'Chert (Fort Payne / Armuchee)'),((110,155,215),'Limestone'),((95,150,110),'Knox dolomite (cherty, karst)'),((150,45,45),'Red Mountain Fm (iron ore)'),((160,150,128),'Shale & mixed')]
x0,y0=img.width-330,img.height-250; dr.rectangle([x0-10,y0-10,img.width-5,img.height-5],fill=(25,25,25))
for i,(c,t) in enumerate(L): dr.rectangle([x0,y0+i*20,x0+14,y0+i*20+14],fill=c); dr.text((x0+22,y0+i*20),t,font=sm,fill='white')
y=y0+125
for t in ['▲ cave (bluff)   ● cave (sinkhole)','◆ chert quarry   white dots = chert nodules','red ■ iron ore bed   red dots = iron nodules','black ■ coal seam   black dots = coal float']:
    dr.text((x0,y),t,font=sm,fill='white'); y+=20
img.save(OUT+'/chattooga_resources_preview.png')
