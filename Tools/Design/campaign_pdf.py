from pathlib import Path
import re,io
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as metrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from PIL import Image
src=Path('Docs/Design/LoreAndCampaign.md')
pages=src.read_text('utf8').strip().split('\n## ')
for key,font in [('R','segoeui'),('B','segoeuib'),('I','georgiai'),('M','consola'),('D','ARIALNB')]:
 metrics.registerFont(TTFont(key,'C:/Windows/Fonts/'+font+'.ttf'))
metrics.registerFontFamily('R',normal='R',bold='B',italic='I',boldItalic='B')
W,H=600,860
X=44
width=W-2*X
out=Path('Docs/Design/Drey-Lore-and-Campaign.pdf')
c=canvas.Canvas(str(out),pagesize=(W,H),pageCompression=1)
c.setTitle('Drey / Lore and campaign design')
c.setAuthor('Drey')
c.setSubject('Blackpine and the first six campaigns, working draft 0.3')
ink='#FFFFFF'; fg='#ECEEF1'; ash='#B6C3CB'; amber='#FFB361'; grid='#384249'
def tx(x,y,string,font='M',size=10,color=ink,right=False):
 c.setFont(font,size);c.setFillColor(HexColor(color))
 (c.drawRightString if right else c.drawString)(x,H-y,string)
def line(x,y,x2,y2,col=grid,w=.6):
 c.setStrokeColor(HexColor(col));c.setLineWidth(w);c.line(x,H-y,x2,H-y2)
def art(name,top,h,focus=.5):
 im=Image.open('mockups/Blackpine-v1/Art/'+name+'.png').convert('RGB')
 buf=io.BytesIO();im.save(buf,format='JPEG',quality=92,subsampling=0);buf.seek(0)
 ah=W*im.height/im.width
 c.saveState();path=c.beginPath();path.rect(0,H-top-h,W,h);c.clipPath(path,stroke=0)
 c.drawImage(ImageReader(buf),0,H-top-ah+(ah-h)*focus,W,ah);c.restoreState()
def fmt(s):
 def link(m):
  rel=(src.parent/m[2]).resolve();assert rel.is_file()
  url='https://github.com/Alastair-Scott/Drey/blob/main/'+rel.relative_to(Path.cwd()).as_posix()
  return '<a href="'+url+'" color="'+amber+'">'+m[1]+'</a>'
 return re.sub(r'\[(.*?)\]\((.*?)\)',link,re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',escape(s)))
def para(s,x,top,w,fs,ld,font='R',color=fg,draw=True):
 p=Paragraph(fmt(s),ParagraphStyle('body',fontName=font,fontSize=fs,leading=ld,textColor=HexColor(color),splitLongWords=0))
 _,h=p.wrap(w,H)
 if draw:p.drawOn(c,x,H-top-h)
 return top+h
def route(labels,y):
 step=(width-22)/(len(labels)-1)
 line(X+9,y,X+width-11,y,grid,1.3)
 for j,label in enumerate(labels):
  x=X+10+j*step
  c.setFillColor(HexColor(amber));c.circle(x,H-y,3,fill=1,stroke=0)
  off=0 if j==0 else (metrics.stringWidth(label,'M',9.5)/2 if j<len(labels)-1 else metrics.stringWidth(label,'M',9.5)-10)
  tx(x-off-(10 if j==0 else 0),y+20,label,'M',9.5,ash)
def blocks(body,Y,fs,gap,draw):
 y=Y;ld=fs*1.4
 for part in body.strip().split('\n\n'):
  if part.startswith('### '):
   y+=gap*.57
   y=para(part[4:],X,y,width,fs+3.5,fs+7,'B',ink,draw)+gap*.52
  elif part.startswith('> '):
   y+=gap*.4
   end=para(part[2:],X+16,y,width-25,fs+1.45,fs*1.52,'I',ink,draw)
   if draw:line(X,y+2,X,end,amber,2.1)
   y=end+gap*1.32
  elif part.startswith('|'):
   rows=[[s.strip() for s in r.strip('|').split('|')] for r in part.splitlines() if '---' not in r]
   cols={2:[112,400],3:[119,198,195],4:[67,139,224,82]}[len(rows[0])]
   if n==10:cols=[113,199,200]
   if n==5:cols=[142,130,240]
   if n==11:cols=[133,379] if len(rows[0])==2 else [95,119,298]
   for a,row in enumerate(rows):
    if draw:line(X,y,X+width,y,grid)
    x=X;end=y
    for j,(s,w) in enumerate(zip(row,cols)):
     end=max(end,para(s,x,y+5,w-9,fs-.8,ld-1.4,'B' if not a or not j else 'R',amber if not a else fg,draw))
     x+=w
    y=end+5
   if draw:line(X,y,X+width,y,grid)
   y+=gap
  elif re.match(r'^(\d+\.|-) ',part):
   for item in part.splitlines():
    marker,s=item.split(' ',1)
    if draw:tx(X,y+fs,('0'+marker[:-1]) if marker!='-' else '+','M',fs,amber)
    y=para(s,X+25,y,width-25,fs,ld,'R',fg,draw)+gap*.77
  elif part.startswith('**Drop'):
   y=para(part.replace('**','').upper(),X,y,width,10.6,14,'M',amber,draw)+gap
  else:
   y=para(part,X,y,width,fs,ld,'R',fg,draw)+gap
 return y-gap
images={2:('crew',161,.045),3:('mill',125,.46),5:('pad',115,.11),6:('vault',118,.47),10:('bridge',115,.51),12:('orbit',115,.38),14:('bay',134,.29),15:('descent',99,.34)}
routes={4:['VALLEY','NORTHLINE + STILLWATER','THE WARREN'],7:['TUNNEL','SIGNAL BOX','SIDING','LIFT'],8:['ARCADE','HOSPITAL','JETTY','RESERVOIR'],9:['FREIGHT LINE','NURSERY','CAGE LIFT'],13:['CINDER','EDEN','GENESIS']}
for n,section in enumerate(pages,1):
 title,body=section.split('\n',1)
 c.setFillColorRGB(0,0,0);c.rect(0,0,W,H,fill=1,stroke=0)
 c.bookmarkPage('p'+str(n));c.addOutlineEntry(title if n>1 else 'Drey / Lore and campaign design','p'+str(n))
 if n==1:
  art('hollow',0,336,.5)
  tx(X,431,'D R E Y','D',90)
  tx(X,470,'Lore and campaign design','B',24,ink)
  tx(X,501,'WORKING DRAFT 0.3    /    17 DEC 2026    /    STORY SPOILERS','M',10.6,amber)
  end=blocks(body[body.index('> '):],538,12.4,14,True)
 else:
  group='WORLD' if n<=3 else 'CAMPAIGN 01' if n<=9 else 'ORBITAL' if n==10 else 'WORLD' if n==11 else 'CAMPAIGNS 02 TO 06' if n<=13 else 'CO-OP DESIGN'
  tx(X,32,'D R E Y     /     '+group,'M',10,amber)
  tx(W-X,32,'LORE AND CAMPAIGN DESIGN','M',9.5,ash,True)
  if n in images:
   name,h,focus=images[n];art(name,50,h,focus);Y=50+h+47
  else:Y=90
  tx(X,Y,title,'D',35)
  top=Y+18
  if n in routes:
   route(routes[n],Y+27);top=Y+65
  for k in range(65):
   fs=13-k*.05;gap=11.8-k*.109
   if blocks(body,top,fs,gap,False)<800:break
  end=blocks(body,top,fs,gap,True)
  print(n,title,round(fs,1),round(end))
 line(X,819,W-X,819)
 tx(X,839,'DREY    /    DESIGN DRAFT 0.3','M',9,ash)
 tx(W-X,839,f'{n:02d}   /   {len(pages):02d}','M',9.5,ink,True)
 assert end<805,(n,end)
 c.showPage()
c.save()
