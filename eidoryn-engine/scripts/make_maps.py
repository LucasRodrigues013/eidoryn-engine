from pathlib import Path
import json, math
import svgwrite, cairosvg
root=Path(__file__).resolve().parents[1]; (root/'maps').mkdir(exist_ok=True)
colors={'ocean':'#D2E5E9','deep':'#9CC4CF','paper':'#F9F6EE','ink':'#273C4A','road':'#AB7D54','forest':'#91B5A3','land':'#E5D5AF','high':'#B9B2A9','desert':'#E9C88D'}
d=svgwrite.Drawing(str(root/'maps/EIDORYN_ATLAS_CONHECIDO.svg'),size=('1400px','820px'),viewBox='0 0 1400 820')
d.add(d.rect(insert=(0,0),size=(1400,820),fill=colors['ocean']))
# horizontal watercolor-like waves
for i in range(17):
 y=95+i*43
 d.add(d.path(d=f'M 20,{y} Q 130,{y-12} 260,{y+3} T 520,{y+3} T 770,{y+3} T 1060,{y+3} T 1380,{y+3}',stroke='#EBF4F1',stroke_width=2,fill='none',opacity=.45))
d.add(d.path(d='M 110 195 C 158 110 320 100 410 120 C 495 98 632 126 696 177 C 763 183 807 248 798 317 C 845 367 798 429 820 486 C 805 547 765 608 701 667 C 644 713 549 698 489 716 C 394 687 331 711 260 666 C 210 638 174 582 133 524 C 88 476 102 394 123 341 C 80 277 91 222 110 195 Z',fill=colors['land'],stroke='#836F56',stroke_width=3))
d.add(d.path(d='M 916 196 C 965 105 1092 100 1185 159 C 1282 173 1313 267 1287 336 C 1325 382 1293 477 1251 524 C 1239 612 1158 679 1090 678 C 1012 657 956 603 935 547 C 886 490 890 416 899 371 C 879 308 893 241 916 196 Z',fill='#E7CDA4',stroke='#836F56',stroke_width=3))
# shaded biomes
for name,shape,color in [
 ('caldria','M118 325 Q217 270 278 302 Q310 400 274 511 Q208 555 137 517 Z','#C5D9C4'),
 ('letha','M483 460 Q605 435 737 494 Q763 588 690 661 Q557 683 469 621 Z','#A5C3A0'),
 ('dravun','M605 180 Q748 205 788 302 Q750 418 674 424 Q614 348 605 180 Z','#C4C2B7'),
 ('novacria','M302 510 Q420 476 500 550 Q542 665 460 708 Q355 687 302 607 Z','#D1D1B9'),
 ('namar','M976 380 Q1153 340 1276 405 L1257 570 Q1140 666 1031 630 Q965 535 976 380 Z','#E9C38A'),
 ('asterfall','M949 179 Q1101 115 1241 201 L1254 360 Q1107 380 958 331 Z','#CCB9AC')
]:d.add(d.path(d=shape,fill=color,opacity=.68,stroke='none'))
# mountain pictograms
for x,y in [(656,255),(688,239),(718,262),(745,287),(702,324),(711,370)]:
 d.add(d.path(d=f'M{x-30} {y+22} L{x} {y-22} L{x+28} {y+22} Z',stroke='#8D8171',stroke_width=2,fill='#B3AAA0',opacity=.72))
 d.add(d.path(d=f'M{x-11} {y-5} L{x} {y-22} L{x+12} {y-4} L{x+2} {y-9} Z',fill='#F7F6EF',opacity=.85))
# forests clusters
for x,y in [(550,515),(594,530),(656,546),(700,550),(600,587),(653,617),(234,367),(221,410)]:
 d.add(d.circle(center=(x,y),r=22,fill='#6A9278',opacity=.35))
# islands Talassar
for x,y,r in [(811,630,31),(848,668,21),(899,620,29),(938,696,14),(773,693,17),(848,728,15),(906,747,11)]:
 d.add(d.ellipse(center=(x,y),r=(r*1.15,r*.52),fill='#E6D5B0',stroke='#836F56',stroke_width=2,transform=f'rotate(-24 {x} {y})'))
# regional captions
for txt,x,y,size in [('ILDARA',393,183,28),('NÉVORA',1069,192,27),('TALASSAR',816,780,18),('Valemir',460,280,24),('Caldria',189,314,22),('Letha',560,478,22),('Dravun',676,216,21),('Novácria',382,571,20),('Namar',1072,475,24),('Asterfall',1060,263,20)]:
 d.add(d.text(txt,insert=(x,y),font_family='Georgia,serif',font_size=size,fill='#425146',font_weight='bold',opacity=.93))
# coast route dashed
for way in ['M 315 444 Q 385 368 564 350','M 564 350 Q 578 315 545 299','M 565 355 Q 655 333 715 360','M 564 355 Q 515 470 453 604']:
 d.add(d.path(d=way,fill='none',stroke='#A37B4E',stroke_width=3,stroke_dasharray='9 8',opacity=.67))
spots=[('Sereia Cinzenta',304,438,'right'),('Orvald • início',563,352,'left'),('Havendre',538,295,'left'),('Arden',452,365,'right'),('Khazar',718,365,'left'),('Cidade do Prisma',451,604,'right'),('Coroal',650,548,'left'),('Ravia',1102,525,'left'),('Asterfall',1119,310,'left'),('Maralma',858,674,'left')]
for name,x,y,side in spots:
 d.add(d.circle(center=(x,y),r=5,fill='#39576B',stroke='#F9F6ED',stroke_width=2))
 off=10 if side=='left' else -10
 anch='start' if side=='left' else 'end'
 d.add(d.text(name,insert=(x+off,y-9),font_family='DejaVu Sans, sans-serif',font_size=15,fill=colors['ink'],text_anchor=anch,font_weight='bold' if 'início' in name else 'normal'))
# title top white banner
banner=d.g(); banner.add(d.rect(insert=(18,12),size=(1364,68),rx=10,fill='#FAF6EC',opacity=.94,stroke='#887C69',stroke_width=1.8));banner.add(d.text('EIDORYN  ·  ATLAS DA CONCORDÂNCIA',insert=(40,48),font_family='Georgia,serif',font_size=29,fill=colors['ink'],font_weight='bold'));banner.add(d.text('Cartas conhecidas · Ano 843',insert=(1065,50),font_family='DejaVu Sans,sans-serif',font_size=17,fill='#5B6B6D'));d.add(banner)
d.add(d.text('MAPA ESQUEMÁTICO  •  NÃO É ESCALA DE DISTÂNCIAS  •  TERRAS ALÉM DO VÉU NÃO CARTOGRAFADAS',insert=(26,804),font_family='DejaVu Sans,sans-serif',font_size=12,fill=colors['ink']))
d.save()
# Inset regional
x=svgwrite.Drawing(str(root/'maps/ORVALD_REGIAO_INICIAL.svg'),size=('1280px','800px'),viewBox='0 0 1280 800')
x.add(x.rect(insert=(0,0),size=(1280,800),fill='#F7F1E2'))
x.add(x.rect(insert=(25,25),size=(1230,750),fill='#E7E1CA',stroke='#87795C',stroke_width=3,rx=12))
# pattern fields
for k in range(14):
 y=155+k*37
 x.add(x.path(d=f'M 50 {y} Q 350 {y-30} 600 {y+14} T 1240 {y+6}',stroke='#B8BD9B',stroke_width=3,opacity=.34,fill='none'))
# river from top to bottom
x.add(x.path(d='M 680 80 C 605 183 736 264 671 347 C 590 445 710 531 626 720',stroke='#A7C9D2',stroke_width=94,fill='none'))
x.add(x.path(d='M 680 80 C 605 183 736 264 671 347 C 590 445 710 531 626 720',stroke='#75AFC2',stroke_width=53,fill='none'))
# road network
for way in ['M 70 350 Q 340 332 630 370 Q 830 389 1196 350','M 640 370 Q 610 252 520 110','M 650 390 Q 760 480 930 670','M 390 370 Q 280 495 130 661']:
 x.add(x.path(d=way,stroke='#B4946A',stroke_width=27,fill='none'))
 x.add(x.path(d=way,stroke='#F7E9C5',stroke_width=14,fill='none'))
# Bridge
x.add(x.rect(insert=(593,347),size=(146,52),fill='#C2AB8B',stroke='#564738',stroke_width=4))
for bx in range(611,735,29):x.add(x.line(start=(bx,349),end=(bx,395),stroke='#705B49',stroke_width=2))
# neighborhoods and landmarks
places=[('POSTO DE ORVALD',771,275),('PONTE DE ORVALD',770,366),('ROTA PARA MERCADO DOS VENTOS · 35 KM',163,296),('ESTALAGEM DO SINO',293,420),('HAVENDRE · 310 KM',390,140),('PRAÇA DAS CARAVANAS',853,446),('CAMINHO DO LAGO DO SONO · 75 KM',868,629),('ESTRADA PARA VIGÍLIA DO SUL · 190 KM',895,153),('BOSQUES DO RIO IRIDEN',172,610),('ARMAZÉNS',885,547)]
for name,px,py in places:
 x.add(x.circle(center=(px,py),r=8,fill='#735A3B',stroke='#FFF3CF',stroke_width=3))
 x.add(x.text(name,insert=(px+14,py-11),font_family='DejaVu Sans,sans-serif',font_size=16,fill='#364F4E',font_weight='bold'))
# tiny farm clusters
for px,py in [(180,220),(230,180),(435,550),(1050,230),(1150,505),(990,690)]:
 x.add(x.rect(insert=(px-15,py-10),size=(31,26),fill='#C8A67B',stroke='#7F6F50',stroke_width=2))
 x.add(x.path(d=f'M{px-19} {py-10} L{px} {py-28} L{px+19} {py-10}',stroke='#785A46',stroke_width=4,fill='none'))
x.add(x.rect(insert=(55,48),size=(1175,72),fill='#F9F6EC',opacity=.94,rx=10));x.add(x.text('ORVALD  ·  O INÍCIO POSSÍVEL',insert=(78,93),font_family='Georgia,serif',font_size=32,fill='#293F45',font_weight='bold'))
x.add(x.text('17 de Brotar · Ano 843 · Primavera · 07:20',insert=(733,92),font_family='DejaVu Sans,sans-serif',font_size=17,fill='#415D58'))
x.add(x.text('ESQUEMA LOCAL: distâncias internas e bairros serão refinados conforme a história',insert=(70,745),font_family='DejaVu Sans,sans-serif',font_size=15,fill='#4C6159'))
x.save()
for name in ('EIDORYN_ATLAS_CONHECIDO','ORVALD_REGIAO_INICIAL'):
 cairosvg.svg2png(url=str(root/'maps'/f'{name}.svg'),write_to=str(root/'maps'/f'{name}.png'),output_width=1400 if name.startswith('EID') else 1280)
points={'loc_passagem':{'x':563,'y':352,'region_id':'reg_valemir'},'loc_haven':{'x':538,'y':295,'region_id':'reg_valemir'},'loc_arden':{'x':452,'y':365,'region_id':'reg_valemir'},'loc_sereia':{'x':304,'y':438,'region_id':'reg_caldria'},'loc_prisma':{'x':451,'y':604,'region_id':'reg_novacria'},'loc_coroal':{'x':650,'y':548,'region_id':'reg_letha'},'loc_khazar':{'x':718,'y':365,'region_id':'reg_dravun'},'loc_ravia':{'x':1102,'y':525,'region_id':'reg_namar'},'loc_vigia':{'x':1119,'y':310,'region_id':'reg_asterfall'},'loc_maralma':{'x':858,'y':674,'region_id':'reg_talassar'},'loc_mercado_ventos':{'x':550,'y':363,'region_id':'reg_valemir'},'loc_lago_sono':{'x':590,'y':380,'region_id':'reg_valemir'},'loc_vigia_sul':{'x':624,'y':335,'region_id':'reg_valemir'},'loc_ponte_aurora':{'x':492,'y':373,'region_id':'reg_valemir'}}
routes=[('loc_passagem','loc_haven',310,'estrada real'),('loc_passagem','loc_arden',160,'estrada do oeste'),('loc_passagem','loc_mercado_ventos',35,'estrada local'),('loc_passagem','loc_vigia_sul',190,'estrada militar'),('loc_passagem','loc_lago_sono',75,'trilha florestal'),('loc_passagem','loc_ponte_aurora',95,'estrada de pedra'),('loc_arden','loc_sereia',540,'estrada costeira'),('loc_passagem','loc_khazar',610,'estrada de altitude')]
geo={'version':'2.0.0','projection':'schematic-nonmetric','canvas':[1400,820], 'disclaimer':'Pontos no desenho não determinam distâncias. Rotas e km são parâmetros ficcionais do cânone sujeito a deslocamento explicitamente registrado; mapas de terras desconhecidas não serão preenchidos sem exploração.','points':points,'routes':[{'from':a,'to':b,'road_km':km,'type':mode} for a,b,km,mode in routes], 'normal_travel_km_per_day':{'walk':[20,35],'caravan':[18,30],'horse_sustained':[35,60]}}
(root/'data/cartography_v2.json').write_text(json.dumps(geo,ensure_ascii=False,indent=2)+'\n')
print('maps done',[(p.name,p.stat().st_size) for p in (root/'maps').glob('*')])
