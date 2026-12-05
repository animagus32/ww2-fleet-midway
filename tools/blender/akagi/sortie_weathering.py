"""Packed, metre-registered paint wear, deck traffic and weather streaks."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

from forms import clipped, loft, material, materials, part, parts, pipe, rod
from water import noise, raised
from ship import LIFTS, deckz


def packed_map(name, channels):
    h, w = channels[0].shape
    pixels = np.ones((h, w, 4), np.float32)
    for channel, values in enumerate(channels):
        pixels[:, :, channel] = np.clip(values, 0, 1)
    image = bpy.data.images.new(name, width=w, height=h, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def deck_mask():
    width, height = 3840, 544
    x = np.linspace(-132, 132, width, dtype=np.float32)[None, :]
    y = np.linspace(-18, 18, height, dtype=np.float32)[:, None]
    seed = random.Random(429)
    broad = noise(x, y, 3.6, 72)
    fine = noise(x, y, .32, 39)
    grain = noise(x, y * 4.3, .25, 99)
    traffic = np.zeros((height, width), np.float32)
    for j in range(36):
        mid = seed.uniform(-99, 84)
        length = seed.uniform(5.5, 35)
        center = seed.choice([-5.7, -.5, 5.2]) + seed.uniform(-1.3, 1.3)
        for side in [-1, 1]:
            curve = center + side*1.56 + .30*np.sin(x*.042+j) + .10*np.sin(x*.13+j)
            path = np.exp(-((y-curve)/seed.uniform(.10, .26))**2)
            path *= np.exp(-((x-mid)/length)**4) * (.17+.53*fine)
            traffic = np.maximum(traffic, path)
    grease = np.zeros_like(traffic)
    for j in range(64):
        xx = seed.uniform(-104, -24)
        yy = seed.choice([-5.9, 5.8]) + seed.uniform(-1.9, 1.9)
        sx, sy = seed.uniform(.16, 1.05), seed.uniform(.10, .43)
        blot = np.exp(-((x-xx)/sx)**2-((y-yy)/sy)**2)
        grease = np.maximum(grease, blot * (.38+.69*fine)*seed.uniform(.41, .82))
    # The bridge-side work station gets small irregular drips, with scuffs at the aisle.
    for xx,yy,rx,ry in [(-14.7,12.31,.62,.23),(-13.7,12.7,.35,.17),(-13.53,12.03,.15,.11),
                         (-15.24,12.51,.19,.14),(-14.48,11.98,.095,.08),(-16.3,13.16,.54,.14)]:
        stain=np.exp(-((x-xx)/rx)**2-((y-yy)/ry)**2)
        grease=np.maximum(grease,stain*(.34+.67*fine))
    foot = np.exp(-((y-11.7)/.96)**2) * np.exp(-((x+15)/25)**4)
    rub = np.maximum(traffic, foot*.48)
    worn_paint = raised((grain*.53+fine*.31+broad*.16 + rub*.18-.54)*8)
    wear = raised(.10+.28*broad+rub*1.08)
    return packed_map('Deck • rubber, oil, chipped paint / ship XY', [wear, grease, worn_paint])


def shell_mask():
    x = np.linspace(-132, 132, 2560, dtype=np.float32)[None, :]
    z = np.linspace(-2, 21, 256, dtype=np.float32)[:, None]
    seed = random.Random(1212)
    oxide = np.zeros((256, 2560), np.float32)
    for j in range(95):
        xx=seed.uniform(-122,120)
        start=seed.choice([3.7,5.94,7.05,8.05,11.2,13.2])
        length=seed.uniform(.45,2.45)
        dx=xx+.038*(start-z)+.015*np.sin(z*1.9+j)
        rust=np.exp(-((x-dx)/seed.uniform(.05,.21))**2) * np.exp(-np.maximum(start-z,0)/length)
        oxide=np.maximum(oxide,rust*raised((start-z)*7+.2)*seed.uniform(.29,.75))
    oxide*=.51+.65*noise(x,z,.24,631)
    salt=np.exp(-((z-1.22-.18*np.sin(x*.1))/.77)**2)*(.10+.56*noise(x,z,.83,62))
    return packed_map('Freeboard • runoff and dried salt / ship XZ', [oxide,salt,np.zeros_like(oxide)])


def sample_map(tree, image, scales, offset, vertical=False):
    nodes, link = tree.nodes, tree.links.new
    pos = nodes.new('ShaderNodeNewGeometry')
    coords = pos.outputs['Position']
    if vertical:
        split = nodes.new('ShaderNodeSeparateXYZ'); link(coords, split.inputs[0])
        pack = nodes.new('ShaderNodeCombineXYZ')
        link(split.outputs['X'],pack.inputs['X']);link(split.outputs['Z'],pack.inputs['Y'])
        coords=pack.outputs[0]
    field=nodes.new('ShaderNodeVectorMath');field.operation='MULTIPLY_ADD'
    link(coords,field.inputs[0]);field.inputs[1].default_value=scales;field.inputs[2].default_value=offset
    tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='CLIP'
    link(field.outputs[0],tex.inputs[0])
    split=nodes.new('ShaderNodeSeparateColor');link(tex.outputs['Color'],split.inputs[0])
    return split.outputs


def stain(tree, shader, factor, tint, strength, blend='MIX'):
    nodes, link=tree.nodes,tree.links.new
    color=shader.inputs['Base Color']
    old=color.links[0].from_socket if color.is_linked else None
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type=blend
    if old: link(old,mix.inputs[1])
    else: mix.inputs[1].default_value=color.default_value[:]
    mix.inputs[2].default_value=(*tint,1)
    scale=nodes.new('ShaderNodeMath');scale.operation='MULTIPLY'
    scale.inputs[1].default_value=strength;link(factor,scale.inputs[0]);link(scale.outputs[0],mix.inputs[0])
    link(mix.outputs[0],color)


def conform_paint(batch):
    """Split paint at changes in deck surface so each stripe lies flush."""
    def cut(polygon, axis, value):
        halves=[[],[]]
        for a,b in zip(polygon,polygon[1:]+polygon[:1]):
            sa, sb = a[axis]-value, b[axis]-value
            if sa<=0: halves[0].append(a)
            if sa>=0: halves[1].append(a)
            if sa*sb<0:
                t=sa/(sa-sb)
                intersection=tuple(a[k]+t*(b[k]-a[k]) for k in (0,1))
                for half in halves: half.append(intersection)
        return [poly for poly in halves if len(poly)>=3]
    paint_ids={batch.slots['Ivory'],batch.slots['Oxide marking']}
    keep=[]; replacements=[]
    for face,mid,smooth in zip(batch.faces,batch.ids,batch.smooth):
        if mid not in paint_ids:
            keep.append((face,mid,smooth));continue
        polygon=[tuple(batch.verts[i][:2]) for i in face]
        polygons=[polygon]
        for axis,stops in [(0,[-113.5,111.5]+[x+s*(l/2+.11) for x,l,w in LIFTS for s in [-1,1]]),
                           (1,[s*(w/2+.11) for x,l,w in LIFTS for s in [-1,1]])]:
            for value in stops:
                if min(v[axis] for v in polygon)<value<max(v[axis] for v in polygon):
                    polygons=[half for poly in polygons for half in cut(poly,axis,value)]
        for poly in polygons:
            x=sum(v[0] for v in poly)/len(poly);y=sum(v[1] for v in poly)/len(poly)
            height=.028 if -113.5<x<111.5 else 0
            if any(abs(x-ox)<l/2+.11 and abs(y)<w/2+.11 for ox,l,w in LIFTS):height=.091
            replacements.append(([(u,v,deckz(u)+height+.003) for u,v in poly],mid))
    used=sorted({i for face,_,_ in keep for i in face});remap={old:new for new,old in enumerate(used)}
    batch.verts=[batch.verts[i] for i in used]
    batch.faces=[tuple(remap[i] for i in face) for face,_,_ in keep]
    batch.ids=[mid for _,mid,_ in keep];batch.smooth=[smooth for _,_,smooth in keep]
    names={v:k for k,v in batch.slots.items()}
    for vertices,mid in replacements:
        batch.geom(vertices,[tuple(range(len(vertices)))],names[mid])


def deck_finish():
    traffic=deck_mask()
    for name,mat in list(materials.items()):
        if not name.startswith('Hinoki '): continue
        tree=mat.node_tree; bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        channels=sample_map(tree,traffic,(1/264,1/36,0),(.5,.5,0))
        stain(tree,bs,channels['Red'],(.10,.089,.065),.72)
        stain(tree,bs,channels['Green'],(.034,.031,.026),.87)
    marks=next(p for p in parts.values() if p.name.startswith('10 • April'))
    conform_paint(marks)
    # Weather through the paint to the actual underlying individual planks.
    for base in ['Ivory','Oxide marking']:
        paint=materials[base].copy()
        paint.name='Scuffed deck paint • '+base
        materials[paint.name]=paint
        marks.slots={paint.name if k==base else k:v for k,v in marks.slots.items()}
        tree=paint.node_tree; link=tree.links.new
        channel=sample_map(tree,traffic,(1/264,1/36,0),(.5,.5,0))['Blue']
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        # Small splinters run with the wood grain, while the packed density map
        # controls where pedestrian and tyre wear can break through the paint.
        pos=tree.nodes.new('ShaderNodeNewGeometry')
        stretch=tree.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
        link(pos.outputs['Position'],stretch.inputs[0]);stretch.inputs[1].default_value=(9,52,13)
        grain=tree.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=1;grain.inputs['Detail'].default_value=2
        link(stretch.outputs[0],grain.inputs['Vector'])
        mix=tree.nodes.new('ShaderNodeMath');mix.operation='MULTIPLY_ADD'
        link(channel,mix.inputs[0]);mix.inputs[1].default_value=.26;link(grain.outputs['Fac'],mix.inputs[2])
        fade=tree.nodes.new('ShaderNodeMapRange');fade.inputs['From Min'].default_value=.647
        fade.inputs['From Max'].default_value=.766;link(mix.outputs[0],fade.inputs[0])
        blend=tree.nodes.new('ShaderNodeMixShader')
        link(fade.outputs[0],blend.inputs[0]);link(bs.outputs[0],blend.inputs[1])
        transparent=tree.nodes.new('ShaderNodeBsdfTransparent');link(transparent.outputs[0],blend.inputs[2])
        output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL');link(blend.outputs[0],output.inputs['Surface'])
    dry=shell_mask()
    shell=next(p for p in parts.values() if p.name.startswith('01 • Faired'))
    mat=materials['Hull grey'].copy();mat.name='Shell • streaked dockyard grey'
    materials[mat.name]=mat;shell.slots={mat.name if k=='Hull grey' else k:v for k,v in shell.slots.items()}
    tree=mat.node_tree; bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    ch=sample_map(tree,dry,(1/264,1/23,0),(.5,2/23,0),True)
    stain(tree,bs,ch['Red'],(.167,.063,.026),.80)
    stain(tree,bs,ch['Green'],(.34,.39,.365),.57)


def hemp(name, base):
    material(name,base,.91,0,(6,6,8))
    tree=materials[name].node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    geom=tree.nodes.new('ShaderNodeNewGeometry')
    noise_node=tree.nodes.new('ShaderNodeTexNoise');noise_node.inputs['Scale'].default_value=425
    noise_node.inputs['Detail'].default_value=1.7
    tree.links.new(geom.outputs['Position'],noise_node.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.0038;bump.inputs['Strength'].default_value=.25
    tree.links.new(noise_node.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    shader.inputs['Sheen Weight'].default_value=.18


def canvas_screens(scene):
    col=next(c for c in scene.collection.children if c.name.startswith('03  |'))
    bags=next(p for p in parts.values() if p.col==col and p.name.startswith('13 •'))
    # Reuse the original fixture and replace its uniform canvas runs.
    bags.verts.clear();bags.faces.clear();bags.ids.clear();bags.smooth.clear();bags.slots.clear()
    seed=random.Random(4217)
    tones=[(.48,.423,.315),(.57,.508,.389),(.445,.412,.341),(.62,.565,.443),(.505,.465,.360)]
    for i,tone in enumerate(tones): hemp('Linen screen %d'%i,tone)
    hemp('Waxed marline',(.159,.118,.072))
    for z,l,w,h in [(22.46,9,4.51,1.34),(24.64,8.39,4.55,1.3),(26.77,6.94,3.70,.71)]:
        path=clipped(-4.4,14.55,l+.34,w+.35,.65)
        for start,end in zip(path,path[1:]+path[:1]):
            a,b=Vector((*start,z)),Vector((*end,z))
            tangent=(b-a).normalized(); outward=Vector((tangent.y,-tangent.x,0));up=Vector((0,0,1))
            count=max(2,round((b-a).length/.375)); step=(b-a).length/count
            guides=[[],[]]
            for j in range(count):
                pt=a.lerp(b,(j+.5)/count)
                pt.z+=seed.uniform(-.045,.045)
                angle=seed.uniform(-.095,.095)
                hlocal=h*seed.uniform(.94,1.055)
                bulge=seed.uniform(.194,.243)
                fabric='Linen screen %d'%seed.choices(range(5),[4,5,2,2,5])[0]
                rings=[]
                for level,sw,sd in [(-.52,.69,.69),(-.46,.92,.89),(-.30,1.02,1.02),(-.20,.96,.91),
                                    (-.06,1.02,1.03),(.13,1.02,1.02),(.20,.93,.89),(.32,1,1.02),(.45,.93,.92),(.51,.75,.68)]:
                    points=[]
                    for k in range(16):
                        ang=math.tau*k/16
                        u=math.copysign(abs(math.cos(ang))**.61,math.cos(ang))
                        v=math.copysign(abs(math.sin(ang))**.61,math.sin(ang))
                        points.append(pt+tangent*(u*step*.515*sw + level*angle) +
                                      outward*(v*bulge*sd+.045*level)+up*(hlocal*level))
                    rings.append(points)
                loft(bags,rings,fabric,True)
                # A short return seam gives the squeezed tops a sewn edge.
                c=pt+up*(hlocal*.484)+outward*.117
                rod(bags,c-tangent*step*.27,c+tangent*step*.27,.010,'Waxed marline',n=5)
                for r,v in enumerate([-.20,.20]):
                    anchors=guides[r]
                    anchors.extend([pt-tangent*(step*.47)+outward*bulge*.69+up*(hlocal*v+.011),
                                    pt+outward*(bulge*.94)+up*(hlocal*v-.013),
                                    pt+tangent*(step*.47)+outward*bulge*.69+up*(hlocal*v+.012)])
                if j%4==0:
                    c=pt+tangent*(step*.47)+outward*bulge*.76
                    pipe(bags,[c-up*.26,c+outward*.035,c+up*.24],.015,'Waxed marline',6)
                    pipe(bags,[c+up*.24,c+up*.27+tangent*.042,c+up*.18+tangent*.082],.015,'Waxed marline',6)
            for anchors in guides:
                pipe(bags,anchors,.022,'Waxed marline',6)
