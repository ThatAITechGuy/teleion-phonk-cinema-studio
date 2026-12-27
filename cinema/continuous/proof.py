from pathlib import Path
import sys
from PIL import Image,ImageDraw
stem=sys.argv[1]
pics=sorted(Path('proofs').glob(stem+'-*.png'),key=lambda p:float(p.stem.split('-')[-1]))
cols=int(sys.argv[2]) if len(sys.argv)>2 else 2
w=int(sys.argv[3]) if len(sys.argv)>3 else 510
a,b=Image.open(pics[0]).size;h=round(b*w/a)
sheet=Image.new('RGB',(w*cols,(h+18)*((len(pics)+cols-1)//cols)),(22,22,22))
c=ImageDraw.Draw(sheet)
for i,p in enumerate(pics):
 x,y=w*(i%cols),(h+18)*(i//cols)
 sheet.paste(Image.open(p).resize((w,h),Image.Resampling.LANCZOS),(x,y))
 c.text((x+4,y+h+3),p.stem,fill='#dcc8a5')
sheet.save(f'proofs/{stem}.jpg',quality=94)
