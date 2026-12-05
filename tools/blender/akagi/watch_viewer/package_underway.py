"""Update the script and current control bar while retaining every packed exhibit model and sound."""
import base64
import json
import re
import sys
from pathlib import Path

if __package__:
    from .package_page import embed_sea_images
else:
    from package_page import embed_sea_images

def detail_gallery(folder):
    def uri(name,content_type):
        return 'data:'+content_type+';base64,'+base64.b64encode((folder/name).read_bytes()).decode()
    rows=[]
    for image,title in [('japanese-comparison.jpg','日舰舾装'),('us-comparison.jpg','美舰与潜艇'),('water-comparison.jpg','浪峰、舰艏浪与尾流')]:
        rows.append('<figure style="margin:1rem 0"><figcaption>'+title+'</figcaption><img loading="lazy" style="display:block;width:100%;height:auto" alt="'+title+'修改前后对照" src="'+uri(image,'image/jpeg')+'"></figure>')
    rows.append('<figure style="margin:1rem 0"><figcaption>航行海况（12 秒）</figcaption><video id="waterStudy" style="width:100%;height:auto" controls playsinline preload="none" src="'+uri('water-underway.mp4','video/mp4')+'"></video></figure>')
    return '<!--fleet-gallery--><details><summary>舰队精修对照与航行片段</summary>'+''.join(rows)+'</details><!--end-fleet-gallery-->'

def build(source,script,atlas,drive_models,output):
    root=Path(__file__).resolve().parent
    page=source.read_text()
    m=re.search(r'(<script[^>]*id="resources"[^>]*>)(.*?)(</script>)',page,re.S)
    assets=json.loads(m[2])
    embed_sea_images(assets)
    for name in ('wildcat','dauntless','zero','val','devastator','park','yorktown'):
        assets['models'][name]=base64.b64encode((drive_models/(name+'.glb')).read_bytes()).decode()
    assets['airWear']='data:image/png;base64,'+base64.b64encode(atlas.read_bytes()).decode()
    page=page[:m.start(2)]+json.dumps(assets,separators=(',',':'))+page[m.end(2):]
    for name,file,start,end in [('controls','controls.html','<!--watch-controls-->','<!--end-watch-controls-->'),('style','controls.css','/*watch-style*/','/*end-watch-style*/')]:
        a=page.index(start)+len(start);b=page.index(end,a);page=page[:a]+(root/file).read_text()+page[b:]
    if 'id="airEngine"' not in page:
        match=re.search(r'<button[^>]*id="bellyView".*?</button>',page)
        page=page[:match.end()]+'<button type="button" id="airEngine" aria-pressed="false">转动螺旋桨</button>'+page[match.end():]
    page=page.replace('src="/9j/','src="data:image/jpeg;base64,/9j/')
    page=re.sub(r'<!--fleet-gallery-->.*?<!--end-fleet-gallery-->','',page,flags=re.S)
    page=page.replace('<!--exterior-refs-->',detail_gallery(root.parent/'fleet-detail-refit')+'<!--exterior-refs-->',1)
    pos=page.rindex('<script>')+len('<script>');end=page.index('</script>',pos)
    page=page[:pos]+script.read_text().replace('</script','<\\/script')+page[end:]
    output.write_text(page)
if __name__=='__main__':build(*(Path(v) for v in sys.argv[1:]))

