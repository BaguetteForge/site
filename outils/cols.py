import sys, os
from PIL import Image
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work'))
def cols(name, w, col, gap=12, scale=1.0):
    im=Image.open(name+'-full.png'); h=im.size[1]; k=(h+col-1)//col
    out=Image.new('RGB',(w*k+gap*(k-1),col),'white')
    for i in range(k): out.paste(im.crop((0,i*col,w,min((i+1)*col,h))),(i*(w+gap),0))
    if scale!=1.0: out=out.resize((int(out.size[0]*scale),int(out.size[1]*scale)),Image.LANCZOS)
    out.save(name+'-cols.png'); print(name, im.size, out.size)
n=sys.argv[1]
cols(n+'-desk',1280,int(sys.argv[2]) if len(sys.argv)>2 else 2000,scale=0.62)
cols(n+'-phone',390,int(sys.argv[3]) if len(sys.argv)>3 else 2200,scale=0.9)
