"""Generate the fictional watch exchanges with MiniMax Speech HD. The standalone viewer embeds the audio."""
from pathlib import Path
import json
import base64
import hashlib
import time
import requests
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from fleet_provider import minimax_cn_key, minimax_post

MODEL='speech-2.8-hd'
LINES={
 'jp':[('信号、見えたぞ！','看见信号了！','Japanese_SeriousCommander',1.05,-.22),('了解！','收到！','Japanese_LoyalKnight',1.17,.33),
       ('来たぞ！　敵機だあっ！','来了！有飞机！','Japanese_DominantMan',1.18,-.37),('伏せろっ！　伏せろおっ！','趴下！快趴下！','Japanese_SeriousCommander',1.23,.32),
       ('ホースだ！　早く、こっちだっ！','水带！快，拿到这边来！','Japanese_DominantMan',1.16,-.18),('よしっ！　持ったぞおっ！','好！接住了！','Japanese_LoyalKnight',1.2,.42),
       ('全員、無事か？','大家都平安吗？','Japanese_SeriousCommander',1.03,-.27),('ここは無事だ！','这边平安！','Japanese_LoyalKnight',1.12,.26)],
 'us':[('Signal from the bridge!','舰桥来信号了！','English_Diligent_Man',1.05,-.27),('Aye, I see it!','收到，我看见了！','English_Trustworthy_Man',1.1,.35),
       ('PLANES! Right OVERHEAD!','飞机！就在头顶！','English_Gentle-voiced_man',1.1,-.40),('GET DOWN! DOWN!','趴下！趴下！','English_Diligent_Man',1.18,.31),
       ('THE HOSE! Over HERE!','水带！拿到这边来！','English_Trustworthy_Man',1.12,-.23),("GOT IT! HOLD ON!",'接住了！稳住！','English_Gentle-voiced_man',1.18,.38),
       ('Everybody all right?','大家都好吗？','English_Trustworthy_Man',1.03,-.30),("We're all here!",'人都在！','English_Diligent_Man',1.08,.26)]}
TIMES=[1.15,4.15,13.0,16.05,27.10,31.0,41.0,46.0]
def run(args):
    subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
def main(root):
    root.mkdir(exist_ok=True,parents=True)
    key=minimax_cn_key()
    if not key:raise RuntimeError('MiniMax China credentials are required.')
    manifest={}
    for language,lines in LINES.items():
        group=[]
        for i,(line,caption,voice,speed,pan) in enumerate(lines):
            battle=2<=i<=5
            emotion=('neutral','neutral','angry','angry','angry','angry','fearful','neutral')[i]
            performance={2:'(inhale) ',3:'',4:'',5:'(pant) '}.get(i,'')+line
            payload=dict(model=MODEL,text=performance,stream=False,language_boost='Japanese' if language=='jp' else 'English',
                voice_setting=dict(voice_id=voice,speed=speed,pitch=(2 if i in (2,3) else 1) if battle else 0,vol=1.0,emotion=emotion),
                audio_setting=dict(format='mp3',sample_rate=32000,bitrate=128000,channel=1))
            if battle:
                payload['voice_modify']=dict(intensity=-86 if i in (2,3) else -72,timbre=10 if i==2 else -13)
            tag=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:14]
            file=root/(language+str(i)+'.mp3')
            original=root/('minimax-'+tag+'.mp3')
            if not original.exists():
                for attempt in range(3):
                    try:response=minimax_post('t2a_v2',key,payload,70);break
                    except (requests.Timeout,requests.ConnectionError):
                        if attempt==2:raise
                        time.sleep(2*(attempt+1))
                raw=bytes.fromhex(response['data']['audio'])
                if len(raw)<1500:raise ValueError('Incomplete audio for '+language+str(i))
                candidate=original.with_suffix('.tmp');candidate.write_bytes(raw);candidate.replace(original)
            # Keep consonants distinct above wind, with one quiet reflection for the open deck.
            filters='silenceremove=start_periods=1:start_threshold=-55dB,highpass=f=105,lowpass=f=6900,acompressor=threshold=0.14:ratio=2.3:attack=5:release=85,aecho=0.95:0.91:48:0.105,loudnorm=I=-17:TP=-2.0:LRA=7'
            if battle:
                filters=filters.replace('acompressor=','equalizer=f=2150:t=q:w=1.1:g=2.6,acompressor=').replace('I=-17:TP=-2.0','I=-14.5:TP=-1.8')
            run(['ffmpeg','-nostdin','-v','error','-y','-i',str(original),'-af',filters,'-ar','32000','-ac','1','-codec:a','libmp3lame','-b:a','96k',str(file)])
            group.append(dict(at=TIMES[i],pan=pan,text=line,caption=caption,provider='MiniMax',model=MODEL,voice=voice,emotion=emotion,delivery='shout' if battle else 'spoken',
                              audio='data:audio/mpeg;base64,'+base64.b64encode(file.read_bytes()).decode()))
            print(language,i+1,voice,MODEL,flush=True)
        manifest[language]=group
    (root/'voices.json').write_text(json.dumps(manifest,separators=(',',':'),ensure_ascii=False))
if __name__=='__main__':main(Path(sys.argv[1]))

