from PIL import Image,ImageDraw
import os,sys,tempfile
d=os.path.join(tempfile.gettempdir(),'play'); names=sys.argv[2:]
for k in range(0,len(names),4):
    o=Image.new('RGB',(1920,1080))
    for i,n in enumerate(names[k:k+4]):
        im=Image.open(f'{d}/{n}.png').convert('RGB').resize((960,540),Image.LANCZOS); ImageDraw.Draw(im).text((8,8),n,fill='red'); o.paste(im,(i%2*960,i//2*540))
    o.save(f'.agents/tour/{sys.argv[1]}{k//4}.jpg',quality=90)
