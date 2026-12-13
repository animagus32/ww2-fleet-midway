import test from 'node:test';
import assert from 'node:assert/strict';
import {english} from '../lib/i18n/translate.mjs';

test('live labels retain their identifiers, counts and English argument order', () => {
    for (const [source, expected] of [
        ['北安普敦舰队，护航 2，哈曼号', 'Northampton fleet, Escort 2, Hammann'],
        ['约克城号 · 第 3 架离舰。拖动飞机可改变它的集合点。',
            'Yorktown · Launch number 3. Drag the aircraft to change its rendezvous point.'],
        ['零式战斗机 4 号机完成补弹', 'Zero fighter 4 finished rearming'],
        ['耐久 75%　最近交锋 · 舰炮（舰艏炮塔）', 'Integrity 75% · Last engagement · Naval gun (Bow turret)'],
        ['切换回放速度，当前 4 倍', 'Change replay speed, currently 4×'],
        ['虎 II · 虎王 · 5 格装甲', 'Tiger II · King Tiger · 5 armor points'],
        ['我方 3 辆', 'Allies (3)'],
        ['我方胜利 · 敌方 4 辆战车已全歼', 'Victory · All 4 enemy tanks destroyed'],
        ['+ M4 谢尔曼', '+ M4 Sherman'],
        ['中心广场', 'Town square'],
        ['  播放 ', '  Play '],
        ['未击穿 · 敌车装甲挡下炮弹 · 车体正面 · 0 伤害', 'Non-penetration · Enemy armor stopped the shell · Hull front · 0 damage'],
        ['未击穿 · 我车装甲挡下来弹 · 炮塔左侧 · 0 伤害', 'Non-penetration · Your armor stopped the shell · Turret left side · 0 damage'],
        ['车体首上', 'Upper glacis'],
        ['履带悬挂', 'Tracks'],
        ['动力舱', 'Engine deck'],
        ['履带受损 4.2s', 'Tracks 4.2s'],
        ['跳弹 68°', 'Ricochet 68°'],
        ['击毁 +150', 'Destroyed +150'],
        ['穿透 −1', 'Pen −1'],
    ]) assert.equal(english(source), expected);
});

test('the battle instrument panel and compass stay readable in English', () => {
    for (const [source, expected] of [
        ['车速', 'Speed'],
        ['挡位', 'Gear'],
        ['空挡', 'Neutral'],
        ['前进', 'Forward'],
        ['倒车', 'Reverse'],
        ['炮管仰角', 'Gun elevation'],
        ['北', 'N'],
        ['东北', 'NE'],
        ['东', 'E'],
        ['东南', 'SE'],
        ['南', 'S'],
        ['西南', 'SW'],
        ['西', 'W'],
        ['西北', 'NW'],
    ]) assert.equal(english(source), expected);
});

test('the respawn countdown, reinforcement waves and battle report read in English', () => {
    for (const [source, expected] of [
        ['7.0 秒', '7.0 s'],
        ['敌方增援 · 第 2 波', 'Enemy reinforcements · Wave 2'],
        ['广场陷入争夺', 'The square is contested'],
        ['战局结算', 'Battle Report'],
        ['冷却 1.2 秒', 'Cooldown 1.2 s'],
    ]) assert.equal(english(source), expected);
    assert.doesNotMatch(english('敌方增援 · 第 2 波'), /\p{Script=Han}/u);
});

test('photo captions keep the complete description when it contains punctuation', () => {
    const note = '从两队入场到烟幕散去，沿十一段镜头看完整交锋。';
    assert.equal(english('路口交锋。' + note), 'At the crossroads. ' + english(note));
    assert.doesNotMatch(english(note), /\p{Script=Han}/u);
});
