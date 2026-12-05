"""Replace the scene runtime and detail library in an existing standalone Akagi page."""
import argparse
import base64
import json
from pathlib import Path
import re


def embed_sea_images(assets):
    root = Path(__file__).resolve().parent
    for name, filename in [('breakerRibbons', 'breaker-ribbons.png'), ('shipWash', 'ship-wash.png')]:
        assets[name] = 'data:image/png;base64,' + base64.b64encode((root / filename).read_bytes()).decode('ascii')


def package(template, script, details, output, surface_maps=None, taskforce=None):
    root=Path(__file__).parent
    page=template.read_text()
    resources=re.search(r'<script type="application/json" id="resources">(.*?)</script>',page,re.S)
    if resources is None:raise ValueError('The base page must include the offline model library.')
    assets=json.loads(resources[1])
    embed_sea_images(assets)
    if surface_maps:
        meta=json.loads((surface_maps/'surface.json').read_text())
        meta['images']={k:'data:image/webp;base64,'+base64.b64encode((surface_maps/v).read_bytes()).decode()
                        for k,v in meta.pop('files').items()}
        meta['grain']='data:image/png;base64,'+base64.b64encode((surface_maps/'surface-grain.png').read_bytes()).decode()
        assets['surfaceFinish']=meta
    assets['models']['watch']=base64.b64encode((details/'watch.glb').read_bytes()).decode()
    for name in ('ship','portrait','wildcat','dauntless','haruna','arashi','nowaki','northampton','hammann'):
        model=details/(name+'.glb')
        if model.exists():assets['models'][name]=base64.b64encode(model.read_bytes()).decode()
    assets['crewVoices']=json.loads((details/'voices/voices.json').read_text())
    assets['watchRoster']=json.loads((details/'watch.json').read_text())
    if taskforce:
        def encoded(path):
            return base64.b64encode(path.read_bytes()).decode()
        assets['models']['yorktown']=encoded(taskforce/'yorktown.glb')
        assets['exhaust']={'ships':json.loads((taskforce/'exhaust.json').read_text()),
                           'tile':'data:image/png;base64,'+encoded(taskforce/'exhaust.png')}
        assets['soundscape']=json.loads((taskforce/'scene_audio.json').read_text())
    page=page[:resources.start(1)]+json.dumps(assets,separators=(',',':'))+page[resources.end(1):]
    if taskforce:
        page=re.sub(r'<button class="card" data-view="yorktown".*?</button>','',page,flags=re.S)
        card='<button class="card" data-view="yorktown" aria-pressed="false"><img alt="" src="data:image/jpeg;base64,'+encoded(taskforce/'yorktown-card.jpg')+'"><span>约克城号</span></button>'
        page=page.replace('<button class="card" data-view="hammann"',card+'<button class="card" data-view="hammann"',1)
    for token,filename,where in [('controls','controls.html','<div id="alignment"'),('style','controls.css','</style>')]:
        begin=f'/*watch-{token}*/' if token=='style' else f'<!--watch-{token}-->'
        end=f'/*end-watch-{token}*/' if token=='style' else f'<!--end-watch-{token}-->'
        page=re.sub(re.escape(begin)+'.*?'+re.escape(end),'',page,flags=re.S)
        if where not in page:raise ValueError('Missing viewer layout anchor')
        page=page.replace(where,begin+(root/filename).read_text()+end+where,1)
    page=page.replace('模型定格供自由观察。黄昏与清晨是为浏览设计的两种光照。','水面舰和潜艇随现场编排自动航行。可暂停、跳转剧情、切换甲板岗位及晨昏光照。')
    page=page.replace('榛名号战列舰、美国海军 SS-168「鹦鹉螺」号、F4F-4 战斗机及 SBD-3 轰炸机','榛名、岚、野分、北安普敦、哈曼与鹦鹉螺，另有日美舰载机')
    if 'id="bellyView"' not in page:
        tag=re.search(r'<button[^>]*id="planView".*?</button>',page)
        if not tag:raise ValueError('Missing aircraft view controls')
        page=page[:tag.end()]+'<button type="button" id="bellyView">仰视</button>'+page[tag.end():]
    ref=(root/'references.html').read_text()
    picture=base64.b64encode((root.parent/'akagi-fleet-comparison.jpg').read_bytes()).decode()
    ref=ref.replace('COMPARISON_IMAGE',picture)
    page=re.sub(r'<!--exterior-refs-->.*?<!--end-exterior-refs-->','',page,flags=re.S)
    page=page.replace('<details><summary>参考资料与开源署名','<!--exterior-refs-->'+ref+'<!--end-exterior-refs--><details><summary>参考资料与开源署名',1)
    page=page.replace('岚号和野分号依据同级舰照片近似复原。','两舰的试航照片见上方逐舰对照。')
    pos=page.rindex('<script>');end=page.index('</script>',pos)
    js=script.read_text().replace('</script','<\\/script')
    page=page[:pos]+'<script>'+js+page[end:]
    output.write_text(page)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('template','script','details','output'):p.add_argument(key,type=Path)
    p.add_argument('--surface-maps',type=Path)
    p.add_argument('--taskforce',type=Path)
    a=p.parse_args();package(a.template,a.script,a.details,a.output,a.surface_maps,a.taskforce)

