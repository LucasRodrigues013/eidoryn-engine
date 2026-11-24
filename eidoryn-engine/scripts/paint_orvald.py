from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,random
random.seed(18)
W,H=1600,950
im=Image.new('RGB',(W,H),(222,214,187));d=ImageDraw.Draw(im)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def font(size,bold=False):return ImageFont.truetype(BOLD if bold else FONT,size)
# Faint texture.
for k in range(10000):
 x=random.randrange(W);y=random.randrange(H);v=random.randrange(196,239); d.point((x,y),fill=(v,v-5,v-17))
# Water corridor, banks and island.
for offset,col,width in [(50,(104,131,133),225),(0,(86,137,156),155),(-15,(117,169,181),96)]:
 coords=[]
 for x in range(-150,W+200,7):
  y=int(470+68*math.sin((x+180)/260)+offset)
  coords.append((x,y))
 d.line(coords,fill=col,width=width,joint='curve')
for dx in range(120):
 x=random.randrange(W);y=int(455+68*math.sin((x+180)/260));
 if random.random()<0.15:d.line((x,y+random.randrange(-45,45),x+random.randrange(10,40),y+random.randrange(-40,45)),fill=(190,207,187),width=2)
# Distinct road networks.
roads=[[(120,210),(470,280),(785,425),(1165,555),(1480,655)],[(90,785),(380,640),(790,425),(1110,270),(1450,135)],[(350,70),(470,280),(390,650),(270,855)],[(1320,50),(1110,270),(1165,555),(1450,895)]]
for path in roads:
 d.line(path,fill=(126,101,73),width=26,joint='curve');d.line(path,fill=(237,224,192),width=18,joint='curve')
# Bridge across river. Landmark central.
d.line([(695,390),(890,505)],fill=(70,72,66),width=58)
d.line([(695,390),(890,505)],fill=(193,166,127),width=42)
for i in range(12):
 x=695+i*(195/12); y=390+i*(115/12)
 d.ellipse((x-5,y-5,x+5,y+5),fill=(128,96,74))
# Settlements woods and orchard details.
for _ in range(280):
 x=random.randrange(60,W-60);y=random.randrange(140,H-45)
 if 350<y<600:continue
 if random.random()<.75:
  d.ellipse((x-7,y-5,x+7,y+7),fill=random.choice([(89,116,86),(103,134,97),(130,147,98),(105,138,113)]))
# Blocky buildings with roofs.
for x,y in [(320,310),(380,360),(440,255),(535,220),(950,245),(1010,310),(1085,330),(1200,285),(1260,610),(1350,690),(550,740),(610,775),(690,720)]:
 d.rectangle((x-21,y-13,x+21,y+14),fill=(178,146,110),outline=(96,80,61),width=2)
 d.polygon([(x-24,y-13),(x,y-33),(x+24,y-13)],fill=(121,85,73))
# Label plaque.
d.rounded_rectangle((65,38,1535,123),radius=20,fill=(41,59,57),outline=(142,124,81),width=4)
d.text((800,63),'PONTE DE ORVALD  ·  GUIA DE BAIRROS',font=font(36,True),anchor='mm',fill=(241,226,186))
POIS=[
 (270,230,'Pátio das Velas'),(430,190,'Padaria dos Três Fornos'),(560,275,'Hospedaria dos Dois Sinos'),
 (320,660,'Pátio das Caravanas'),(260,775,'Horta da Várzea'),(555,800,'Banhos dos Ladrilhos'),
 (950,206,'Casa das Letras'),(1095,272,'Oficina das Roldanas'),(1340,350,'Praça das Copas'),
 (1270,715,'Ribeira dos Ninhos'),(1050,580,'Guarda das Pontes'),(772,450,'Arco da Ponte Antiga')]
# add offset for label collision; labels use small plaques.
for i,(x,y,label) in enumerate(POIS):
 d.ellipse((x-15,y-15,x+15,y+15),fill=(226,188,104),outline=(48,57,51),width=3)
 d.text((x,y),str(i+1),font=font(15,True),anchor='mm',fill=(30,49,49))
 dx=-110 if i in (0,3,4) else 16;dy=-42 if i%2 else 18
 tx=x+dx;ty=y+dy
 bbox=d.textbbox((0,0),label,font=font(18,True))
 ww=bbox[2]-bbox[0]
 if tx+ww>1535:tx=1530-ww
 d.rectangle((tx-4,ty-1,tx+ww+8,ty+25),fill=(241,234,211),outline=(172,147,106),width=1)
 d.text((tx,ty),label,font=font(18,True),fill=(55,69,61))
d.rounded_rectangle((57,873,1546,924),radius=10,fill=(41,59,57))
d.text((800,899),'Atlas urbano esquemático · Rotas internas a pé · Espaços com vida própria · Não usar como escala métrica',font=font(17),fill=(236,226,196),anchor='mm')
im.save(Path(__file__).resolve().parents[1]/'maps/ORVALD_BAIRROS.png')
