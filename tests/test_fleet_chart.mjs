import test from 'node:test';
import assert from 'node:assert/strict';
import {drawDeparture, drawExchanges, insetContacts, paintChart, pickContact} from '../lib/fleet-chart.mjs';

function chartLayer() {
    const scales = [], labels = [], clears = [];
    const ctx = {
        scale: ratio => scales.push(ratio),
        clearRect: (...rect) => clears.push(rect),
        fillText: text => labels.push(text),
        createLinearGradient: () => ({addColorStop() {}}),
        fillRect() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {}, save() {}, translate() {},
        setLineDash() {}, arc() {}, rotate() {}, closePath() {}, fill() {}, restore() {},
    };
    return {clientWidth:721,clientHeight:467,getContext:()=>ctx,scales,labels,clears};
}

test('the inset picks the nearest visible unit at its interpolated position, including after a rewind', () => {
    const units = [
        {id:'red0',side:'red',slot:0,hp:10,x:20,y:32},
        {id:'red3',side:'red',slot:3,hp:5,x:20,y:32,phase:'roll'},
        {id:'blue3',side:'blue',slot:3,hp:5,x:55,lastX:45,y:32,lastY:32},
        {id:'blue4',side:'blue',slot:4,hp:5,x:50,y:29,phase:'offboard'},
        {id:'blue1',side:'blue',slot:1,hp:0,x:60,y:32,submergedAt:12},
    ];
    const positions = time => insetContacts(units,'red3',time,.5,214,142);
    const after = positions(12);
    assert.deepEqual(after.map(c => c.id),['red0','blue3']);
    assert.equal(after.find(c => c.active).id,'red0');
    assert.equal(pickContact(after,47,71,11),'red0');
    assert.equal(pickContact(after,107,71,11),'blue3');
    assert.equal(pickContact(after,127,71,11),undefined);
    assert.equal(pickContact(positions(11),120,71,18),'blue1');
    assert.equal(pickContact(insetContacts(units,'blue3',12,.5,114,78),57,39,11),'blue3');
});

test('chart reuses its static pixels while clearing motion, resizing and translating independently', t => {
    globalThis.window = {devicePixelRatio:1.3};
    globalThis.document = {documentElement:{lang:'zh-CN'}};
    t.after(() => {delete globalThis.window; delete globalThis.document;});
    const chart = chartLayer(), effects = chartLayer();
    const render = () => paintChart(chart,effects);
    render();
    const count = chart.labels.length;
    assert.deepEqual(chart.labels.slice(-2),['红方海域','蓝方海域']);
    render();
    assert.equal(chart.labels.length,count);
    assert.deepEqual(effects.clears,[[0,0,effects.width/1.3,effects.height/1.3]]);
    chart.clientWidth = effects.clientWidth = 0;
    document.documentElement.lang = 'en';
    render();
    drawDeparture(effects);
    drawExchanges(effects);
    assert.equal(chart.labels.length,count);
    assert.equal(effects.clears.length,1);
    chart.clientWidth = effects.clientWidth = 721;
    render();
    assert.deepEqual(chart.labels.slice(-2),['Red waters','Blue waters']);
    assert.equal(chart.labels.length,count*2);
    chart.clientWidth = effects.clientWidth = 800;
    render();
    assert.equal(chart.width,1040);
    window.devicePixelRatio = 3;
    render();
    assert.deepEqual(chart.scales,[1.3,1.3,1.3,2]);
    assert.deepEqual(effects.scales,[1.3,1.3,2]);
    assert.equal(effects.width,1600);
    assert.equal(chart.height,934);
});
