import {modelLens} from './fleet-lenses.mjs';
import flagLayout from './fleet-exhibit/flag-layout.json' with {type:'json'};
import {
    ACTIONS, FLEETS, LIMIT, MODELS, POLICIES, SIDES, SIDE_NAME, STEP,
    defaultLayout, displayedHp, isAir, matchStyle, place, restoreLayout, slotType, startGame, stepGame,
} from './fleet-game.mjs';
import {displayPose} from './fleet-motion.mjs';
import {EFFECT_NAMES} from './fleet-effects.mjs';
import {FleetAI} from './fleet-ai.mjs';
import {drawDeparture, drawExchanges, drawInset, pickContact, paintChart, tokenIcon} from './fleet-chart.mjs';
import {departureOrigin, isCarrier, onDeck} from './fleet-deck.mjs';
import {SHIP_MOUNTS} from './fleet-mounts.mjs';
import {FleetSound} from './fleet-audio.mjs';
import {FLIGHT_NAMES} from './fleet-flight.mjs';
import {airEvading} from './fleet-dogfight.mjs';
import {loadout, passKind} from './fleet-sortie.mjs';
import {FleetReplay, highlightClips, styleLabel} from './fleet-replay.mjs';
import {SHOT_LABELS, shotAt} from './fleet-director.mjs';
import {DAMAGE_LABELS, shipDamageAt} from './fleet-damage.mjs';

const $ = id => document.getElementById(id);
const layoutKey = 'fleet.deployment.v1';
function readLayout() {
    try { return restoreLayout(JSON.parse(localStorage.getItem(layoutKey))); }
    catch { return defaultLayout(); }
}
const layout = readLayout(), ai = new FleetAI();
const blueFlagship = layout.find(u => u.id === 'blue0');
const teamNames = {...SIDE_NAME};
const flagshipCatalog = [
    {id:'yorktown', sub:'航母 · 甲板放飞', img:'runtime/fleet/exhibit/yorktown.jpg'},
    {id:'northampton', sub:'重巡 · 东侧进场', img:'runtime/fleet/northampton.webp'},
];
let screen = 'title', drawerOpen = true;
const tokens = new Map(), rows = new Map(), scores = new Map();
let selected = 'red0', game = null, speed = 1, accumulator = 0;
let recording = null, review = null;
let following = false, scene = null, loadingScene = null, viewVersion = 0;
let directing = false, directedShot = null;
let contacts = [], lastInset = -Infinity;
let fittingView = null;
const fittingNames = {burst:'机枪近景',shell:'舰炮近景',torpedo:'鱼雷管近景'};
const cameraViews = u => [null,...(modelLens(u.model) ? ['artwork'] : []),...(flagLayout[u.model]?.length ? ['flag'] : []),
    ...Object.keys(fittingNames).filter(k=>SHIP_MOUNTS[u.model]?.[k]?.stationX!=null)];
let drag = null, suppressClick = null, finishing = false, endingAge = 0, previewTime = 0;
const shownGame = () => review?.state ?? game;
const poseBlend = () => review ? Math.max(0, Math.min(1, 1 - (review.state.time - review.time) / STEP)) :
    game?.winner ? 1 : Math.min(1, accumulator / STEP);
function displayTime() {
    if (review) return review.time;
    if (!game) return 0;
    if (game.winner) return game.time + endingAge;
    return Math.max(0, game.time - STEP + STEP * poseBlend());
}
const units = () => shownGame()?.units || layout;
const activeUnit = () => units().find(u => u.id === selected);
const name = u => MODELS[u.model][0];
const slot = u => u.slot === 0 ? '旗舰' : isAir(u) ? (u.slot-2) + ' 号机' : '护航 ' + u.slot;
const callsign = u => isAir(u) ? name(u) + ' ' + slot(u) : name(u);
const visibleHp = u => game ? displayedHp(shownGame(),u,displayTime()) : undefined;
const fallingAt = (u,time) => time>=u.airDamage?.fallAt && time<u.submergedAt;
const percent = u => game ? Math.ceil(visibleHp(u) / u.maxHp * 100) : 100;
const formatTime = seconds => [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, '0')).join(':');

function element(tag, cls, content) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (content !== undefined) node.textContent = content;
    return node;
}
function options(select, entries, value) {
    select.replaceChildren(...entries.map(([id, label]) => new Option(label, id)));
    select.value = value;
}

function updateLayoutTools() {
    $('layout-reset').disabled = JSON.stringify(layout) === JSON.stringify(defaultLayout());
}

function renderTitleSummary() {
    const summary = $('title-summary');
    if (!summary) return;
    const chips = [
        teamNames.red + ' vs ' + teamNames.blue,
        $('ai-enabled')?.checked ? '大模型 AI' : '本地 AI',
        '每方 9 个单位',
        '5 分钟决胜',
    ];
    summary.replaceChildren(...chips.map(text => element('span', 'summary-chip', text)));
}

function renderFlagshipCards() {
    const container = $('flagship-cards');
    if (!container) return;
    container.replaceChildren(...flagshipCatalog.map(item => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'flagship-card';
        btn.setAttribute('role', 'radio');
        btn.setAttribute('aria-checked', String(blueFlagship.model === item.id));
        btn.disabled = Boolean(game);
        const img = document.createElement('img');
        img.loading = 'lazy'; img.src = item.img; img.alt = '';
        const span = document.createElement('span');
        span.append(element('strong', '', MODELS[item.id][0]), element('small', '', item.sub));
        btn.append(img, span);
        btn.addEventListener('click', () => changeModel(blueFlagship, item.id));
        return btn;
    }));
}

function setDrawerOpen(open) {
    drawerOpen = open;
    document.body.classList.toggle('drawer-collapsed', !open);
    const btn = $('drawer-toggle');
    if (btn) {
        btn.setAttribute('aria-expanded', String(open));
        btn.textContent = open ? '收起编成' : '舰队编成';
    }
    requestAnimationFrame(() => {
        if (!following) { paintChart($('chart'), $('exchange')); updateMap(); }
        if (review) drawIntegrity();
    });
}

matchMedia('(max-width:860px)').addEventListener('change', e => {
    if (e.matches && drawerOpen && (game || following)) setDrawerOpen(false);
});

function setScreen(next) {
    screen = next;
    document.body.dataset.screen = next;
    $('title-overlay').hidden = next !== 'title';
    $('command-shell').hidden = next !== 'command';
    if (next === 'command') {
        requestAnimationFrame(() => {
            if (!following) { paintChart($('chart'), $('exchange')); updateMap(); }
            if (review) drawIntegrity();
        });
    }
}

function saveLayout() {
    try {
        localStorage.setItem(layoutKey, JSON.stringify(layout));
        $('layout-status').textContent = '布阵已保存在此浏览器';
    } catch { $('layout-status').textContent = '布阵仅在本页保留'; }
    updateLayoutTools();
}

function initMap() {
    for (const unit of layout) {
        const btn = element('button', 'token ' + unit.side + (isAir(unit) ? ' aircraft' : ''));
        const marker = element('span','marker'), img = element('img'), caption = element('span','name');
        img.alt = ''; img.draggable = false; marker.append(img); btn.append(marker, caption);
        btn.dataset.id = unit.id;
        btn.addEventListener('click', () => {
            if (suppressClick === unit.id) { suppressClick = null; return; }
            select(unit.id);
            if (game && (!game.winner || review)) openFollow();
        });
        btn.addEventListener('pointerdown', event => {
            if (game || event.button !== 0) return;
            btn.setPointerCapture(event.pointerId);
            drag = {id:unit.id, pointer:event.pointerId, x:event.clientX, y:event.clientY, moved:false};
            select(unit.id);
        });
        btn.addEventListener('pointermove', event => {
            if (drag?.id !== unit.id || drag.pointer !== event.pointerId) return;
            if (Math.hypot(event.clientX-drag.x, event.clientY-drag.y) > 3) drag.moved = true;
            if (!drag.moved) return;
            const box = $('tokens').getBoundingClientRect();
            place(unit, 100*(event.clientX-box.left)/box.width, 64*(event.clientY-box.top)/box.height, layout);
            updateMap();
        });
        const endDrag = () => {
            if (drag?.id !== unit.id) return;
            if (drag.moved) {
                suppressClick = unit.id;
                setTimeout(() => { if (suppressClick === unit.id) suppressClick = null; }, 0);
                saveLayout();
            }
            drag = null;
        };
        btn.addEventListener('lostpointercapture', endDrag);
        btn.addEventListener('keydown', e => {
            const delta = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
            if (!delta || game) return;
            e.preventDefault(); select(unit.id); place(unit, unit.x+delta[0]*2, unit.y+delta[1]*2, layout); updateMap(); saveLayout();
        });
        $('tokens').append(btn); tokens.set(unit.id,{btn,img,caption});
    }
    for (const side of SIDES) {
        const box = element('div', 'score-team ' + side), dot = element('i', 'team-dot');
        const flag = layout.find(u => u.side === side && !u.slot), bar = element('span','hpbar');
        const fill = element('i'), hp = element('output'); bar.append(fill);
        const label = element('span','',name(flag));
        box.append(dot, label, bar, hp); $('scoreboard').append(box);
        scores.set(side,{fill,hp,label});
    }
    new ResizeObserver(() => { if (!following) { paintChart($('chart'), $('exchange')); updateMap(); } }).observe($('field'));
}

function refreshFlagship(flag) {
    const side = flag.side;
    teamNames[side] = name(flag).replace(/号$/, '') + '舰队';
    scores.get(side).label.textContent = name(flag);
    $('teams').querySelector('[data-side="' + side + '"]').textContent = teamNames[side];
    if (side === 'blue') {
        $('blue-flagship').textContent = name(flag);
        $('blue-flagship-picker').value = flag.model;
    }
    renderFlagshipCards();
    renderTitleSummary();
    for (const unit of layout.filter(u=>u.side===side)) {
        tokens.get(unit.id).btn.setAttribute('aria-label', teamNames[side] + '，' + slot(unit) + '，' + name(unit));
    }
}

function updateMap() {
    if ($('map').hidden) return;
    const time = displayTime();
    for (const u of units()) {
        const {btn,img,caption} = tokens.get(u.id);
        const pose = displayPose(u, poseBlend());
        btn.style.left = pose.x + '%'; btn.style.top = pose.y/64*100 + '%';
        img.style.transform = 'rotate(' + pose.heading + 'rad)';
        let visible = visibleHp(u) !== 0;
        if (isAir(u)) {
            const height = pose.altitude;
            btn.style.setProperty('--shadow-gap', (2+height*1.8)+'px');
            img.style.scale = String(.86+height*.06);
            btn.classList.toggle('evading',visible && airEvading(u));
        } else {
            const damage = shipDamageAt(u,time);
            btn.dataset.damage = damage.level;
            btn.classList.toggle('evading',Boolean(visible && u.evasion && time>=u.evasion.from && time<u.evasion.until));
            btn.style.opacity = damage.sinking ? String(1-damage.progress) : '';
            visible ||= damage.sinking && damage.progress < 1;
        }
        btn.classList.toggle('gone', !visible || onDeck(u) || u.phase === 'offboard');
        if (btn.dataset.model !== u.model) {
            img.src = tokenIcon(u); caption.textContent = isAir(u) ? slot(u) : name(u); btn.dataset.model = u.model;
            btn.setAttribute('aria-label', teamNames[u.side] + '，' + slot(u) + '，' + name(u));
        }
        btn.setAttribute('aria-pressed', String(selected === u.id));
    }
    const unit = activeUnit();
    if (!game && isAir(unit)) drawDeparture($('exchange'), departureOrigin(unit,layout), unit);
    else drawExchanges($('exchange'),shownGame(),time);
}

function buildRoster() {
    rows.clear(); $('roster').replaceChildren();
    const side = activeUnit().side;
    for (const button of $('teams').children) button.setAttribute('aria-pressed', String(button.dataset.side === side));
    for (const u of units().filter(unit => unit.side === side)) {
        const row = element('button','unit-row'), status = element('small');
        row.setAttribute('aria-pressed', String(u.id === selected)); row.dataset.id = u.id;
        row.append(element('span','slot',slot(u)),element('strong','',name(u)),status);
        row.onclick = () => { select(u.id); if (game && (!game.winner || review)) openFollow(); };
        $('roster').append(row); rows.set(u.id,status);
    }
}

function updateInspector() {
    const u = activeUnit(), value = percent(u);
    $('decision').hidden = !game; $('config').hidden = Boolean(game);
    $('unit-title').textContent = name(u); $('unit-kind').textContent = teamNames[u.side] + ' / ' + slot(u);
    const exhibit = $('exhibit-link');
    const href = 'midway-fleet.html?ship=' + encodeURIComponent(u.model) + (isAir(u) ? '' : '&view=detail');
    if (exhibit.getAttribute('href') !== href) exhibit.setAttribute('href', href);
    const url = u.model === 'yorktown' ? 'runtime/fleet/exhibit/yorktown.jpg' : 'runtime/fleet/' + u.model + '.webp';
    if ($('unit-image').getAttribute('src') !== url) $('unit-image').src = url;
    const time = displayTime();
    const falling = fallingAt(u,time);
    const flight = falling ? '正在坠落' : game && isAir(u) && value > 0 ?
        (u.entry && !u.launch ? '飞往部署位置' : FLIGHT_NAMES[u.phase]) : '';
    const evading = value > 0 && u.evasion && time>=u.evasion.from && time<u.evasion.until;
    const deckCount = isCarrier(u) ? units().filter(plane => plane.side === u.side &&
        isAir(plane) && (!game || (plane.hp > 0 && onDeck(plane)))).length : 0;
    const deckStatus = isCarrier(u) && value > 0 ? '甲板上 ' + deckCount + ' 架' : '';
    const views = cameraViews(u), next = views[(views.indexOf(fittingView)+1)%views.length];
    $('fitting-view').hidden = !following || views.length<2;
    const lensName = key => key === 'artwork' ? modelLens(u.model).title.split(' · ').pop() :
        key === 'flag' ? '风中旗帜' : fittingNames[key];
    $('fitting-view').textContent = lensName(next) || '全舰视角';
    $('follow-title').textContent = callsign(u) + ' · ' + (SHOT_LABELS[directedShot?.kind] || lensName(fittingView) || flight ||
        (evading ? '规避鱼雷' : '') || deckStatus || '3D 跟拍');
    $('air-stores').hidden = !isAir(u);
    if (isAir(u)) {
        const full = loadout(u.model), ammo = u.ammo ?? full, payload = passKind(u.model);
        const counts = ['机枪 ' + ammo.burst + '/' + full.burst + ' 次扫射'];
        if (payload) counts.unshift(EFFECT_NAMES[payload] + ' ' + ammo[payload] + '/' + full[payload] + ' 枚');
        $('air-stores').textContent = counts.join('　');
    }
    if (game) {
        const damage = isAir(u) ? u.airDamage?.marks.findLast(mark=>mark.at<=time) : shipDamageAt(u,time);
        const leader = units().find(other => other.id === u.stationLeader);
        const target = units().find(other => other.id === u.target);
        const airManeuver = airEvading(u) || u.phase === 'counter';
        $('source').textContent = u.resupply ? '自动补给' : airManeuver ? '自动机动' : u.source === 'model' ? '大模型' : '本地 AI';
        $('intent').textContent = falling ? flight : damage?.sinking && damage.progress < 1 ? '正在沉没' :
            !value ? '已退场' : [flight || u.sailing || ACTIONS[u.action],DAMAGE_LABELS[damage?.level]].filter(Boolean).join(' · ');
        const decisionReason = u.source === 'model' && document.documentElement.lang === 'en'
            ? u.reasonEn || ACTIONS[u.action] : u.reason;
        $('reason').textContent = falling ? '翼尖断裂，飞机失去控制。' : !value ? '该单位的本轮行动已结束。' :
            u.launch ? '从' + name(units().find(ship=>ship.id===u.launch.carrier)) + '起飞，离舰后飞往布阵时指定的位置。' : decisionReason;
        if (evading) $('reason').textContent = '发现来袭鱼雷，正在转舵离开它的航迹。';
        else if (value && time>=u.lastDodgeAt && time<u.lastDodgeAt+5) $('reason').textContent = '刚刚避开鱼雷，正在恢复航线。';
        else if (value && u.detour) $('reason').textContent = '前方间距不足，正转向开阔水域继续航行。';
        if (value && airManeuver) {
            $('reason').textContent = u.phase === 'counter' ? '已拉出对方的射界，正在转向追击者寻找射击机会。' :
                '后方有敌机咬尾，正在' + (u.phase === 'evadeDive' ? '俯冲转弯' : '侧倾急转') + '脱离。';
        }
        if (value && u.resupply) {
            const carrier = units().find(ship => ship.side === u.side && isCarrier(ship));
            const home = carrier ? name(carrier) : '海图边缘';
            const recoveryReason = {
                holding:carrier ? '正在舰尾外绕行，等候甲板空出并对正航向。' : '正在转入通往场外的进场航线。',
                landing:'已对正'+home+'的航向，正在从舰尾下降，准备接地。',
                landingRoll:'已接触甲板，正在沿甲板减速。',
                parking:'正在滑离降落路线，进入停机位。',
                goAround:'进近条件不满足，正在爬升后重新进场。',
                shoreApproach:'正在沿对正后的航线飞往海图边缘。',
            };
            $('reason').textContent = u.resupply.until !== undefined ?
                '补弹还需 ' + Math.max(0, Math.ceil(u.resupply.until-displayTime())) + ' 秒。' :
                recoveryReason[u.phase] || '正在返回'+home+'补充弹药。';
        }
        $('target').textContent = '耐久 ' + value + '%' + (deckStatus ? '　'+deckStatus : '') +
            (leader && value ? '　编队旗舰 · '+name(leader) : '') +
            (u.entry || !target || !value || target === leader ? '' : (airEvading(u) ? '　追击者 · ' : '　目标 · ') + callsign(target)) +
            (u.lastExchangeKind ? '　最近交锋 · ' + EFFECT_NAMES[u.lastExchangeKind] + (u.lastMountName ? '（' + u.lastMountName + '）' : '') : '');
    } else {
        const models = FLEETS[u.side][slotType(u.slot)];
        options($('model'), models.map(id => [id, MODELS[id][0]]), u.model);
        $('model').disabled = models.length === 1;
        options($('policy'),Object.entries(POLICIES),u.policy);
    }
}

function updateStats() {
    for (const side of SIDES) {
        const value = percent(units().find(u => !u.slot && u.side === side));
        scores.get(side).hp.textContent = value + '%'; scores.get(side).fill.style.width = value + '%';
    }
    for (const u of units()) if (rows.has(u.id)) {
        const row = rows.get(u.id);
        if (!game) row.textContent = POLICIES[u.policy];
        else if (!visibleHp(u)) row.textContent = fallingAt(u,displayTime()) ? '正在坠落' : '已退场';
        else row.textContent = u.launch || u.resupply || airEvading(u) || u.phase === 'counter' ?
            FLIGHT_NAMES[u.phase] : percent(u) + '%';
    }
    const gameTime = review ? Math.min(review.time, game.time) : game?.time || 0;
    $('clock').textContent = formatTime(Math.ceil(Math.max(0, LIMIT - gameTime)));
    if (game) updateInspector();
}

function select(id, automatic = false) {
    if (!automatic) releaseDirector();
    if (selected!==id) fittingView = null;
    selected = id;
    buildRoster();
    if (!game) updateInspector();
    updateStats(); updateMap(); viewHint();
}

function viewHint() {
    const live = Boolean(game && (!game.winner || finishing || review));
    $('tactical').hidden = !live || !following;
    $('reel').hidden = !review?.clips;
    $('match-log').hidden = !game || Boolean(review?.clips);
    lastInset = -Infinity;
    $('follow-toolbar').hidden = !following && !live;
    $('director').hidden = !live;
    $('director').setAttribute('aria-pressed', String(directing));
    $('director').textContent = directing ? '停止导播' : '自动导播';
    $('overview').hidden = $('follow-fullscreen').hidden = $('follow-title').hidden = !following;
    if (!following) $('fitting-view').hidden = true;
    $('battle-style').hidden = !live || following;
    if (live) $('battle-style').textContent = styleLabel(game);
    $('chart-title').textContent = following ? '单位跟拍' : review ? '回放海图' : game ? '实时海图' : '部署海图';
    $('hint').textContent = review?.clips ? '点箭头切换片段，拖动时间轴回到完整回放。' :
        directing ? '导播跟随战况切换镜头，点选单位、拖动或缩放即可接管。' :
        following ? '拖动旋转，滚轮或双指缩放。点小海图切换跟拍。' :
        review ? '点选单位可跟拍，点关键时刻从前两秒回看。' :
        game ? '点选单位进入 3D 跟拍，可查看它最近的行动理由。' : '拖动单位调整部署，点选单位查看方针。';
    const unit = activeUnit();
    if (!following && !game && isAir(unit)) {
        const {carrier} = departureOrigin(unit, layout);
        const origin = carrier ? name(carrier) + ' · 第 ' + (unit.slot-2) + ' 架离舰' :
            (unit.side === 'blue' ? '从海图东侧入场' : '从海图西侧入场');
        $('hint').textContent = origin + '。拖动飞机可改变它的集合点。';
    }
}

function updateLog() {
    if (!recording) return;
    const list = $('moments'), complete = Boolean(game.winner && !finishing);
    const moments = recording.moments;
    if (list.childElementCount !== moments.length || list.dataset.complete !== String(complete)) {
        list.replaceChildren();
        list.dataset.complete = String(complete);
        for (const moment of moments) {
            const item = element('li', moment.side);
            const entry = element(complete || moment.id ? 'button' : 'span', 'moment');
            const stamp = formatTime(Math.floor(moment.time + 1e-7));
            entry.append(element('time', '', stamp), document.createTextNode(moment.label));
            if (complete) {
                entry.title = '回看这一刻';
                entry.onclick = () => openReview(Math.max(0, moment.time - 2), moment.id, moment);
            } else if (moment.id) {
                entry.append(element('small', 'moment-follow', '跟拍'));
                entry.onclick = () => { select(moment.id); openFollow(); };
            }
            item.append(entry); list.append(item);
        }
    }
    const time = displayTime();
    const index = moments.findLastIndex(moment => moment.time <= time + 1e-8);
    const latest = moments[index];
    if (!latest) return;
    $('latest-moment').textContent = formatTime(Math.floor(latest.time + 1e-7)) + ' · ' + latest.label;
    for (let i = 0; i < list.children.length; i++) {
        const entry = list.children[i].firstChild;
        if (!complete && moments[i].id) {
            entry.disabled = Boolean(game.winner) || !game.units.find(u => u.id === moments[i].id)?.hp;
        }
        if (review && index === i) entry.setAttribute('aria-current', 'time');
        else entry.removeAttribute('aria-current');
    }
}

function drawIntegrity() {
    const canvas = $('integrity-chart');
    if (!review || !canvas.clientWidth) return;
    const w = canvas.clientWidth, h = canvas.clientHeight, ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio);
    const ctx = canvas.getContext('2d');
    ctx.scale(ratio, ratio);
    const graphY = value => 2 + (1-value)*(h-4);
    for (const side of SIDES) {
        const samples = recording.integrity;
        ctx.beginPath();
        let y = graphY(samples[0][side]);
        ctx.moveTo(0,y);
        for (const sample of samples.slice(1)) {
            const x = w * sample.time / recording.duration;
            ctx.lineTo(x,y);
            y = graphY(sample[side]); ctx.lineTo(x,y);
        }
        ctx.lineTo(w,y);
        ctx.strokeStyle = side === 'red' ? '#a44332' : '#386a84';
        ctx.lineWidth = 2; ctx.setLineDash(side === 'red' ? [] : [4,3]); ctx.stroke();
    }
}

function showReviewTime(time) {
    review.time = Math.min(recording.duration, Math.max(0, time));
    review.state = recording.seek(review.time);
    const label = formatTime(Math.floor(review.time + 1e-7));
    const progress = label + ' / ' + formatTime(Math.floor(recording.duration + 1e-7));
    if ($('review-time').textContent !== progress) $('review-time').textContent = progress;
    $('review-seek').value = review.time.toFixed(1);
    $('review-seek').setAttribute('aria-valuetext', label);
    updateMap();
}

function openReview(time = 0, id, {breach,sinking,aircraft} = {}) {
    sound.setActive(false,displayTime());
    releaseDirector();
    speed = 1;
    const closeup = breach || sinking || aircraft;
    review = {time:0, state:game, playing:true, timeline:{closeup,sinking,aircraft}};
    $('review-seek').max = recording.duration.toFixed(1);
    $('match-log').open = !closeup;
    if (closeup) fittingView = null;
    showReviewTime(time);
    select(id || selected);
    if (closeup) openFollow();
    phase(); drawIntegrity(); syncSound();
}

// A highlights reel only skips intervals on the existing replay clock.
// Reuse its units, camera cuts, audio and checkpoints, including on rewind.
function jumpToClip(index) {
    const clip = review.clips[index];
    if (!clip) return;
    sound.setActive(false,displayTime());
    review.index = index;
    review.timeline = {};
    showReviewTime(clip.start);
    $('clip-count').textContent = (index+1)+' / '+review.clips.length;
    $('clip-prev').disabled = index === 0;
    $('clip-next').disabled = index === review.clips.length-1;
    for (const [i,segment] of Array.from($('clip-track').children).entries()) {
        segment.className = i < index ? 'done' : i === index ? 'current' : '';
    }
    directView();
    updateStats(); updateLog(); syncSound();
}

function startDirector() {
    directing = true; fittingView = null;
    if (review) review.timeline = {};
    $('match-log').open = false;
    directView();
    if (directing) openFollow();
    viewHint();
}

const followField = $('field'), fullscreenButton = $('follow-fullscreen'), pageFullscreenButton = $('page-fullscreen');

function updateFullscreenButton() {
    const expanded = document.fullscreenElement === followField || followField.classList.contains('is-expanded');
    fullscreenButton.textContent = expanded ? '退出全屏' : '全屏';
    if (pageFullscreenButton) {
        pageFullscreenButton.textContent = document.fullscreenElement === $('fleet-shell') ? '退出全屏' : '全屏 ⛶';
    }
}

function exitFollowFullscreen() {
    followField.classList.remove('is-expanded');
    if (document.fullscreenElement === followField) void document.exitFullscreen().catch(() => {});
    updateFullscreenButton();
}

function exitFollow() {
    if (review) review.clips = null;
    directing = false; directedShot = null;
    following = false; fittingView = null; viewVersion++;
    exitFollowFullscreen();
    $('scene').hidden = true; $('follow-toolbar').hidden = true; $('view-status').hidden = true; $('map').hidden = false;
    $('follow').textContent = '查看 3D 跟拍 ↗'; viewHint(); paintChart($('chart'), $('exchange')); updateMap();
}
function releaseDirector() {
    if (!directing) return;
    if (review) review.clips = null;
    directing = false; directedShot = null;
    if (following) $('map').hidden = true;
    updateInspector(); viewHint();
}

function shotReady(shot) {
    return scene.ready(shot.id) && (!shot.target || scene.ready(shot.target));
}

function directView() {
    const time = displayTime();
    const shot = shotAt(recording.shots,time);
    if (!shot) return;
    if (scene && !shotReady(shot)) {
        if ([shot.id,shot.target].some(id => id && scene.settled(id) && !scene.ready(id))) {
            exitFollow();
            $('hint').textContent = '模型加载失败，已切回海图。';
            return;
        }
        // A short forward cut can stay on the last subject. On a seek the
        // previous shot might be in the future or its subject might be gone.
        if (!review?.clips && directedShot && shotReady(directedShot) && time >= directedShot.time &&
            time-directedShot.time < 8 && activeUnit().hp && activeUnit().phase !== 'offboard') return;
        if ($('map').hidden) {
            $('map').hidden = false;
            paintChart($('chart'),$('exchange')); updateMap();
        }
    }
    if (shot === directedShot) return;
    directedShot = shot;
    select(shot.id,true);
}

$('director').onclick = () => {
    if (directing) { releaseDirector(); return; }
    if (recording) startDirector();
};
$('tactical').ontoggle = () => { lastInset = -Infinity; };
$('inset').onclick = event => {
    const id = pickContact(contacts,event.offsetX,event.offsetY,event.pointerType === 'touch' ? 18 : 11);
    if (id) select(id);
};
$('inset').onkeydown = event => {
    if (!contacts.length || !['ArrowLeft','ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    let index = contacts.findIndex(c => c.id === selected);
    if (index < 0) index = contacts.findIndex(c => c.active);
    const step = event.key === 'ArrowLeft' ? -1 : 1;
    select(contacts[(index+step+contacts.length)%contacts.length].id);
};
const loadView = () => import('./fleet-scene.mjs');
function prepareFollow() {
    // Only fetch 3D code on intent. The chart alone needs neither WebGL nor any GLBs.
    if (!loadingScene && !navigator.connection?.saveData) loadView().catch(() => {});
}
$('follow').addEventListener('pointerenter',prepareFollow);
$('follow').addEventListener('focus',prepareFollow);
async function openFollow() {
    if (following) return;
    following = true;
    if (window.innerWidth <= 860 && drawerOpen) setDrawerOpen(false);
    updateInspector();
    const version = ++viewVersion;
    $('map').hidden = !directing; $('scene').hidden = false;
    $('follow').textContent = '返回海图'; viewHint();
    $('view-status').textContent = '正在加载三维海面…'; $('view-status').hidden = false;
    try {
        loadingScene ??= loadView().then(m => m.createFleetView($('scene'), id => {
            if (following) select(id);
        }, units(), selected, releaseDirector));
        scene = await loadingScene;
    } catch {
        loadingScene = null;
        if (version === viewVersion) {
            exitFollow();
            $('hint').textContent = '三维显示中断，已切回实时海图。';
        }
    }
}

function phase() {
    const playing = Boolean(game && !game.winner);
    $('blue-flagship-picker').disabled = Boolean(game);
    $('start').hidden = Boolean(game); $('pause').hidden = !playing; $('speed').hidden = !playing && !review;
    $('phase').textContent = review ? '赛后回放' : !game ? '布阵阶段' : game.winner ? '对局结束' : game.paused ? '已暂停' : '交战阶段';
    $('pause').textContent = game?.paused ? '继续' : '暂停'; $('speed').textContent = speed + '×';
    $('field').classList.toggle('live',playing || Boolean(review));
    $('result').hidden = !game?.winner || Boolean(review);
    $('review-controls').hidden = !review;
    $('layout-tools').hidden = Boolean(game);
    $('ai-enabled').disabled = Boolean(game?.winner);
    renderFlagshipCards();
    renderTitleSummary();
    if (review) $('review-play').textContent = review.playing ? '暂停' : '播放';
    if (game?.winner && !review) {
        $('highlights').hidden = !recording.shots.length;
        $('result-title').textContent = game.winner === 'draw' ? '双方战平' : teamNames[game.winner] + '获胜';
        const flags = game.units.filter(u => !u.slot);
        $('result-detail').textContent = (game.time >= LIMIT ? '时间到。' : '旗舰决胜。') +
            flags.map(u => name(u) + ' ' + percent(u) + '%').join(' / ');
        const report = $('result-report');
        report.replaceChildren();
        for (const side of SIDES) {
            const losses = game.units.filter(u => u.side === side && !u.hp);
            const planes = losses.filter(isAir).length;
            const row = element('div','losses '+side);
            row.append(element('strong','',teamNames[side]),element('span','',
                '损失 '+(losses.length-planes)+' 艘舰船　'+planes+' 架飞机'));
            report.append(row);
        }
        report.append(element('div','turns',styleLabel(game)+' · 领先易手 '+recording.leadChanges+' 次'));
    }
    viewHint(); updateLog();
}

const soundToggle = $('sound-enabled'), soundVolume = $('sound-volume');
const sound = new FleetSound(() => {
    soundToggle.checked = false;
    soundVolume.disabled = true;
    soundToggle.title = '音频未能启动，点击重试';
});
try {
    soundToggle.checked = localStorage.getItem('fleet.sound.enabled') !== 'false';
    const saved = localStorage.getItem('fleet.sound.volume');
    if (saved !== null && Number.isFinite(Number(saved))) soundVolume.value = saved;
} catch { /* Browser storage is optional. */ }
function syncSound() {
    const volume = Number(soundVolume.value);
    soundVolume.disabled = !soundToggle.checked;
    soundVolume.setAttribute('aria-valuetext', volume+'%');
    sound.setVolume(volume/100);
    const playing = review ? review.playing : game && !game.paused && (!game.winner || finishing);
    sound.setActive(Boolean(soundToggle.checked && volume && !document.hidden && playing), displayTime());
}
function changeSound() {
    soundToggle.title = '';
    try {
        localStorage.setItem('fleet.sound.enabled',String(soundToggle.checked));
        localStorage.setItem('fleet.sound.volume',soundVolume.value);
    } catch { /* Continue with this session's setting. */ }
    syncSound();
}
soundToggle.onchange = soundVolume.oninput = changeSound;
document.addEventListener('visibilitychange',syncSound);
window.addEventListener('pagehide',() => sound.setActive(false,displayTime()));
window.addEventListener('pageshow',syncSound);
syncSound();

function begin() {
    sound.setActive(false,displayTime());
    ai.reset(); finishing = false; endingAge = 0; review = null;
    releaseDirector();
    const seed = Math.floor(Math.random()*0x100000000);
    game = startGame(layout,!game && following ? previewTime : null,seed,matchStyle(seed));
    accumulator = 0; speed = 1;
    recording = new FleetReplay(game);
    $('moments').replaceChildren(); $('match-log').open = false;
    if (window.innerWidth <= 860 && drawerOpen) setDrawerOpen(false);
    select(selected); phase(); syncSound();
}
$('start').onclick = $('again').onclick = begin;
$('enter-command').onclick = () => setScreen('command');
$('quick-start').onclick = () => { setScreen('command'); begin(); };
$('back-to-title').onclick = () => {
    if (game && !game.winner && !game.paused) {
        game.paused = true; phase(); syncSound();
    }
    exitFollowFullscreen();
    setScreen('title');
};
$('drawer-toggle').onclick = () => setDrawerOpen(!drawerOpen);
$('edit').onclick = () => {
    ai.reset(); game = null; recording = null; review = null; accumulator = 0;
    exitFollow(); setDrawerOpen(true); select(selected); phase(); syncSound();
};
$('review-open').onclick = () => { openReview(); $('review-play').focus(); };
$('highlights').onclick = () => {
    const clips = highlightClips(recording);
    if (!clips.length) { $('review-open').click(); return; }
    openReview(clips[0].start,clips[0].id);
    review.clips = clips;
    $('clip-track').replaceChildren(...clips.map(() => element('i')));
    startDirector();
    if (review.clips) jumpToClip(0);
    $('review-play').focus();
};
$('clip-prev').onclick = () => jumpToClip(review.index-1);
$('clip-next').onclick = () => jumpToClip(review.index+1);
$('clip-exit').onclick = () => {
    review.clips = null;
    viewHint(); $('review-play').focus();
};
$('review-close').onclick = () => {
    review = null; exitFollow(); select(selected); phase(); syncSound();
    $('review-open').focus();
};
$('review-play').onclick = () => {
    if (!review.playing) {
        if (review.clips && review.time >= review.clips.at(-1).end) jumpToClip(0);
        else if (review.time >= recording.duration) { review.timeline = {}; showReviewTime(0); }
    }
    review.playing = !review.playing;
    phase(); updateStats(); syncSound();
};
$('review-seek').oninput = event => {
    review.clips = null;
    review.playing = false; review.timeline = {};
    showReviewTime(Number(event.target.value));
    updateStats(); phase(); syncSound();
};
$('layout-reset').onclick = () => {
    const defaults = defaultLayout();
    layout.forEach((unit,i) => Object.assign(unit, defaults[i]));
    refreshFlagship(blueFlagship);
    fittingView = null; select(selected); saveLayout();
};
$('pause').onclick = () => { game.paused = !game.paused; phase(); syncSound(); };
$('speed').onclick = () => { speed = speed === 1 ? 2 : 1; phase(); };
$('teams').onclick = e => {
    const side = e.target.closest('button')?.dataset.side;
    if (side) select(side + activeUnit().slot);
};
function changeModel(unit, model) {
    if (game) return;
    fittingView = null; unit.model = model;
    if (unit.slot === 0) refreshFlagship(unit);
    select(unit.id); saveLayout();
}
$('model').onchange = e => changeModel(activeUnit(), e.target.value);
$('blue-flagship-picker').onchange = e => changeModel(blueFlagship, e.target.value);
$('policy').onchange = e => { if (!game) { activeUnit().policy = e.target.value; updateStats(); saveLayout(); } };
$('follow').onclick = () => following ? exitFollow() : openFollow();
$('overview').onclick = exitFollow;
fullscreenButton.onclick = async () => {
    if (document.fullscreenElement === followField || followField.classList.contains('is-expanded')) {
        exitFollowFullscreen();
        return;
    }
    const version = viewVersion;
    if (document.fullscreenEnabled && followField.requestFullscreen) {
        fullscreenButton.disabled = true;
        try {
            await followField.requestFullscreen();
            if (version !== viewVersion) exitFollowFullscreen();
            updateFullscreenButton();
            return;
        } catch {
            // Embedded browsers can deny fullscreen. Fill the tab instead.
        } finally {
            fullscreenButton.disabled = false;
        }
    }
    if (following && version === viewVersion) followField.classList.add('is-expanded');
    updateFullscreenButton();
};
if (pageFullscreenButton) {
    if (!document.fullscreenEnabled) pageFullscreenButton.hidden = true;
    pageFullscreenButton.onclick = async () => {
        try {
            if (document.fullscreenElement) await document.exitFullscreen();
            else await $('fleet-shell').requestFullscreen();
        } catch {
            pageFullscreenButton.hidden = true;
        }
        updateFullscreenButton();
    };
}
document.addEventListener('fullscreenchange',updateFullscreenButton);
document.addEventListener('keydown',event => {
    if (!followField.classList.contains('is-expanded')) return;
    if (event.key === 'Escape') {
        event.preventDefault();
        exitFollowFullscreen();
    } else if (event.key === 'Tab') {
        const buttons = [...followField.querySelectorAll('button:enabled,summary,[tabindex="0"]')]
            .filter(node => node.getClientRects().length > 0);
        const index = buttons.indexOf(document.activeElement);
        if (index < 0 || index === (event.shiftKey ? 0 : buttons.length-1)) {
            event.preventDefault();
            buttons[event.shiftKey ? buttons.length-1 : 0].focus();
        }
    }
});
$('fitting-view').onclick = () => {
    releaseDirector();
    const views = cameraViews(activeUnit());
    fittingView = views[(views.indexOf(fittingView)+1)%views.length];
    updateInspector();
};
$('ai-enabled').onchange = () => {
    ai.reset();
    if (!$('ai-enabled').checked && game && !game.winner) {
        for (const u of game.units) { u.modelUntil = 0; u.nextChoice = 0; }
        recording.checkpoint(game);
    }
    renderTitleSummary();
};
$('rules-open').onclick = () => $('rules').showModal();
$('scene').addEventListener('webglcontextlost', e => {
    e.preventDefault(); scene?.stopInput(); scene = null; loadingScene = null; exitFollow();
    $('hint').textContent = '三维显示中断，已切回实时海图。';
});

options($('blue-flagship-picker'), FLEETS.blue[0].map(id => [id, MODELS[id][0]]), blueFlagship.model);
initMap(); refreshFlagship(blueFlagship); updateLayoutTools(); select(selected); phase();
if (!$('layout-reset').disabled) $('layout-status').textContent = '已载入上次布阵';
document.addEventListener('fleetlanguagechange', () => {
    if (!following) {
        paintChart($('chart'), $('exchange'));
        updateMap();
    }
    renderFlagshipCards();
    renderTitleSummary();
    if (game) updateInspector();
});
new ResizeObserver(drawIntegrity).observe($('integrity-chart'));
let previous = performance.now(), lastMap = 0, lastUI = 0, lastView = 0, lastTimeline;
function frame(now) {
    requestAnimationFrame(frame);
    const elapsed = Math.min((now - previous) / 1000, .25); previous = now;
    if (document.hidden) return;
    if (!game && following) previewTime += elapsed;
    if (game && !game.winner && !game.paused) {
        if ($('ai-enabled').checked && ai.update(game, now)) recording.checkpoint(game);
        const before = displayTime();
        accumulator += elapsed * speed;
        while (accumulator >= STEP && !game.winner) {
            stepGame(game, STEP); recording.record(game); accumulator -= STEP;
        }
        if (now - lastMap >= 50) { updateMap(); lastMap = now; }
        const time = displayTime();
        const impact = game.hits.some(h => h.hpLoss && h.time+h.impactDelay > before && h.time+h.impactDelay <= time);
        if (game.winner) {
            ai.reset(); finishing = true;
            $('pause').hidden = true; $('speed').hidden = true;
        }
        if (impact || now - lastUI >= 180 || game.winner) { updateStats(); updateLog(); lastUI = now; }
    }
    if (finishing) {
        endingAge += elapsed * speed;
        if (now - lastMap >= 50) { updateMap(); lastMap = now; }
        if (now - lastUI >= 180) { updateStats(); lastUI = now; }
        if (displayTime() >= recording.duration) {
            updateMap(); updateStats();
            finishing = false; exitFollow(); phase(); syncSound();
        }
    }
    // Give the camera its full two-second lead-in even on the first model load.
    const loadingCloseup = review?.timeline.closeup?.id === selected && following && loadingScene && !scene?.settled(selected);
    const clip = review?.clips?.[review.index];
    const loadingClip = clip && (!scene || !directedShot || !shotReady(directedShot));
    if (review?.playing && !loadingCloseup && !loadingClip) {
        const end = clip?.end ?? recording.duration;
        const next = review.time + elapsed*speed;
        if (clip && next >= end && review.index+1 < review.clips.length) {
            jumpToClip(review.index+1);
        } else if (next >= end) {
            showReviewTime(end);
            review.playing = false; phase(); syncSound();
        } else showReviewTime(next);
        if (now - lastUI >= 120 || !review.playing) { updateStats(); updateLog(); lastUI = now; }
    }
    // After a replay jump the first audio mix must use the new waterline.
    if (directing) directView();
    const timeline = review?.timeline ?? game;
    if (following && scene && (now - lastView >= 32 || timeline !== lastTimeline)) {
        lastView = now;
        lastTimeline = timeline;
        const time = game ? displayTime() : previewTime;
        let status = scene.render(units(), selected, shownGame(), time, poseBlend(), time, fittingView, timeline, directedShot);
        if (directedShot) {
            const ready = shotReady(directedShot);
            $('map').hidden = ready;
            if (!ready) status = '正在加载单位模型…';
        }
        $('view-status').textContent = status; $('view-status').hidden = !status;
        if (!$('tactical').hidden && $('tactical').open && $('map').hidden && now-lastInset >= 66) {
            contacts = drawInset($('inset'), units(), selected, time, poseBlend(), scene.yaw);
            lastInset = now;
        }
    }
    if (game) sound.tick(shownGame(),displayTime(),speed,following ? activeUnit() : null,
        scene?.yaw || 0,following ? scene?.fireSources : undefined);
}
requestAnimationFrame(frame);
