import {displayText} from '../i18n/translate.mjs';
import {atmo,setOceanLight} from './ocean-light.js';
import {wideHeaveFollow} from './voyage.js';
import {bindParts,partControls} from '../exhibit-parts.mjs';
import {closeups} from '../fleet-lenses.mjs';
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {OrbitControls} from '../../runtime/vendor/fleet-three.mjs';
import {fleetModel, sailingModel, readFleetData} from '../fleet-assets.mjs';
import {loadOcean, lightFleetMaterials, EXHIBIT_SCALE} from '../fleet-ocean.mjs';
import {chapters,chapterAt,cycleSeconds,createFleet,stations,hullLength} from './playback.js';
import {fleetSound} from './sea_sound.js';
import {submarineSound} from './sub_audio.js';
import {deckVoices} from './voices.js';
import {bindAirDrive} from './air_drive.js';
import {flyExhibit,restExhibit,soloEngine} from './solo_flight.js';
import {setFlagTime,flagCenter,flagLens} from './flag_wind.js';
import {bowStations} from './bow_spray.js';
import {seaMist} from './sea_mist.js';
import {gunDeck,gunLens} from './gun_deck.js';
import {gunDisplay} from './gun_display.js';
import {shellCamera} from './shell_camera.js';
import {onModelTap,pickModel} from './model_pick.js';

const $=id=>document.getElementById(id);
function openExhibit([resources,catalog]) {
 let ocean,mist,gunEffects,impactCamera,insetSky,insetSea;
 const impactInset=$('impactInset'),screenMark=new T.Vector3();
 const gunControl=$('gunDemo'),flightLabel=$('deckFlightLabel');
 const phases={spin:'启动',wait:'等待跑道',taxi:'滑行',lineup:'对正跑道',roll:'加速滑跑',rotate:'舰艏抬头',climb:'离舰爬升',
   orbit:'绕舰飞行',hold:'等待甲板',approach:'舰艉进场',touchdown:'主轮着舰',arrest:'挂索减速',
   release:'脱钩收索',parking:'滑回机位',spotting:'倒推入位',parked:'停稳'};
 const leaveFlight=$('leaveFlight');
 let trackedFlight=null,deckCamera=null,transition=null,chaseAuto=false;
 const flightFocus=new T.Vector3(),lastFlightFocus=new T.Vector3(),chaseOffset=new T.Vector3();
 const canvas=$('viewport'),stage=$('stage');
 const modelView=$('modelView'),wallpaper=$('wallpaper'),enterModel=$('enterModel');
 const showWallpaper=$('showWallpaper');
 const cloudToggle=$('cloudCover');
 let cloudsOn=true;
 let bootStarted=false;
 let dirty=true;
 function invalidate(){dirty=true;}
 const presets={
 lst1:{name:'LST-1 坦克登陆舰',latin:'USS LST-1  /  DECEMBER 1942',desc:'独立的 1942 年舰型展项。参考 12 月完工时的原照，展示低平的装载甲板、舰艏双开门和艉部舰桥。',group:'lst1',eye:[-50,30,111],aim:[0,3,0],fov:35,shadow:68},
 yorktown:{name:'约克城号航空母舰',latin:'USS YORKTOWN  /  CV-5',desc:'由右舷望向舰岛和宽大的烟囱。深蓝色木甲板上有三部升降机，待飞的舰载机沿一侧停放。',group:'yorktown',eye:[128,57,220],aim:[5,13,0],fov:36,shadow:148},
 arashi:{"name": "岚号护航驱逐舰", "latin": "IJN ARASHI", "desc": "阳炎型。绕到舰艏前方，可看见抬高的艏楼、前炮塔和两座不同大小的烟囱。", "group": "arashi", "eye": [79, 30, 116], "aim": [1, 6, 0], "fov": 36, "shadow": 78},
 nowaki:{"name": "野分号护航驱逐舰", "latin": "IJN NOWAKI", "desc": "与岚号同属阳炎型。舰艉的两座层叠炮位和后桅从侧后方看得最清楚。", "group": "nowaki", "eye": [-80, 29, 113], "aim": [-2, 6, 0], "fov": 36, "shadow": 78},
 northampton:{"name": "北安普敦号重巡洋舰", "latin": "USS NORTHAMPTON  /  CA-26", "desc": "前后桅楼和双烟囱之间是舰载艇与吊臂。前部两座层叠炮塔构成舰艏的侧影。", "group": "northampton", "eye": [114, 40, 174], "aim": [3, 9, 0], "fov": 36, "shadow": 108},
 hammann:{"name": "哈曼号驱逐舰", "latin": "USS HAMMANN  /  DD-412", "desc": "单烟囱、低矮的后甲板和开放式枪位。放大后可看见舷窗、梯子及戴钢盔的甲板人员。", "group": "hammann", "eye": [70, 28, 100], "aim": [1, 6, 0], "fov": 36, "shadow": 66},
 devastator:{"name": "TBD-1 蹂躏者", "latin": "DOUGLAS  /  TBD-1 DEVASTATOR", "desc": "机腹带一枚鱼雷。观察串列座舱的玻璃框，再从上方比较左右机翼的波纹蒙皮。", "group": "devastator", "eye": [15, 7, 20], "aim": [-0.15, 0, 0], "fov": 29, "shadow": 13},

  ship:{name:'航行中的赤城号',latin:'IJN AKAGI',desc:'沿右舷绕行，可以看到下弯烟囱、飞行甲板和船尾拖出的航迹。',group:'carrier',eye:[116,47,215],aim:[15,9,0],fov:37,shadow:150},
  deck:{name:'飞行甲板',latin:'AKAGI  /  FLIGHT DECK',desc:'十四架舰载机停在木质甲板上，可放大查看座舱、轮挡和甲板班组。',group:'carrier',eye:[-20.5,33.75,18.6],aim:[-71,21.3,-.3],fov:36,shadow:65},
  funnel:{name:'右舷烟囱',latin:'AKAGI  /  STARBOARD',desc:'下弯烟道的出口积有烟炱。往下看，舷窗下留有雨水带出的锈痕。',group:'carrier',eye:[22,16.7,52],aim:[9,13.9,16],fov:36,shadow:48},
  lookout:{name:'举镜的瞭望员',latin:'AKAGI  /  DECK CREW',desc:'绕到侧面，能看清双手环握镜筒的姿态、目镜和白色水兵帽。',group:'carrier',eye:[15.23,22.19,9.50],aim:[13.925,21.97,9.29],fov:31,shadow:2.7},
  sub:{name:'鹦鹉螺号潜艇',latin:'USS NAUTILUS  /  SS-168',desc:'在水下绕行，查看指挥塔围壳、潜望镜、甲板和艉部舵面。',group:'sub',eye:[63,20,97],aim:[6,2,0],fov:37,shadow:72},
  midway:{name:'中途岛环礁',latin:'MIDWAY  /  JUNE 1942',desc:'沙岛、东岛与两者之间的斯皮特岛。',group:'carrier'},
  haruna:{name:'榛名号战列舰',latin:'IJN HARUNA',desc:'沿舷侧可辨认塔式舰桥、两座烟囱和后部三脚桅。放大可见舷窗、救生艇和甲板栏杆。',group:'haruna',eye:[106,45,191],aim:[14,10,0],fov:36,shadow:129},
  wildcat:{name:'F4F-4 野猫',latin:'GRUMMAN  /  F4F-4 WILDCAT',desc:'单座舰载战斗机。旋转机身，查看短翼、星形发动机罩和机翼上的美军星徽。',group:'wildcat',eye:[13.8,6.8,16.5],aim:[-.25,.04,0],fov:24,shadow:10},
  dauntless:{name:'SBD-3 无畏',latin:'DOUGLAS  /  SBD-3 DAUNTLESS',desc:'双座舰载俯冲轰炸机。红色镂孔减速板和后座座舱在侧后方尤为清楚。',group:'dauntless',eye:[-12.2,7.9,18.9],aim:[-.35,.05,0],fov:24,shadow:10},
  zero:{name:'零式舰上战斗机二一型',latin:'MITSUBISHI  /  A6M2 MODEL 21',desc:'细长的后机身、圆弧翼尖和短座舱盖。俯视可沿机身中线比较左右翼。',group:'zero',eye:[13.4,6.6,16.7],aim:[-.25,.06,0],fov:24,shadow:10},
  val:{name:'九九式舰上轰炸机',latin:'AICHI  /  D3A1 MODEL 11',desc:'椭圆翼、串列双座舱和带整流罩的固定起落架，是这架九九式的识别特征。',group:'val',eye:[15,6.8,19],aim:[-.38,-.08,0],fov:25,shadow:11}
 };
 // In offline editions these entries are getters over large data blocks.
 // Menu availability only needs their keys.
 const hasModel=key=>Object.hasOwn(catalog.models,key);
 const hasAddition=key=>catalog.exhibitAdditions&&Object.hasOwn(catalog.exhibitAdditions,key);
 if(!hasModel('lst1')){delete presets.lst1;document.querySelector('[data-view="lst1"]')?.remove();}
 const spans={devastator:15.24,wildcat:11.58,dauntless:12.65,zero:12.0,val:14.37};
 // Eye offsets from the pilot's face, in each airframe's axes (nose, up, starboard).
 const cockpitEyes={
  zero:[.79,.08,.85],
  val:[.52,.067,1.01],
  wildcat:[.49,.20,1.04],
  dauntless:[.36,.48,.98],
  devastator:[.57,.35,.94],
 };
 const groups=new Map(), V=(array)=>new T.Vector3(...array);
 let renderer,scene,camera,orbit,sea,sky,sun,hemisphere,fill,epoch=0,seaOn=true,auto=false,failed=false,rendered=false,uniforms;
 const query=new URLSearchParams(location.search);
 const requested=query.get('ship');
 let focusKey=Object.hasOwn(presets,requested)?requested:(hasModel('yorktown')?'yorktown':'ship'),weather=focusKey==='yorktown'?'dawn':'dusk';
 const deckAudio=deckVoices(resources.crewVoices,$('deckSound'),$('voiceCaption'));
 const bed=fleetSound(resources.soundscape,$('seaBed'),$('fleetScore'));
 const detailAssets=new Set(Object.keys(catalog.models).filter(k=>k.startsWith('detail_')));

 let detailKey=null,subSurface=false,cockpitActive=false;
 const partMenu=partControls($('partSelect'),$('partTravel'),reframe=>{
  if(!currentGroup)return;
  if(reframe){
    stopTracking(false);clearGunDemo();detailKey=null;crewClose=portrait=overview=false;
    if(spans[focusKey]&&partMenu.key)restExhibit(currentGroup);
    controls();updateWorld();cameraHome();
  }
  renderer.shadowMap.needsUpdate=true;paint();
 });
 function activeRig(){
  if(shoreClose)return shoreLenses[shoreLens].date?currentGroup?.userData.shoreParts:null;
  return currentGroup?.userData.vessels?.get(presets[focusKey].group)?.userData.parts??currentGroup?.userData.parts;
 }
 const subUnder=()=>focusKey==='sub'&&!subSurface;
 const sternCutaway=()=>partMenu.key==='rudder'&&!spans[focusKey]||['aftPlanes','bowPlanes','screws'].includes(partMenu.key);

 const seaDetail=document.getElementById('seaDetail');
 const detailLenses=new Map();
 function closeLens(key,group){
  if(key==='yorktown'&&currentGroup?.userData.deckLaunch)return currentGroup.userData.deckLaunch.crewLens(closeups.yorktown);
  if(key==='gun')return gunLens(gunDeck(viewAnchor(),group).featured);
  if(key!=='bowfoam'&&key!=='windflag')return closeups[key];
  const id=key+'/'+group;
  if(!detailLenses.has(id)){
    if(key==='bowfoam'){
      const [x]=bowStations[group].sections[1];
      const big=['carrier','yorktown','haruna','northampton'].includes(group);
      detailLenses.set(id,{aim:[x,1.4,0],eye:[x+(big?31:19),big?7:4.8,big?11:7],fov:36,shadow:25,
        title:'舰艏浪花',desc:'从舰艏斜前方可以同时观察左右舷。船身压向迎面的浪峰时，两舷的飞沫随之升起。'});
    }else{
      detailLenses.set(id,flagLens(group));
    }
  }
  return detailLenses.get(id);
 }
 const underwayEdition=Boolean(catalog.airWearModels||catalog.airWear);
 if(underwayEdition&&!$('airEngine')){
  const button=document.createElement('button');button.id='airEngine';button.type='button';$('bellyView').after(button);
 }
 const airEngine=$('airEngine'),sternDrive=$('sternDrive');
 const subAudioButton=document.createElement('button');
 subAudioButton.id='subAudio';subAudioButton.type='button';subAudioButton.hidden=true;
 subAudioButton.title='潜航播放时可听电机、水流和艇壳声';
 (sternDrive||$('playStory')).after(subAudioButton);
 const subSound=submarineSound(subAudioButton);
 if(airEngine)airEngine.hidden=!underwayEdition;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const dock=$('dock'),dockSub=$('dockSub'),dockSubItems=$('dockSubItems'),dockSubLabel=$('dockSubLabel');
 const dockCards=[...dock.querySelectorAll('button')];
 const subCards=dockSubItems?[...dockSubItems.querySelectorAll('.card')]:[];
 let lastDockOwner='';
 const ownerOf=new Map(),kidsOf=new Map();
 for(const card of subCards){
  const parent=card.dataset.parent;
  if(!kidsOf.has(parent))kidsOf.set(parent,[]);
  kidsOf.get(parent).push(card);
  if(card.dataset.view)ownerOf.set(card.dataset.view,parent);
 }
 // The dock lists the ships and the island. A carrier keeps its own detail views in the row below.
 function syncDock(){
  const owner=ownerOf.get(focusKey)??focusKey;
  const kids=kidsOf.get(owner)??[];
  const live=kids.filter(card=>!card.disabled);
  const kidActive=live.some(card=>card.dataset.detail&&card.dataset.detail===detailKey);
  for(const card of dockCards){
   const isOwner=card.dataset.view===owner;
   const pressed=card.dataset.view===focusKey&&!(isOwner&&kidActive);
   card.setAttribute('aria-pressed',String(pressed));
   card.classList.toggle('is-owner',isOwner&&!pressed);
  }
  for(const card of subCards){
   card.hidden=!kids.includes(card);
   card.setAttribute('aria-pressed',String(card.dataset.view===focusKey||(!!card.dataset.detail&&card.dataset.detail===detailKey)));
  }
  if(dockSub)dockSub.hidden=!live.length;
  if(dockSubLabel)dockSubLabel.textContent=dockCards.find(card=>card.dataset.view===owner)?.dataset.groupName??'';
  const ownerCard=dockCards.find(card=>card.dataset.view===owner);
  $('viewIndex').textContent=(dockCards.indexOf(ownerCard)+1)+' / '+dockCards.length;
  if(owner!==lastDockOwner){
   lastDockOwner=owner;
   ownerCard?.scrollIntoView({block:'nearest',inline:'nearest',behavior:reduced?'instant':'smooth'});
  }
 }
 const shellView=shellCamera(reduced);
 const engineSound=soloEngine(resources.soundscape);
 const soloAvailable=underwayEdition&&Object.hasOwn(resources.soundscape||{},'propeller');
 let flightMode=!reduced,flightTime=0,flightPower=.95,engineAudible=true;
 let propClock=0,propRunning=!reduced;
 let modeButton,soundButton;
 function button(id,label){const b=document.createElement('button');b.id=id;b.type='button';b.textContent=label;return b;}
 const cockpitButton=button('cockpitView','座舱');
 cockpitButton.title='座舱近景';cockpitButton.hidden=true;
 $('alignment').append(cockpitButton);
 if(soloAvailable){
  const alignment=$('alignment'),views=document.createElement('div'),flightRow=document.createElement('div');
  views.className='solo-views';flightRow.className='solo-transport';
  for(const id of ['headOn','sideView','planView','bellyView','cockpitView'])views.append($(id));
  modeButton=button('soloFlightMode','飞行模式');soundButton=button('soloEngineSound','关闭引擎声');
  modeButton.title='切换飞行与静态观察';soundButton.title='切换发动机声音';
  flightRow.append(modeButton,airEngine,soundButton);alignment.append(flightRow,views);
  alignment.classList.add('solo-controls');alignment.setAttribute('aria-label','飞机飞行与观察');
 }
 let playing=!reduced, elapsed=0, crewClose=false, overview=false, displayChapter=-1;
 const previousFocus=new T.Vector3();let stationShift=0, shoreClose=false, portrait=false;
 const shoreLenses={
  overview:{aim:[0,2,15],eye:[73,306,522],fov:48,shadow:352,title:'中途岛环礁',
    desc:'沙岛在西，东岛有三条交叉跑道，两岛之间是低矮的斯皮特岛。'},
  sand:{aim:[-113,3,-31],eye:[4,63,-148],fov:42,shadow:138,title:'沙岛 · 水上机基地',
    desc:'滨海机库和下水坡道朝向潟湖，岸上可辨认通讯与勤务设施。'},
  east:{aim:[177,3,59],eye:[101,138,275],fov:44,shadow:191,title:'东岛 · 三条跑道',
    desc:'三条沥青跑道在低平岛面交错，周边有简易机棚、土堤和勤务区。'},
  shelter:{aim:[-253,3,45],eye:[-191,25,3],fov:33,shadow:55,title:'沙岛 · 防护设施',
    desc:'低矮的混凝土掩体、覆土库房与沙袋按遗存类型安排。'},
 };
 if(hasAddition('midway')){
  shoreLenses.reinforcement={aim:[-29,5,-85],eye:[93,77,-243],fov:39,shadow:136,title:'沙岛 · 五月增援',
    desc:'1942 年 5 月 26 日，飞机运输舰小鹰号抵达中途岛。潟湖里的木质小艇和停泊位置按展览构图安排。',date:'MIDWAY / 26 MAY 1942'};
  shoreLenses.reinforcementBoats={aim:[-38,2,-94],eye:[-21,22,-57],fov:42,shadow:48,title:'沙岛 · 近岸小艇',
    desc:'在码头外侧看两艘同期样式的木质小艇，远处是小鹰号的装卸吊架。',date:'MIDWAY / 26 MAY 1942'};
 }
 let shoreLens='overview';
 const midwayDetail=document.createElement('select');
 midwayDetail.id='midwayDetail';
 midwayDetail.setAttribute('aria-label','中途岛观察角度');
 for(const [id,lens] of Object.entries(shoreLenses))midwayDetail.add(new Option(lens.title,id));
 midwayDetail.hidden=true;
 $('midwayView').after(midwayDetail);
 const previousLead=new T.Matrix4(),deltaMatrix=new T.Matrix4(),translation=new T.Vector3();
 const focusVector=new T.Vector3(),lightDelta=new T.Vector3();
 const scenarioSelect=$('chapter'),playControl=$('playStory'),stationControl=$('crewClose');
 const landingDetail=$('landingDetail');
 const canPlay=()=>!!currentGroup?.userData.update;
 const isClose=()=>!!partMenu.key||crewClose||cockpitActive||!!detailKey||['lookout','deck','funnel'].includes(focusKey);
 function viewAnchor(){
  const state=currentGroup?.userData;
  if(shoreClose)return state?.shore;
  if(detailKey==='yorktownAir')return state?.bomberGroup;
  return state?.vessels?.get(presets[focusKey].group);
 }
 function localLens(){
  const preset=presets[focusKey];
  if(cockpitActive)return currentGroup.userData.cockpitLens;
  if(partMenu.key){
    const focus=activeRig()?.lens(partMenu.key,viewAnchor()||currentGroup);
    if(focus)return focus;
  }
  if(focusKey==='sub'&&!detailKey)return subSurface ?
    {...preset,aim:[4,4,0],eye:[61,15,96]} : {...preset,eye:[-70,17,99]};
  if(detailKey)return closeLens(detailKey,preset.group);
  if(shoreClose)return shoreLenses[shoreLens];
  if(portrait){
    const row=resources.watchRoster[preset.group].find(r=>r.role.endsWith('_radio'));
    const ang=row.heading*Math.PI/180;
    const x=row.x,y=row.z+1.38*row.scale,z=-row.y;
    return {aim:[x,y,z],eye:[x+1.56*Math.cos(ang)-.48*Math.sin(ang),y+.18,z-1.56*Math.sin(ang)-.48*Math.cos(ang)],fov:31,shadow:2.1};
  }
  if(crewClose&&stations[preset.group]){
    const rows=resources.watchRoster[preset.group];
    const post=stations[preset.group];
    const row=chapterAt(elapsed)===2?rows.find(r=>r.role.endsWith('_hose')):rows.find(r=>Math.abs(r.x-post[0])<.05);
    const x=row.x,y=row.y;
    const height=(row?.z??6)+.90;
    const s=Math.sign(y);
    return {aim:[x,height,-y],eye:[x+4.0,height+2.0,-y-6.7*s],fov:37,shadow:9};
  }
  if(overview&&preset.group==='yorktown')return {aim:[-121,5,-173],eye:[210,275,526],fov:43,shadow:325};
  if(overview&&preset.group==='carrier')return {aim:[-55,5,-96],eye:[130,186,287],fov:44,shadow:230};
  return preset;
 }
 function controls(){
  const ready=!!uniforms&&stage.dataset.active===focusKey;
  cockpitButton.hidden=!ready||!spans[focusKey]||!currentGroup?.userData.cockpitLens;
  for(const el of [playControl,scenarioSelect,stationControl,$('deckSound'),$('fleetWide'),$('midwayView'),$('portraitView')])el.disabled=!ready;
  const active=presets[focusKey],surface=Object.hasOwn(stations,active.group);
  const submerged=active.group==='sub';
  partMenu.bind(ready&&!failed&&!trackedFlight&&!shellView.shot&&!(currentGroup?.userData.deckLaunch?.active.length&&['ship','yorktown'].includes(focusKey))?activeRig():null);
  $('subMedium').hidden=!submerged;
  $('subMedium').textContent=subSurface?'水下观察':'水面观察';
  $('subMedium').setAttribute('aria-pressed',String(subSurface));
  if(gunControl){
    const hull=currentGroup?.userData.vessels?.get(active.group);
    gunControl.hidden=!ready||failed||shoreClose||!!trackedFlight||!hull||!gunDeck(hull,active.group);
    gunControl.textContent=(shellView.shot||detailKey==='gun')?'开炮':'舰炮演示';
    gunControl.title=(shellView.shot||detailKey==='gun')?'演示当前炮位':'靠近炮位，点击舰炮演示开炮';
  }
  if(landingDetail){
    landingDetail.hidden=failed||focusKey!=='lst1';
    landingDetail.disabled=!ready;
    landingDetail.value=focusKey==='lst1'?(detailKey??''):'';
  }
  if(seaDetail){
     seaDetail.hidden=shoreClose||!(surface||active.group==='yorktown');
     seaDetail.disabled=!ready;
     seaDetail.options[2].disabled=!flagCenter(active.group);
     seaDetail.value=detailKey==='bowfoam'||detailKey==='windflag'?detailKey:'';
  }
  const hasDetail=detailAssets.has('detail_'+(active.group==='carrier'?'ship':active.group));
  $('detailView').hidden=shoreClose||!hasDetail;$('detailView').disabled=!ready;
  $('detailView').textContent=detailKey===active.group?'返回全舰':active.group==='yorktown'?'甲板作业':'细节近景';
  $('detailView').setAttribute('aria-pressed',String(detailKey===active.group));
  $('forecastleView').hidden=!hasDetail||active.group!=='yorktown';$('forecastleView').disabled=!ready;
  $('forecastleView').setAttribute('aria-pressed',String(detailKey==='forecastle'));
  const hasIsland=Boolean(hasAddition('detail_yorktown'));
  const hasBombers=ready&&Boolean(currentGroup?.userData.bomberGroup);
  for(const card of subCards){
   if(!card.dataset.detail)continue;
   card.disabled=card.dataset.detail==='yorktownAir'?!hasBombers:!hasIsland;
  }
  $('story').hidden=failed||(!surface&&!['sub','lst1','yorktown'].includes(active.group));
  playControl.textContent=playing?'暂停':'播放';
  playControl.setAttribute('aria-label',(playing?'暂停':'播放')+(submerged?'潜航':'海上场景'));
  subAudioButton.hidden=!submerged||!subSound.available;
  subAudioButton.disabled=!ready;
  scenarioSelect.hidden=submerged||shoreClose||focusKey==='lst1';
  $('seaBed').hidden=submerged||focusKey==='lst1';
  $('fleetScore').hidden=submerged||focusKey==='lst1';
  stationControl.hidden=shoreClose||!surface;stationControl.textContent=crewClose?'返回全舰':'甲板岗位';
  stationControl.setAttribute('aria-pressed',String(crewClose));
  $('fleetWide').hidden=shoreClose||!['ship','yorktown'].includes(focusKey);
  $('fleetWide').setAttribute('aria-pressed',String(overview));
  if(sternDrive){
    sternDrive.hidden=!underwayEdition||active.group!=='sub';
    sternDrive.setAttribute('aria-pressed',String(detailKey==='stern'));
  }
  if(airEngine&&underwayEdition){
    airEngine.setAttribute('aria-pressed',String(propRunning));
    airEngine.textContent=soloAvailable&&flightMode?(propRunning?'暂停飞行':'继续飞行'):(propRunning?'暂停螺旋桨':'转动螺旋桨');
    airEngine.disabled=!ready;
  }
  if(soloAvailable){
    const onPlane=Boolean(spans[focusKey]);
    if(onPlane)stage.dataset.soloMode=flightMode?(propRunning?'flight':'paused'):'inspect';
    else delete stage.dataset.soloMode;
    modeButton.textContent=flightMode?'静态检视':'进入飞行';
    modeButton.setAttribute('aria-pressed',String(flightMode));modeButton.disabled=!ready;
    soundButton.textContent=engineAudible?'关闭引擎声':'开启引擎声';
    soundButton.disabled=!ready||!flightMode;soundButton.setAttribute('aria-pressed',String(engineAudible));
  }
  $('deckSound').hidden=shoreClose||submerged||focusKey==='lst1'||!deckAudio.available;
  $('midwayView').hidden=focusKey!=='ship'||crewClose;
  $('midwayView').textContent=shoreClose?'返回赤城':'中途岛';
  $('midwayView').setAttribute('aria-pressed',String(shoreClose));
  midwayDetail.hidden=!shoreClose||!hasModel('midway');
  midwayDetail.disabled=!ready;
  midwayDetail.value=shoreLens;
  $('portraitView').hidden=!crewClose;
  $('portraitView').textContent=portrait?'岗位全景':'人物特写';
  $('portraitView').setAttribute('aria-pressed',String(portrait));
  const chapter=chapterAt(elapsed);
  if(chapter!==displayChapter){scenarioSelect.selectedIndex=chapter;displayChapter=chapter;}
  if(detailKey){
    const lens=closeLens(detailKey,active.group);$('title').textContent=lens.title;$('desc').textContent=lens.desc;
  }else if(shoreClose){
    const lens=shoreLenses[shoreLens];
    $('title').textContent=lens.title;$('desc').textContent=lens.desc;
    $('latin').textContent=lens.date||presets.midway.latin;
  }else if(portrait){
    $('title').textContent='甲板通信员';$('desc').textContent='拖动可绕看听筒、领口、面部和握持姿势。';
  }else if(crewClose){
    const name=active.group==='carrier'?'赤城号':active.name.split('号')[0]+'号';
    $('title').textContent=name+(chapter===2?' · 损管班':' · 甲板值更');
    $('desc').textContent=chapter===2?'水带班正在接管和喷水，旁边的水手运送器材。':'可近看持旗通信、举镜瞭望、沙包缝线和甲板磨痕。';
  }else if(overview){
    const us=active.group==='yorktown';$('title').textContent=us?'约克城与哈曼':'赤城与护航编队';$('desc').textContent=us?'约克城与护航的哈曼同向航行。两舰的间距为展示取景所设。':'岚、野分与榛名随赤城缓缓改变航向。';
  }else{
    $('title').textContent=active.name;
    let hint='';
    if(spans[focusKey]&&underwayEdition)hint=' 点击螺旋桨可'+(propRunning?'暂停。':'继续转动。');
    else if(gunControl&&!gunControl.hidden)hint=' 点击炮位可开炮。';
    $('desc').textContent=subSurface&&focusKey==='sub'?'从水面看围壳的前缘、甲板木板与泄水孔。':active.desc+hint;
  }
  if(leaveFlight)leaveFlight.hidden=!trackedFlight&&!shellView.shot;
  if(shellView.shot){
    $('title').textContent=shellView.shot.gun.name+' · 炮弹跟拍';
    $('desc').textContent='落水后自动回到开炮前的视角。';
  }else if(trackedFlight){
    $('title').textContent=trackedFlight.slot.label;
    $('desc').textContent='拖动可绕着飞机看，滚轮可拉近。点另一架可切换跟拍。';
  }else if(currentGroup?.userData.deckLaunch&&!shoreClose&&(!detailKey||['yorktown','carrier'].includes(detailKey)))$('desc').textContent+=' 点甲板上的飞机即可放飞并跟拍。';
  syncDock();
 }
 function getGroup(key){
  if(!groups.has(key)){
   const promise=(async()=>{
    let group;
    if(key==='sub'||key==='yorktown'||stations[key]){
      group=await createFleet(key,underwayEdition?sailingModel:fleetModel,resources.watchRoster,resources.exhaust,
        {underwayEdition,models:catalog.models,onTexture:invalidate});
    }else{
      group=new T.Group();group.add((await fleetModel(key)).clone(true));
      const extendedGear=group.getObjectByName('DeckGear');
      if(extendedGear)extendedGear.visible=false;
      if(key==='lst1'){
        const bow={};
        group.traverse(node=>{
          if(node.userData.name==='LST-1 Bow Closed')bow.closed=node;
          if(node.userData.name==='LST-1 Bow Open')bow.open=node;
        });
        if(bow.closed&&bow.open)group.userData.landingBow=bow;
      }
      group.userData.parts=bindParts(group);
      if(spans[key]){
        group.userData.soloNose=new T.Vector3();
        group.traverse(node=>{
          if(node.userData.crewRole!=='pilot')return;
          // The crew rig is authored at the neck, facing the nose (+X).
          const aim=node.getWorldPosition(new T.Vector3());
          aim.y+=.125;
          group.userData.cockpitLens={aim:aim.toArray(),eye:aim.clone().add(V(cockpitEyes[key])).toArray(),fov:30,shadow:2.25};
        });
      }
    }
    if(underwayEdition)group.userData.turnProps=bindAirDrive(group,{includeDeck:!group.userData.deckLaunch});
    return group;
   })();
   groups.set(key,promise.catch(error=>{groups.delete(key);throw error;}));
  }
  return groups.get(key);
 }
 function updateWorld(){
  stage.dataset.weather=weather;
  for(const b of document.querySelectorAll('[data-light]'))b.setAttribute('aria-pressed',String(b.dataset.light===weather));
  if(!uniforms)return;
  const t=atmo[weather],p=presets[focusKey],under=subUnder()||sternCutaway(),air=Object.hasOwn(spans,p.group);
  setOceanLight(uniforms,t,under);
  sky.visible=under||seaOn;sea.visible=!under&&!sternCutaway()&&seaOn;sea.position.y=air?-73:0;
  scene.background=new T.Color(under?0x194750:0x424b53);
  scene.fog.color.setHex(under?0x25545b:t.fog);scene.fog.density=under?.0042:.00054;
  const lens=localLens(),aim=V(lens.aim),size=trackedFlight?28:lens.shadow;
  const anchor=viewAnchor();if(trackedFlight)trackedFlight.model.getWorldPosition(aim);else if(anchor)aim.applyMatrix4(anchor.matrixWorld);const aligned=camera.isOrthographicCamera&&air;const underside=aligned&&camera.position.y<orbit.target.y;
  sun.shadow.intensity=air?.42:.84;
  sun.target.position.copy(aim);sun.target.updateMatrixWorld();
  sun.position.copy(aim).addScaledVector(under?V([-.35,1,.28]).normalize():aligned?V([.59,underside?-.89:.89,0]).normalize():uniforms.sunDir.value,Math.max(size*2.3,45));
  sun.color.setHex(under?(weather==='dusk'?0xfad2a5:0xcbeaf4):t.key);sun.intensity=aligned?1.9:under?2.8:2.82;
  hemisphere.color.setHex(under?0xb9e2e8:t.hemi);
  hemisphere.groundColor.setHex(under?0x375f69:air?0x4c5d63:t.ground);
  hemisphere.intensity=under?1.32:aligned?1.42:1.18;
  fill.color.setHex(under?0xbbd7e0:t.fill);fill.intensity=under?1.85:aligned?1.42:weather==='dawn'?.74:.64;
  fill.target.position.copy(aim);fill.position.copy(aim).add(aligned?V([145,underside?-160:160,2]):V([163,130,149]));
  const s=sun.shadow.camera;s.left=s.bottom=-size;s.right=s.top=size;s.near=.1;s.far=Math.max(120,size*5.5);s.updateProjectionMatrix();
  sun.shadow.normalBias=Math.max(.00035,size*.00042);sun.shadow.bias=-.00015;renderer.shadowMap.needsUpdate=true;
  $('sea').hidden=under;$('sea').setAttribute('aria-pressed',String(seaOn));
  orbit.maxPolarAngle=sea.visible&&!air?Math.PI*.511:Math.PI-.012;
 }
 let perspective,ortho,orthoHeight=8;
 function fitOrtho(){
  const aspect=stage.clientWidth/Math.max(1,stage.clientHeight);
  const half=orthoHeight*.5;
  ortho.left=-half*aspect;ortho.right=half*aspect;ortho.top=half;ortho.bottom=-half;
  ortho.updateProjectionMatrix();
 }
 function inspectAircraft(axis){
  if(!spans[focusKey]||!rendered||stage.dataset.active!==focusKey)return;
  if(axis==='cockpit'&&!currentGroup.userData.cockpitLens)return;
  partMenu.clear();
  if(soloAvailable){
    flightMode=false;propRunning=false;engineSound.clear();restExhibit(currentGroup);
    sea.position.y=-73;controls();
  }
  auto=false;orbit.autoRotate=false;$('rotate').setAttribute('aria-pressed','false');
  if(axis==='cockpit'){cameraHome(true);paint();return;}
  cockpitActive=false;
  const span=spans[focusKey],aspect=stage.clientWidth/stage.clientHeight;
  orthoHeight=(axis==='plan'||axis==='belly')?Math.max(span*1.08,span*1.22/aspect):Math.max(span*.61,span*1.22/aspect);
  if(!ortho)ortho=new T.OrthographicCamera(-10,10,10,-10,.02,30000);
  camera=ortho;orbit.object=camera;camera.zoom=1;fitOrtho();
  const aim=new T.Vector3(-.3,.02,0);
  orbit.target.copy(aim);const dist=span*2.1;
  const direction=axis==='front'?[1,0,0]:axis==='plan'?[-.000003,1,0]:axis==='belly'?[-.000003,-1,0]:[0,0,1];
  camera.position.copy(aim).addScaledVector(V(direction),dist);
  orbit.update();updateWorld();paint();
 }
 function followFlight(flight){
  stopShellTracking();
  if(trackedFlight===flight||!currentGroup?.userData.deckLaunch?.active.includes(flight))return;
  const hull=currentGroup.userData.vessels.get(currentGroup.userData.primary);
  if(!deckCamera){
    deckCamera={hull,eye:hull.worldToLocal(camera.position.clone()),aim:hull.worldToLocal(orbit.target.clone()),fov:camera.fov,auto};
    auto=false;$('rotate').setAttribute('aria-pressed','false');
  }
  trackedFlight=flight;chaseAuto=true;
  const openSide=hull.name==='carrier'?1:-1;
  chaseOffset.set(-19,12,openSide*22).applyAxisAngle(T.Object3D.DEFAULT_UP,hull.rotation.y)
    .multiplyScalar(Math.max(1,.98/camera.aspect));
  transition={eye:camera.position.clone(),aim:orbit.target.clone(),fov:camera.fov,age:0};
  orbit.autoRotate=false;clearHover();
  updateFlightCamera(reduced?1:0);
  controls();updateWorld();orbit.update();paint();
 }
 function stopTracking(restore){
  if(!trackedFlight)return;
  const saved=deckCamera;
  trackedFlight=deckCamera=transition=null;
  if(restore){
    auto=saved.auto;$('rotate').setAttribute('aria-pressed',String(auto));
    camera.position.copy(saved.hull.localToWorld(saved.eye));
    orbit.target.copy(saved.hull.localToWorld(saved.aim));
    camera.fov=saved.fov;camera.updateProjectionMatrix();orbit.update();
  }
  controls();updateWorld();
 }
 const hullCenter=new T.Vector3(),cameraArm=new T.Vector3();
 function frameCircuit(flight,dt){
  const hull=deckCamera.hull,side=hull.name==='carrier'?1:-1;
  const scale=Math.max(1,.98/camera.aspect);
  hull.getWorldPosition(hullCenter);
  const azimuth=flight.airborne&&flight.phase!=='approach'?
    Math.atan2(flightFocus.z-hullCenter.z,flightFocus.x-hullCenter.x):
    Math.atan2(side*22,-19)-hull.rotation.y;
  // Ease around the subject instead of cutting across it during the base turn.
  cameraArm.subVectors(camera.position,orbit.target);
  const angle=Math.atan2(cameraArm.z,cameraArm.x),diff=azimuth-angle;
  const blend=1-Math.exp(-dt*1.65);
  const next=angle+Math.atan2(Math.sin(diff),Math.cos(diff))*blend;
  const recovery=['approach','touchdown','arrest','release'].includes(flight.phase);
  const radius=T.MathUtils.lerp(Math.hypot(cameraArm.x,cameraArm.z),(recovery?22:29)*scale,blend);
  cameraArm.set(Math.cos(next)*radius,T.MathUtils.lerp(cameraArm.y,(recovery?6:12)*scale,blend),Math.sin(next)*radius);
  camera.position.copy(orbit.target).add(cameraArm);
 }
 function updateFlightCamera(dt){
  const flight=trackedFlight;
  if(!flight)return;
  if(!currentGroup.userData.deckLaunch?.active.includes(flight)){stopTracking(true);return;}
  flight.model.getWorldPosition(flightFocus);flightFocus.y+=.85;
  if(transition){
    transition.age+=dt;
    const blend=T.MathUtils.smoothstep(transition.age,0,.82);
    camera.fov=T.MathUtils.lerp(transition.fov,38,blend);camera.updateProjectionMatrix();
    orbit.target.lerpVectors(transition.aim,flightFocus,blend);
    camera.position.copy(flightFocus).add(chaseOffset).lerp(transition.eye,1-blend);
    camera.position.y+=Math.sin(Math.PI*blend)*Math.min(16,transition.eye.distanceTo(flightFocus)*.09);
    if(blend>=1)transition=null;
  }else{
    translation.subVectors(flightFocus,lastFlightFocus);
    camera.position.add(translation);orbit.target.add(translation);
    if(chaseAuto&&!reduced&&!auto&&playing&&flight.departed)frameCircuit(flight,dt);
  }
  lastFlightFocus.copy(flightFocus);
  lightDelta.copy(flightFocus).sub(sun.target.position);sun.target.position.copy(flightFocus);sun.position.add(lightDelta);
  fill.target.position.copy(flightFocus);fill.position.add(lightDelta);
 }
 function stopShellTracking(){
  if(!shellView.shot)return;
  shellView.stop();controls();
 }
 if(leaveFlight)leaveFlight.onclick=()=>{
  if(shellView.shot)stopShellTracking();else stopTracking(true);
  orbit.update();paint();canvas.focus({preventScroll:true});
 };
 function cameraHome(cockpit=false){
  if(!orbit)return;
  invalidate();
  stopShellTracking();
  stopTracking(false);
  const relight=camera.isOrthographicCamera||cockpitActive!==cockpit;
  cockpitActive=cockpit;camera=perspective;orbit.object=camera;if(relight)updateWorld();
  const p=presets[focusKey],lens=localLens(),aim=V(lens.aim),delta=V(lens.eye).sub(aim),aspect=camera.aspect;
  const ship=viewAnchor();
  if(ship){
    if(isClose()||shoreClose||p.group==='sub'){
      aim.applyMatrix4(ship.matrixWorld);delta.applyQuaternion(ship.quaternion);
    }else{
      // An observer outside the vessel keeps a level horizon as the deck moves.
      aim.applyAxisAngle(T.Object3D.DEFAULT_UP,ship.rotation.y).add(ship.position);
      aim.y-=(1-wideHeaveFollow)*ship.position.y;
      delta.applyAxisAngle(T.Object3D.DEFAULT_UP,ship.rotation.y);
    }
  }
  if(crewClose)previousFocus.fromArray(lens.aim);
  const portraitHero=focusKey==='ship'&&aspect<.9&&!isClose()&&!overview&&!shoreClose;
  if(portraitHero)delta.set(157,72,163);
  const scale=Math.max(1,(cockpitActive?.82:detailKey==='gun'?.97:portraitHero?1.41:1.58)/aspect);
  orbit.target.copy(aim);camera.position.copy(aim).addScaledVector(delta,scale);
  orbit.minDistance=p.group==='carrier'?.19:p.group==='haruna'||p.group==='sub'?.45:.12;
  orbit.maxDistance=shoreClose?1700:spans[p.group]?160:1100;
  camera.fov=lens.fov;camera.updateProjectionMatrix();orbit.update();
 }
 function approach(factor){
  stopShellTracking();
  chaseAuto=false;
  if(camera.isOrthographicCamera){camera.zoom=T.MathUtils.clamp(camera.zoom/factor,.075,36);camera.updateProjectionMatrix();return;}
  const v=camera.position.clone().sub(orbit.target);const n=T.MathUtils.clamp(v.length()*factor,orbit.minDistance,orbit.maxDistance);
  camera.position.copy(orbit.target).add(v.setLength(n));orbit.update();
 }
 function turn(dx,dy){
  stopShellTracking();
  chaseAuto=false;
  const sp=new T.Spherical().setFromVector3(camera.position.clone().sub(orbit.target));
  sp.theta+=dx;sp.phi=T.MathUtils.clamp(sp.phi+dy,.025,orbit.maxPolarAngle);
  camera.position.copy(orbit.target).add(new T.Vector3().setFromSpherical(sp));orbit.update();
 }
 function metadata(key){
  controls();
  $('alignment').hidden=failed||!Object.hasOwn(spans,key);
  const p=presets[key];$('title').textContent=p.name;$('latin').textContent=p.latin;$('desc').textContent=p.desc;
  syncDock();
 }
 function fail(error){
  clearGunDemo();
  if(gunControl)gunControl.hidden=true;
  subSound.tick(elapsed,false);
  deckAudio.stop();bed.tick(elapsed,false);
  engineSound.clear();failed=true;$('story').hidden=true;$('alignment').hidden=true;if(landingDetail)landingDetail.hidden=true;
  stage.classList.add('fallback');stage.dataset.active='poster';$('status').textContent='当前为静帧预览。请用支持 WebGL 2 的浏览器打开，以旋转三维模型。';
  for(const id of ['sea','rotate','plus','minus','reset'])$(id).disabled=true;
  for(const b of document.querySelectorAll('[data-light]'))b.disabled=true;
  if(cloudToggle)cloudToggle.disabled=true;
  if(error)console.error(error);
 }
 let currentGroup;
 async function show(key){
  stopTracking(false);clearGunDemo();
  engineSound.clear();
  subSound.tick(elapsed,false);
  if(key==='sub')deckAudio.stop();
  if(soloAvailable&&spans[key]){
    flightTime=0;auto=false;$('rotate').setAttribute('aria-pressed','false');
    if(orbit)orbit.autoRotate=false;
  }
  partMenu.bind(null);subSurface=false;
  detailKey=null;crewClose=false;overview=false;portrait=false;cockpitActive=false;
  shoreClose=key==='midway';shoreLens='overview';if(shoreClose)seaOn=true;
  focusKey=key;const ticket=++epoch;metadata(key);
  bed.tick(elapsed,false,key);
  if(failed){$('poster').src=document.querySelector('[data-view="'+key+'"] img').src;return;}
  $('status').textContent='正在打开模型…';
  try{
   const obj=await getGroup(presets[key].group);if(ticket!==epoch)return;
   if(shoreClose)await obj.userData.loadShore();
   if(key==='lookout')await obj.userData.vessels.get('carrier').userData.loadLookout?.();
   if(ticket!==epoch)return;
   // Hidden groups still pay the matrix traversal cost in Three.js. Cache the
   // assembled vessels, attaching only the winning selection to the scene.
   if(currentGroup&&(obj!==currentGroup||shoreClose))currentGroup.userData.deckLaunch?.reset();
   if(obj!==currentGroup){
     currentGroup?.removeFromParent();
     currentGroup=obj;scene.add(obj);
   }
   obj.userData.surfaced=false;
   obj.userData.parts?.update(key==='lst1'?elapsed:flightTime);
   obj.userData.turnProps?.(spans[key]?propClock:elapsed,spans[key]?propRunning:playing);
   if(spans[key]&&soloAvailable)restExhibit(obj);
   deckAudio.stop();stepScene(false);updateWorld();cameraHome();stage.dataset.active=key;paint();canvas.style.opacity=1;
   $('status').textContent='';rendered=true;controls();primeVoice();
   if(spans[key]&&soloAvailable&&flightMode)stepSolo(0);
  }catch(e){if(ticket===epoch)fail(e);}
 }
 // Reuse the previous sun map for at most one wide sailing frame. Account
 // for the motion of both ends of the hull, not just its centre. Inspection,
 // flybys, deck operations and timeline jumps always get fresh shadows.
 let lastShadowTime=-Infinity;
 const lastShadowPose=new T.Matrix4();
 function needsSailingShadow(lead){
  const {primary,deckLaunch,flyers,bombers}=currentGroup.userData;
  if(isClose()||shoreClose||primary==='sub'||deckLaunch?.active.length||gunEffects.active||
     flyers.some(plane=>plane.visible&&!bombers?.includes(plane)))return true;
  const dt=elapsed-lastShadowTime;
  if(dt<=0||dt>.05)return true;
  const radius=hullLength(primary)*.5;
  const depth=camera.position.distanceTo(lead.position)-radius;
  const a=lastShadowPose.elements,b=lead.matrixWorld.elements;
  const move=Math.hypot(b[12]-a[12],b[13]-a[13],b[14]-a[14]);
  const turn=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]);
  return (move+radius*turn)*canvas.height*camera.projectionMatrix.elements[5]>.8*depth;
 }
 function stepScene(follow){
  if(!canPlay())return;
  ocean.time.value=elapsed;
  const lead=viewAnchor();
  if(!lead)return;
  previousLead.copy(lead.matrixWorld);
  currentGroup.userData.update(elapsed);
  setFlagTime(elapsed);
  currentGroup.userData.turnProps?.(elapsed,playing);
  if(shoreClose)lead.updateMatrixWorld(true);
  if(follow&&!trackedFlight){
    if(isClose()){
      deltaMatrix.copy(lead.matrixWorld).multiply(previousLead.invert());
      orbit.target.applyMatrix4(deltaMatrix);camera.position.applyMatrix4(deltaMatrix);
    }else{
      translation.setFromMatrixPosition(lead.matrixWorld).sub(focusVector.setFromMatrixPosition(previousLead));
      if(!shoreClose&&currentGroup.userData.primary!=='sub')translation.y*=wideHeaveFollow;
      camera.position.add(translation);orbit.target.add(translation);
    }
    focusVector.fromArray(localLens().aim).applyMatrix4(lead.matrixWorld);
    lightDelta.copy(focusVector).sub(sun.target.position);sun.target.position.copy(focusVector);sun.position.add(lightDelta);
    fill.target.position.copy(focusVector);fill.position.add(lightDelta);
    if(needsSailingShadow(lead))renderer.shadowMap.needsUpdate=true;
  }
  const shore=currentGroup.userData.shore;
  if(shore&&shoreClose)uniforms.shoreCenter.value.set(shore.position.x,shore.position.z);else uniforms.shoreCenter.value.set(90000,90000);
  if(crewClose&&follow&&!trackedFlight){
    const newFocus=focusVector.fromArray(localLens().aim);
    if(stationShift>.001){
      lightDelta.subVectors(newFocus,previousFocus);
      const weight=T.MathUtils.clamp(stationShift,0,1);lightDelta.multiplyScalar(weight);
      previousFocus.add(lightDelta);
      lightDelta.applyQuaternion(lead.quaternion);
      camera.position.add(lightDelta);orbit.target.add(lightDelta);
    }
  }
  if(displayChapter!==chapterAt(elapsed))controls();
 }
 function paint(){
  drawScene(false);
 }
 function drawScene(skipUnchanged){
  const wasFollowing=!!shellView.shot;
  const following=wasFollowing&&shellView.frame(camera,orbit.target);
  if(wasFollowing&&!following)controls();
  const lens=following?shellView.camera:camera,aim=following?shellView.aim:orbit.target;
  uniforms.origin.value=currentGroup?.userData.oceanOrigin??0;
  sea.position.x=Math.round(aim.x/12)*12;sea.position.z=Math.round(aim.z/12)*12;
  const bow=currentGroup?.userData.landingBow;
  if(bow){bow.open.visible=detailKey==='lst1Bow';bow.closed.visible=!bow.open.visible;}
  const mayScene=shoreClose&&Boolean(shoreLenses[shoreLens].date);
  if(currentGroup?.userData.vessels&&!mayScene){
    lens.updateWorldMatrix(true,false);
    // Measure parked silhouettes in display pixels, independent of the
    // supersampling ratio. Retina screens still render close-ups at full res.
    if(currentGroup.userData.deckLaunch?.updateParkDetail(lens,canvas.clientHeight))renderer.shadowMap.needsUpdate=true;
  }
  let count=0;
  for(const [id,hull] of currentGroup?.userData.vessels||[]){
    hull.visible=!mayScene;
    if(mayScene)continue;
    const length=hullLength(id), i=count*4;
    if(hull.userData.updateDetail(lens.position.distanceTo(hull.position),length))renderer.shadowMap.needsUpdate=true;
    if(hull.userData.updateLookout?.(lens,canvas.height))renderer.shadowMap.needsUpdate=true;
    if(hull.userData.updateWatchDetail?.(lens,canvas.height))renderer.shadowMap.needsUpdate=true;
    if(id==='sub'&&!subSurface)continue;
    ocean.hulls.set([hull.position.x,hull.position.z,Math.cos(hull.rotation.y),-Math.sin(hull.rotation.y)],i);
    ocean.styles.set([length,.85,1,hull.userData.bowSprayStrength??0],i);
    count++;
  }
  // A paused exhibit still needs to poll the incremental geometry jobs above.
  // Once they settle, leave the last frame on screen until something changes.
  if(skipUnchanged&&!dirty&&!renderer.shadowMap.needsUpdate)return;
  dirty=false;
  if(mayScene)for(const flyer of currentGroup.userData.flyers)flyer.visible=false;
  ocean.styles.fill(0,count*4);
  const dist=lens.position.distanceTo(aim),near=Math.max(.007,Math.min(1.6,dist*.011));
  if(Math.abs(near-lens.near)>near*.04){lens.near=near;lens.updateProjectionMatrix();}
  if(!shoreClose||!currentGroup?.userData.shore)uniforms.shoreCenter.value.set(90000,90000);
  const inspection=!!lens.isOrthographicCamera, submerged=subUnder()||sternCutaway();
  sky.visible=!inspection&&(submerged||seaOn);sea.visible=!inspection&&!submerged&&!sternCutaway()&&seaOn;
  $('sea').hidden=inspection||submerged||shoreClose;sky.position.copy(lens.position);
  const shore=currentGroup?.userData.shore;
  if(uniforms.cloudCover)uniforms.cloudCover.value=Number(cloudsOn);
  const clearDetail=isClose()&&detailKey!=='yorktownAir';
  mist.group.visible=cloudsOn&&sea.visible&&!spans[focusKey]&&!clearDetail&&dist>42&&(!shoreClose||shoreLens==='overview');
  if(mist.group.visible)mist.update(lens,uniforms.origin.value,shoreClose?shore?.position:null,T.MathUtils.smoothstep(dist,42,96));
  if(shore){
    shore.visible=shoreClose;
    const support=currentGroup.userData.shoreSupport;
    if(support)support.visible=mayScene;
  }
  if(renderer.shadowMap.needsUpdate&&currentGroup?.userData.vessels&&!shoreClose){
    const primary=currentGroup.userData.primary;
    lastShadowPose.copy(currentGroup.userData.vessels.get(primary).matrixWorld);
    lastShadowTime=elapsed;
  }
  renderer.render(scene,lens);canvas.dataset.triangles=String(renderer.info.render.triangles);
  paintImpactInset();
  if(flightLabel){
    const flight=trackedFlight||currentGroup?.userData.deckLaunch?.active.at(-1);
    if(flight){flight.model.getWorldPosition(screenMark);screenMark.y+=1.8;screenMark.project(lens);}
    flightLabel.hidden=following||!flight||shoreClose||Math.abs(screenMark.x)>.90||Math.abs(screenMark.y)>.90||Math.abs(screenMark.z)>1;
    if(!flightLabel.hidden){
      const label=trackedFlight?phases[flight.phase]:flight.slot.label+' · '+phases[flight.phase];
      if(flightLabel.textContent!==displayText(label))flightLabel.textContent=label;
      flightLabel.style.left=(50+50*screenMark.x)+'%';flightLabel.style.top=(50-50*screenMark.y)+'%';
    }
  }
 }
 function paintImpactInset(){
  if(!impactInset)return;
  const impact=!shellView.shot&&gunEffects.preview;
  const point=impact&&screenMark.copy(impact.position).project(camera);
  const distant=impact&&camera.position.distanceTo(impact.position)>160*impact.scale;
  const show=sea.visible&&impact&&(detailKey==='gun'||distant||Math.abs(point.x)>.84||Math.abs(point.y)>.72||Math.abs(point.z)>1);
  impactInset.hidden=!show;
  if(!show)return;
  const w=impactInset.clientWidth,h=impactInset.clientHeight;
  const x=impactInset.offsetLeft+impactInset.clientLeft,y=stage.clientHeight-impactInset.offsetTop-impactInset.clientTop-h;
  const size=impact.scale;
  impactCamera.position.set(13*size,8*size,16*size).add(impact.position);
  screenMark.copy(impact.position);screenMark.y+=3.3*size;
  impactCamera.lookAt(screenMark);impactCamera.aspect=w/h;impactCamera.updateProjectionMatrix();
  insetSky.position.copy(impactCamera.position);insetSea.position.copy(impact.position);insetSea.position.y=sea.position.y;
  renderer.setViewport(x,y,w,h);renderer.setScissor(x,y,w,h);renderer.setScissorTest(true);
  renderer.render(gunEffects.waterScene,impactCamera);
  renderer.setScissorTest(false);renderer.setViewport(0,0,stage.clientWidth,stage.clientHeight);
 }
 function resize(){
  invalidate();
  const w=stage.clientWidth,h=stage.clientHeight;renderer.setSize(w,h,false);perspective.aspect=w/Math.max(h,1);perspective.updateProjectionMatrix();if(ortho)fitOrtho();
 }
 async function boot(){
  renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;
  scene=new T.Scene();scene.fog=new T.FogExp2(0xab9385,.00085);
  gunEffects=gunDisplay(scene,reduced);
  perspective=new T.PerspectiveCamera(37,1,.05,30000);camera=perspective;
  orbit=new OrbitControls(camera,canvas);orbit.enableDamping=false;orbit.rotateSpeed=.67;orbit.zoomSpeed=.85;orbit.autoRotateSpeed=.20;
  orbit.addEventListener('start',()=>{canvas.focus({preventScroll:true});});
  orbit.addEventListener('change',invalidate);
  canvas.addEventListener('webglcontextrestored',invalidate);
  function interruptTransition(){
    stopShellTracking();
    chaseAuto=false;
    if(!transition)return;
    camera.position.add(focusVector.subVectors(lastFlightFocus,orbit.target));
    orbit.target.copy(lastFlightFocus);transition=null;
  }
  canvas.addEventListener('wheel',interruptTransition,{passive:true});
  canvas.addEventListener('pointermove',event=>{
    if(event.buttons&&Math.hypot(event.movementX,event.movementY)>2)interruptTransition();
  });
  hemisphere=new T.HemisphereLight(0xffddcc,0x767378,1);sun=new T.DirectionalLight(0xffcf89,2.5);fill=new T.DirectionalLight(0xffccad,.8);
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);scene.add(hemisphere,sun,sun.target,fill,fill.target);
  const loadingOcean=loadOcean(EXHIBIT_SCALE);
  // Start the requested group while the sea loads. show() awaits the cached
  // promise for the latest selection and reports failures only for that group.
  getGroup(presets[focusKey].group).catch(()=>{});
  if((focusKey==='lookout'||focusKey==='midway')&&hasModel(focusKey))fleetModel(focusKey).catch(()=>{});
  ocean=await loadingOcean;uniforms=ocean.uniforms;
  sky=ocean.dome;sea=ocean.surface;
  // Shade water behind the opaque models and sky only where the far depth is clear.
  sea.renderOrder=3;sky.renderOrder=4;sky.material.depthTest=true;
  scene.add(sky,sea);
  impactCamera=new T.PerspectiveCamera(36,1,.1,30000);impactCamera.layers.enable(1);
  insetSky=sky.clone();insetSea=sea.clone();insetSky.layers.set(1);insetSea.layers.set(1);
  gunEffects.waterScene.add(insetSky,insetSea);
  mist=seaMist(uniforms);scene.add(mist.group);
  lightFleetMaterials(scene,renderer,ocean);
  resize();const observer=new ResizeObserver(()=>{const old=perspective.aspect;resize();if(rendered&&!trackedFlight&&!shellView.shot&&camera===perspective&&((old<1)!==(perspective.aspect<1)))cameraHome(cockpitActive);});observer.observe(stage);
  await show(focusKey);
  if(requested===focusKey&&query.get('view')==='detail'&&canPlay())inspectDetail(presets[focusKey].group);
  if(requested===focusKey&&query.get('view')==='gun'&&gunControl&&!gunControl.hidden)inspectDetail('gun');
  let last=0;
  document.addEventListener('visibilitychange',()=>{last=0;invalidate();});
  function animate(ms){
   requestAnimationFrame(animate);
   if(modelView.hidden||!rendered||document.hidden){last=0;return;}
   if(ms-last<32)return;
   const delta=last?Math.min(.10,(ms-last)/1000):0;last=ms;stationShift=1-Math.exp(-delta*2.7);
   if(playing&&canPlay()&&stage.dataset.active===focusKey){elapsed+=delta;stepScene(true);currentGroup.userData.deckLaunch?.step(delta);if(trackedFlight)renderer.shadowMap.needsUpdate=true;}
   else if(focusKey==='lst1'&&playing){elapsed+=delta;ocean.time.value=elapsed;currentGroup.userData.parts?.update(elapsed);renderer.shadowMap.needsUpdate=true;}
   else if(!canPlay()&&!reduced&&(!soloAvailable||!spans[focusKey]))ocean.time.value+=delta;
   if(spans[focusKey]&&stage.dataset.active===focusKey)stepSolo(delta);
   const paused=canPlay()&&!playing&&!auto&&!trackedFlight&&!shellView.shot&&!gunEffects.active;
   if(gunEffects.tick(ms,ocean.time.value,sea.visible))renderer.shadowMap.needsUpdate=true;
   tickVoice();
   updateFlightCamera(delta);
   orbit.autoRotate=auto&&!transition&&!shellView.shot;orbit.update(delta);drawScene(paused);syncSound();
  }
  requestAnimationFrame(animate);
 }
 function stepSolo(delta){
  if(propRunning)propClock+=delta;
  currentGroup.userData.turnProps?.(propClock,propRunning);
  if(!soloAvailable||!flightMode||partMenu.key){
    currentGroup.userData.parts?.update(propClock);return;
  }
  if(propRunning)flightTime+=delta;
  const pose=flyExhibit(currentGroup,focusKey,flightTime);
  currentGroup.userData.parts?.update(flightTime,{turn:currentGroup.rotation.x*3,pitch:currentGroup.rotation.z*9});
  flightPower=pose.power;sea.position.y=-pose.altitude;ocean.time.value=flightTime;
  if(propRunning)renderer.shadowMap.needsUpdate=true;
 }
 function syncSound(){
  if(modelView.hidden){
   engineSound.clear();
   subSound.tick(elapsed,false);
   bed.tick(elapsed,false);
   return;
  }
  if(soloAvailable&&spans[focusKey]&&flightMode&&!partMenu.key&&propRunning&&engineAudible&&
     !document.hidden&&stage.dataset.active===focusKey&&currentGroup){
    engineSound.tick(focusKey,flightPower,flightTime,camera,currentGroup);
  }else engineSound.clear();
  const active=playing&&canPlay()&&stage.dataset.active===focusKey;
  const submerged=focusKey==='sub';
  subSound.tick(elapsed,active&&submerged,detailKey==='stern');
  const state=currentGroup?.userData,voices=state?.deckLaunch?.voices;
  const planes=voices?.length?state.flyers.concat(voices):state?.flyers||[];
  bed.tick(elapsed,active&&!submerged,presets[focusKey].group,!$('voiceCaption').hidden,
    shoreClose?[]:planes,camera);
 }
 function tickVoice(prime=false){
  const active=playing&&!document.hidden&&!shoreClose&&focusKey!=='sub'&&stage.dataset.active===focusKey;
  deckAudio.tick(elapsed,canPlay()?presets[focusKey].group:null,crewClose||focusKey==='lookout',active,prime);
 }
 function primeVoice(){
  syncSound();if(!modelView.hidden)tickVoice(true);
 }
 function unlockSound(event){
  const activated=event?event.isTrusted&&navigator.userActivation?.isActive!==false:navigator.userActivation?.isActive===true;
  if(!activated||modelView.hidden||failed)return;
  bed.unlock();
  deckAudio.unlock()?.then(ready=>{if(ready&&!failed)primeVoice();});
 }
 document.addEventListener('click',unlockSound);
 canvas.addEventListener('pointerup',unlockSound);
 $('deckSound').onclick=()=>{if(deckAudio.toggle()){if(!playing){playing=true;controls();}primeVoice();}};
 document.addEventListener('visibilitychange',()=>{if(document.hidden){deckAudio.stop();clearGunDemo();}});
 playControl.onclick=()=>{
  playing=!playing;
  currentGroup?.userData.turnProps?.(elapsed,playing);
  if(renderer)renderer.shadowMap.needsUpdate=true;
  if(!playing)deckAudio.stop();
  if(playing&&focusKey==='sub')subSound.unlock();
  primeVoice();controls();
 };
 scenarioSelect.onchange=()=>{
  stopTracking(true);clearGunDemo();currentGroup?.userData.deckLaunch?.reset();
  elapsed=Math.floor(elapsed/cycleSeconds)*cycleSeconds+chapters[scenarioSelect.selectedIndex].at+.08;
  if(!canPlay())return;stationShift=1;stepScene(true);orbit.update();controls();primeVoice();paint();
 };
 function inspectDetail(key){
  if(!canPlay()||stage.dataset.active!==focusKey)return;
  partMenu.clear();
  detailKey=detailKey===key?null:key;crewClose=false;portrait=false;overview=false;shoreClose=false;
  controls();updateWorld();cameraHome();paint();syncSound();
 }
 if(airEngine&&underwayEdition)airEngine.onclick=()=>{
  propRunning=!propRunning;if(soloAvailable&&flightMode&&propRunning&&engineAudible)engineSound.unlock();
  currentGroup?.userData.turnProps?.(propClock,propRunning);
  renderer.shadowMap.needsUpdate=true;
  controls();syncSound();paint();
 };
 function clearGunDemo(){
  stopShellTracking();clearHover();
  gunEffects?.clear();if(impactInset)impactInset.hidden=true;bed.stopReports();
  if(renderer)renderer.shadowMap.needsUpdate=true;
  if($('gunFeedback'))$('gunFeedback').textContent='';
 }
 // Both sounds are heard from the visitor's original station as the shot camera moves.
 function hearSplash(point){
  const relative=point.clone().sub(camera.position),distance=relative.length();
  const right=new T.Vector3().setFromMatrixColumn(camera.matrixWorld,0);
  bed.waterSplash(distance,relative.normalize().dot(right));
 }
 function fireGun(hull,gun,point){
  const shot=gunEffects.fire(hull,gun,point,()=>currentGroup.userData.oceanOrigin||0,hearSplash);
  if(!shot)return;
  renderer.shadowMap.needsUpdate=true;
  const position=shot.origin.clone().sub(camera.position);
  const distance=position.length();
  const right=new T.Vector3().setFromMatrixColumn(camera.matrixWorld,0);
  bed.gunReport(gun.size,distance,position.normalize().dot(right));
  if(sea.visible){shellView.follow(shot,camera);orbit.autoRotate=false;clearHover();controls();}
  if($('gunFeedback'))$('gunFeedback').textContent=gun.name+'已开炮';
  paint();
 }
 if(gunControl)gunControl.onclick=()=>{
  if(stage.dataset.active!==focusKey||shoreClose)return;
  if(shellView.shot){
    const {hull,gun}=shellView.shot;fireGun(hull,gun,gun.tips[0]);return;
  }
  const id=presets[focusKey].group,hull=currentGroup?.userData.vessels?.get(id);
  const gun=hull&&gunDeck(hull,id)?.featured;
  if(!gun)return;
  if(detailKey==='gun')fireGun(hull,gun,gun.tips[0]);
  else inspectDetail('gun');
 };
 const clearHover=onModelTap(canvas,event=>{
  if(!rendered||failed||modelView.hidden||shoreClose||stage.dataset.active!==focusKey)return;
  const vessels=currentGroup.userData.vessels;
  const plane=spans[focusKey]&&underwayEdition;
  if(!plane&&(!vessels||focusKey==='sub'))return;
  const hit=pickModel(event,canvas,shellView.shot?shellView.camera:camera,currentGroup);
  if(!hit)return;
  const deck=currentGroup.userData.deckLaunch,slot=deck?.hit(hit);
  const inMotion=deck?.flightHit(hit);
  if(inMotion)return {label:inMotion.slot.label+' · 点击跟拍',activate:()=>followFlight(inMotion)};
  if(slot)return {label:slot.label+' · 放飞并跟拍',activate:()=>{
    partMenu.clear();
    const flight=deck.launch(slot);if(!flight)return;
    followFlight(flight);
    if(!playing){playing=true;controls();primeVoice();}
    if($('gunFeedback'))$('gunFeedback').textContent=slot.label+'已启动';
    renderer.shadowMap.needsUpdate=true;paint();
  }};
  for(let node=hit.object;node;node=node.parent){
    if(plane&&node.name==='Propeller'){
      return {label:propRunning?'暂停螺旋桨':'转动螺旋桨',activate:()=>airEngine?.click()};
    }
    if(vessels?.get(node.name)===node){
      const local=node.worldToLocal(hit.point.clone());
      const gun=gunDeck(node,node.name)?.hit(hit,local);
      if(gun)return {label:gun.name+' · 点击开炮',activate:()=>fireGun(node,gun,local)};
      return;
    }
  }
 },()=>Boolean(currentGroup?.userData.deckLaunch?.active.length));
 if(soloAvailable){
  modeButton.onclick=()=>{
    partMenu.clear();flightMode=!flightMode;propRunning=flightMode;auto=false;orbit.autoRotate=false;
    $('rotate').setAttribute('aria-pressed','false');
    if(flightMode&&engineAudible)engineSound.unlock();else engineSound.clear();
    restExhibit(currentGroup);updateWorld();cameraHome();if(flightMode)stepSolo(0);
    controls();paint();syncSound();
  };
  soundButton.onclick=()=>{
    engineAudible=!engineAudible;
    if(engineAudible)engineSound.unlock();else engineSound.clear();
    controls();syncSound();
  };
 }
 $('subMedium').onclick=()=>{
  if(focusKey!=='sub'||stage.dataset.active!=='sub')return;
  partMenu.clear();detailKey=null;
  currentGroup.userData.surfaced=subSurface=!subSurface;
  stepScene(false);controls();updateWorld();cameraHome();paint();syncSound();
 };
 if(sternDrive&&underwayEdition)sternDrive.onclick=()=>inspectDetail('stern');
 if(seaDetail)seaDetail.onchange=()=>{
  if(seaDetail.value)inspectDetail(seaDetail.value);
  else if(detailKey)inspectDetail(detailKey);
 };
 $('detailView').onclick=()=>inspectDetail(presets[focusKey].group);
 $('forecastleView').onclick=()=>inspectDetail('forecastle');
 if(landingDetail)landingDetail.onchange=()=>{
  if(focusKey!=='lst1'||stage.dataset.active!==focusKey)return;
  partMenu.clear();detailKey=landingDetail.value||null;
  controls();updateWorld();cameraHome();paint();
 };
 stationControl.onclick=()=>{if(!canPlay()||stage.dataset.active!==focusKey)return;partMenu.clear();detailKey=null;crewClose=!crewClose;portrait=false;overview=false;shoreClose=false;controls();updateWorld();cameraHome();paint();};
 $('fleetWide').onclick=()=>{if(!canPlay()||stage.dataset.active!==focusKey)return;partMenu.clear();detailKey=null;overview=!overview;crewClose=false;shoreClose=false;portrait=false;controls();updateWorld();cameraHome();paint();};
 $('midwayView').onclick=async()=>{
  if(!currentGroup?.userData.loadShore||stage.dataset.active!==focusKey)return;
  if(!shoreClose){
    const ticket=epoch;
    await currentGroup.userData.loadShore();
    if(ticket!==epoch||shoreClose)return;
  }
  stopTracking(true);clearGunDemo();currentGroup?.userData.deckLaunch?.reset();
  detailKey=null;shoreClose=!shoreClose;shoreLens='overview';portrait=false;crewClose=false;overview=false;
  if(shoreClose)seaOn=true;
  else $('latin').textContent=presets[focusKey].latin;
  stepScene(false);controls();updateWorld();cameraHome();paint();
 };
 midwayDetail.onchange=()=>{
  partMenu.clear();shoreLens=midwayDetail.value;
  stepScene(false);controls();updateWorld();cameraHome();paint();
 };
 $('portraitView').onclick=()=>{portrait=!portrait;controls();updateWorld();cameraHome();paint();};
 function openModel(key=focusKey){
  const select=key!==focusKey||(!modelView.hidden&&(rendered||failed));
  wallpaper.hidden=true;
  modelView.hidden=false;
  showWallpaper.hidden=false;
  if(!bootStarted){
   bootStarted=true;
   focusKey=key;
   metadata(key);
   boot().catch(fail);
  }else if(select){
   if(uniforms||failed)show(key);
   else{focusKey=key;metadata(key);}
  }else if(rendered){
   primeVoice();
  }
 }
 function openFromUser(key,activated){
  if(activated&&key==='sub')subSound.unlock();
  if(activated&&soloAvailable&&spans[key]&&flightMode&&propRunning&&engineAudible)engineSound.unlock();
  openModel(key);
 }
 for(const b of $('dock').querySelectorAll('button'))b.onclick=event=>openFromUser(b.dataset.view,event.isTrusted);
 for(const card of subCards){
  card.onclick=event=>{
   if(card.dataset.view){openFromUser(card.dataset.view,event.isTrusted);return;}
   const detail=card.dataset.detail;
   if(!detail)return;
   if(focusKey!==card.dataset.parent){openFromUser(card.dataset.parent,event.isTrusted);return;}
   inspectDetail(detail);
  };
 }
 enterModel.onclick=event=>{openFromUser(focusKey,event.isTrusted);canvas.focus({preventScroll:true});};
 showWallpaper.onclick=()=>{
  stopTracking(true);clearGunDemo();
  modelView.hidden=true;
  wallpaper.hidden=false;
  showWallpaper.hidden=true;
  deckAudio.stop();
  syncSound();
  enterModel.focus();
 };
 for(const b of document.querySelectorAll('[data-light]'))b.onclick=()=>{weather=b.dataset.light;updateWorld();if(rendered)paint();};
 if(cloudToggle)cloudToggle.onclick=()=>{
  cloudsOn=!cloudsOn;
  cloudToggle.setAttribute('aria-pressed',String(cloudsOn));
  if(rendered)paint();
 };
 $('sea').onclick=()=>{stopShellTracking();seaOn=!seaOn;updateWorld();if(rendered)paint();};
 $('rotate').onclick=()=>{stopShellTracking();auto=!auto;$('rotate').setAttribute('aria-pressed',String(auto));};
 $('reset').onclick=()=>{clearGunDemo();currentGroup?.userData.deckLaunch?.reset();auto=false;$('rotate').setAttribute('aria-pressed','false');if(orbit)orbit.autoRotate=false;detailKey=null;crewClose=false;overview=false;portrait=false;shoreLens='overview';controls();updateWorld();cameraHome();};
 $('minus').onclick=()=>{if(orbit)approach(1.22);};$('plus').onclick=()=>{if(orbit)approach(1/1.22);};
 canvas.addEventListener('keydown',e=>{if(!orbit)return;const actions={ArrowLeft:()=>turn(-.10,0),ArrowRight:()=>turn(.10,0),ArrowUp:()=>turn(0,-.07),ArrowDown:()=>turn(0,.07),'+':()=>approach(.83),'=':()=>approach(.83),'-':()=>approach(1.2),'0':cameraHome};if(actions[e.key]){e.preventDefault();actions[e.key]();unlockSound(e);}});
 $('bellyView').onclick=()=>inspectAircraft('belly');$('headOn').onclick=()=>inspectAircraft('front');$('planView').onclick=()=>inspectAircraft('plan');$('sideView').onclick=()=>inspectAircraft('side');
 cockpitButton.onclick=()=>inspectAircraft('cockpit');
 $('info').onclick=()=>$('dialog').showModal();$('close').onclick=()=>$('dialog').close();
 $('dialog').addEventListener('close',()=>$('waterStudy')?.pause());
 $('dialog').addEventListener('click',e=>{if(e.target===$('dialog'))$('dialog').close();});
 if(!document.fullscreenEnabled)$('full').hidden=true;
 $('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{}};
 canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();rendered=false;fail();});
 canvas.style.opacity=0;
 const pending=stage.dataset.pendingView;
 delete stage.dataset.pendingView;
 stage.dataset.entryReady='true';
 enterModel.textContent='浏览三维模型';
 if(pending!==undefined){
  if(pending!=='wallpaper'){
   openFromUser(Object.hasOwn(presets,pending)?pending:focusKey,navigator.userActivation?.isActive===true);
   if(!pending)canvas.focus({preventScroll:true});
   unlockSound();
  }
 }else if(Object.hasOwn(presets,requested))openModel();
}

Promise.all([readFleetData('exhibit'),readFleetData('catalog')]).then(openExhibit).catch(error=>{
  if(window.fleetEntryError)window.fleetEntryError(error);
  else console.error(error);
});
