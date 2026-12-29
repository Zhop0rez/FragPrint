"""FragPrint temporal shutter, using the installed f0e/blur modules."""
from pathlib import Path
import sys, json, math
import vapoursynth as vs
from vapoursynth import core
sys.path.insert(0,str(Path(__file__).parent))
from blur import interpolate, blending, weighting

cfg=json.loads(settings)
src=core.bs.VideoSource(source=video_path,cachemode=0)
src=core.resize.Bicubic(src,format=vs.YUV420P8) if src.format.id!=vs.YUV420P8 else src
target=60
requested=int(cfg['rate'])
samples=src
if src.fps<requested:
    samples=interpolate.interpolate_svp(src,False,requested,preset='smooth',algorithm=13,blocksize=8,overlap=2,masking=70,gpu=bool(cfg.get('gpu',False)))
print(f'input {src.fps}, samples {samples.fps}, output {target}',file=sys.stderr)

# Center the exposure on the original frame and soften both ends of the shutter.
width=float(samples.fps)/target*float(cfg['amount'])
radius=min(int(math.ceil(width/2)),len(samples)-1)
if radius:
    w=weighting.gaussian(radius*2+1,mean=0,standard_deviation=1.48,bound=(-2,2))
    edge=max(0,min(1,width/2-radius+1))
    w[0]*=edge
    w[-1]*=edge
    norm=sum(w)
    samples=blending.average(samples,[v/norm for v in w])

def at60(clip):
    if clip.fps==target:return clip
    if clip.fps%target==0:
        return core.std.SelectEvery(clip,cycle=int(clip.fps/target),offsets=[0])
    return interpolate.change_fps(clip,target)

out=at60(samples)
ref=at60(src)
n=max(1,round(len(src)*target/src.fps))
def fit(c):
    return c[:n] if len(c)>=n else c+c[-1]*(n-len(c))
out=fit(out)
# Only restore stable detail displaced by interpolation. No opaque rectangles,
# no circular cut-out around the crosshair. Native samples already preserve static pixels.
if cfg['protect'] and src.fps<requested and n>=5:
    ref=fit(ref)
    def shift(c,k):
        return c[k:]+c[-1]*k if k>0 else c[0]*(-k)+c[:k]
    def plane(c,i):
        return core.std.ShufflePlanes(c,i,vs.GRAY)
    def stable(c):
        return core.std.Expr([c,shift(c,-2),shift(c,2),shift(c,-1),shift(c,1)],
            '16 x y - abs x z - abs max x a - abs max x b - abs max - 22 *')
    y=plane(ref,0)
    # Require stationary texture, not just a locally flat patch.
    detail=core.std.Expr([y.std.Maximum(),y.std.Minimum()],'x y - 10 - 7 *')
    alpha=core.std.Expr([stable(y),detail],'x y min')
    uv=core.std.Expr([stable(plane(ref,1)),stable(plane(ref,2))],'x y min')
    small=core.resize.Bilinear(alpha,width=uv.width,height=uv.height)
    chroma=core.std.Expr([uv,small],'x y min')
    # Very small coloured crosshairs may be translucent. Select only pixels
    # with persistent local chroma contrast, never the surrounding scene.
    cw,ch=uv.width,uv.height
    half=min(cw//2,ch//2,max(6,round(ch*.035)))
    left,top=cw//2-half,ch//2-half
    def colour_line(p):
        tile=plane(ref,p).std.CropAbs(half*2,half*2,left,top)
        base=tile.std.BoxBlur(hradius=3,vradius=3)
        delta=core.std.Expr([tile,base],'x y - abs 6 - 18 *')
        return core.std.Expr([delta,shift(delta,-2),shift(delta,2),shift(delta,-1),shift(delta,1)],'x y min z min a min b min')
    ink=core.std.Expr([colour_line(1),colour_line(2)],'x y max')
    ink=ink.std.AddBorders(left=left,right=cw-left-half*2,top=top,bottom=ch-top-half*2,color=[0])
    chroma=core.std.Expr([chroma,ink],'x y max')
    alpha=core.std.Expr([alpha,core.resize.Bilinear(ink,width=y.width,height=y.height)],'x y max')
    mask=core.std.ShufflePlanes([alpha,chroma,chroma],[0,0,0],vs.YUV)
    out=core.std.MaskedMerge(out,ref,mask)
out.set_output()
