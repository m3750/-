"""Prepare missing dedicated photographs and retain their source / attribution."""
import hashlib, io, json, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from PIL import Image,ImageOps

PHOTOS = {
    'aliaca': ('Airbus Survey Copter Aliaca on display at ILA Berlin 2022.jpg','Alexandru.rosu','CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/'),
    's100': ('Schiebel CAMCOPTER S-100.jpg','Stahlkocher','CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/'),
    'no_f16': ('Royal Norwegian Air Force (667) F-16A Block 20 MLU.jpg','GerardvdSchaaf','CC BY 2.0 https://creativecommons.org/licenses/by/2.0/'),
    'rc135': ('RC-135 clip art.jpg', 'Armand Gibbons, U.S. Air Force', 'Public domain (U.S. Government)'),
    'leaf': ('RFA Bayleaf (A109) underway in 1983.JPEG', 'U.S. Department of Defense', 'Public domain (U.S. Government)'),
    'aw159': ('Royal Navy AgustaWestland AW159 Wildcat HMA2 lands aboard USS Gerald R. Ford (CVN-78) in the Adriatic Sea, 26 July 2023 (230726-N-JJ744-1002).JPG', 'U.S. Navy', 'Public domain (U.S. Government)'),
    'wessex': ('Westland Wessex HAS.1 XS868 YVTN 09.07.66 edited-2.jpg', 'RuthAS', 'CC BY 3.0 https://creativecommons.org/licenses/by/3.0/'),
    'sh2f': ('Kaman SH-2F Seasprite of HSL-30 in flight in January 1986.jpg', 'U.S. Navy', 'Public domain (U.S. Government)'),
    'us_p3c': ('P-3C VP-44 in flight over New England 1980s.JPEG', 'U.S. Navy', 'Public domain (U.S. Government)'),
    'it_av8': ('Italian AV-8B Harrier in flight 1994.jpeg', 'U.S. Navy', 'Public domain (U.S. Government)'),
}
def build(item):
    key,(title,credit,license)=item
    title=title.replace(' ','_')
    md=hashlib.md5(title.encode()).hexdigest()
    url='https://upload.wikimedia.org/wikipedia/commons/'+md[0]+'/'+md[:2]+'/'+quote(title)
    raw=Path(sys.argv[2],key+'.jpg')
    if not raw.exists():
        subprocess.run(['curl','-fLsS','--retry','2','--max-time','40',url,'-o',str(raw)],check=True)
    with Image.open(raw) as im:
        im=ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((750,350), Image.Resampling.LANCZOS)
        buf=io.BytesIO();im.save(buf,'PNG',optimize=True)
    data=buf.getvalue();digest=hashlib.sha256(data).hexdigest()
    Path(sys.argv[1],'art',digest).write_bytes(data)
    return key, dict(hash=digest,credit=credit,license=license,page='https://commons.wikimedia.org/wiki/File:'+quote(title),changes='Scaled to fit; converted to PNG.')
if __name__=='__main__':
    Path(sys.argv[2]).mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(7) as pool: rows=dict(pool.map(build,PHOTOS.items()))
    Path(sys.argv[1],'photos.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
