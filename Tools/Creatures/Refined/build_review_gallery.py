"""Prepare lightweight display copies of real renders; keep the full-resolution sources."""
from pathlib import Path
import re,base64
import bpy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
PREVIEWS=ROOT/'Assets/Creatures/NibblerV2/Previews';display=PREVIEWS/'Display';display.mkdir(exist_ok=True)
page=(HERE/'review_gallery.template.html').read_text().replace('{ROOT}',ROOT.as_posix())
def thumbnail(match):
    source=Path(match.group(1));dest=display/(source.stem+'.jpg')
    im=bpy.data.images.load(str(source));ratio=min(1,900/max(im.size));im.scale(round(im.size[0]*ratio),round(im.size[1]*ratio))
    im.file_format='JPEG';im.filepath_raw=str(dest);im.save(quality=86);bpy.data.images.remove(im)
    return 'src="'+dest.as_posix()+'"'
page=re.sub(r'src="([^"]+\.png)"',thumbnail,page)
movie=PREVIEWS/'UE-Nibbler-Mutation.mp4'
page=page.replace('{MOVIE}','data:video/mp4;base64,'+base64.b64encode(movie.read_bytes()).decode())
(PREVIEWS/'NibblerReview.html').write_text(page,encoding='utf-8')
print('REVIEW_GALLERY_BUILT',flush=True)
