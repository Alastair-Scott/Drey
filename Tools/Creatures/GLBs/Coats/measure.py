"""Read-only diagnostic of the material mask at sampled surface points."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Quality'))
from audit import sample, interp, GLB, np, FITS, io, Image, out
from palette import coat, forms, chroma, gold, epsilon, luma

def smooth(x,limits):
    t=np.clip((x-limits[0])/(limits[1]-limits[0]),0,1)
    return t*t*(3-2*t)

for form,name in forms.items():
    geo=GLB(out/name/'close.glb')
    tri,w=sample(geo,geo['POSITION'])
    u,v=np.clip(8192*interp(geo['TEXCOORD_0'],tri,w),0,8191).astype(int).T
    def tex(j):
        blob=geo.view(geo.g['images'][j]['bufferView'])
        return np.asarray(Image.open(io.BytesIO(blob)))[v,u]/255.
    src=tex(0)
    rough=tex(1)[:,1]
    linear=np.where(src<.04045,src/12.92,((src+.055)/1.055)**2.4)*FITS[name].tint
    r,g,b=np.sqrt(linear).T
    hue=(g-b)/np.maximum(r-b,epsilon)
    saturation=(r-b)/np.maximum(r,epsilon)
    red,matte,strength,response=coat[form]
    mask=smooth(hue,red)*(1-smooth(hue,gold))*smooth(saturation,chroma)*smooth(rough,matte)*strength
    final=linear*(1-mask[:,None])+(linear@luma*mask)[:,None]*response
    p=interp(geo['POSITION'],tri,w)/FITS[name].length
    tail=(p[:,2]<-.22)&(p[:,1]>.28)&(saturation>.55)&(hue>.12)&(hue<.38)
    print(form, 'coat >50%',round(100*np.mean(mask>.5),1),'%','warm tail samples',sum(tail),
          'median warm tail weight',round(np.median(mask[tail]),3))
    assert np.isfinite(final).all() and np.median(mask[tail])>.8
    for label,sel in [('red',(r>g*1.5)&(g<=b)),('neutral',saturation<=.22),
                      ('glossy',rough<.56),('gold/green',hue>=.6)]:
        assert np.array_equal(linear[sel],final[sel]),label
    if form=='Gallnut':
        sac=(g>r*.81)&(g>b*1.5)&(rough<.45)
        assert sac.sum()>100
        print('Protected glossy yellow-green samples',sac.sum())
