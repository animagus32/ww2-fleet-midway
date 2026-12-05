"""Midway's low coral terrain and exterior base buildings, shown before the June 4 raid.

Relative island placement and runway arrangement follow the NPS map and 1941 NARA
aerial, NHHC 80-G-451086. Sand Island facilities and shelter types follow the NPS
landmark nomination. Terrain, individual placements and dimensions are compressed
for the exhibit and do not represent a survey or tactical map.
"""
from array import array
from math import cos, hypot, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from forms import MeshPart, loft, material, materials, oval, pipe, rod, sheet

POSITION = (-510, 820, 0)
REVISION = 4
GROUND = 'Atoll ground pigment'
PALETTE = {
    'deep reef': (.072, .23, .24), 'reef': (.12, .33, .31), 'reef crest': (.29, .49, .42),
    'wet coral': (.43, .45, .32), 'bleached coral': (.74, .68, .51),
    'sand': (.58, .52, .37), 'sparse grass': (.30, .34, .17),
    'ground cover': (.20, .26, .12), 'low scrub': (.145, .205, .09),
    'coastal trees': (.09, .172, .075), 'trunk': (.25, .20, .12),
    'asphalt': (.29, .311, .284), 'asphalt light': (.36, .372, .326),
    'asphalt repair': (.314, .323, .28), 'shore foam': (.73, .80, .72),
    'concrete': (.52, .508, .425), 'concrete face': (.412, .414, .36),
    'dark recess': (.084, .100, .09), 'painted siding': (.34, .36, .313),
    'cabinet khaki': (.29, .30, .23), 'aged metal': (.225, .257, .238),
    'red-brown rust': (.30, .205, .137), 'wood': (.34, .29, .185),
    'canvas': (.42, .389, .265), 'canvas highlight': (.48, .445, .31),
    'earth bank': (.44, .42, .278),
}

# Local East/North arrangement. Points are deliberately simplified from the map
# and period photograph, before Sand Island acquired its later airfield.
SAND = ((-332,-140),(-286,-121),(-243,-100),(-201,-79),(-156,-57),(-116,-37),
        (-124,-9),(-115,17),(-79,28),(-53,37),(-58,59),(-75,70),(-109,73),
        (-138,81),(-171,80),(-207,72),(-245,62),(-255,39),(-252,10),
        (-259,-16),(-283,-41),(-299,-70),(-331,-96),(-344,-122))
EAST = ((48,-145),(80,-153),(125,-148),(175,-139),(225,-137),(273,-129),(313,-117),
        (304,-96),(283,-66),(274,-46),(263,-18),(242,18),(226,50),(209,55),
        (196,35),(172,12),(155,-6),(121,-22),(99,-43),(74,-67),(65,-93))
SPIT = ((-28,-68),(-15,-72),(0,-75),(18,-86),(10,-91),(-5,-87),(-22,-81),(-30,-76))
ROADS = (((-142,32),(-111,18),(-78,25)),((-113,38),(-123,7),(-149,-17),(-176,-28)),
         ((-184,-42),(-223,-53),(-254,-74)),((167,-78),(179,-45),(151,-32),(139,-55)))

def m(name):
    return 'Midway 1942 | ' + name

def soften_outline(points, subdivisions=4):
    def sample(a,b,c,d,t):
        return tuple(.5*((2*y)+(-x+z)*t+(2*x-5*y+4*z-k)*t*t+(-x+3*y-3*z+k)*t*t*t)
                     for x,y,z,k in zip(a,b,c,d))
    n=len(points)
    return [sample(points[(i-1)%n],points[i],points[(i+1)%n],points[(i+2)%n],j/subdivisions)
            for i in range(n) for j in range(subdivisions)]

def land_noise(x,y):
    return .45*sin(.094*x+.071*y)+.22*cos(.16*y-.097*x)+.16*sin(.31*x-.19*y)

def land_height(x,y,small=False):
    if small:
        return .80+.08*land_noise(x,y)
    if x>25:
        return 2.78+.09*land_noise(x,y)
    return 2.52+.38*land_noise(x,y)+.18*sin(x*.030+y*.013)

def island(part, outline, center, pigments, small=False):
    waves=soften_outline(outline)
    neighbors=waves[1:]+waves[:1]
    if sum(x*v-y*u for (x,y),(u,v) in zip(waves,neighbors))<0:
        waves.reverse()
    coast=[]
    bands=((1.08,-.64,'reef'),(1.038,-.23,'wet coral'),(1.012,.24,'wet coral'),
           (1.00,.52,'bleached coral'),(.963,1.24,'bleached coral'),
           (.912,1.83,'sand'),(.832,None,'sparse grass'),(.686,None,'ground cover'),
           (.53,None,'ground cover'),(.39,None,'ground cover'),
           (.26,None,'ground cover'),(.13,None,'ground cover'),(.046,None,'ground cover'))
    for factor, height, _ in bands:
        line=[]
        for x,y in waves:
            px=center[0]+(x-center[0])*factor;py=center[1]+(y-center[1])*factor
            level=land_height(px,py,small) if height is None else (height*.38 if small else height)
            if height is not None:
                level+=land_noise(px,py)*.11
            line.append((px,py,level))
        coast.append(line)
    tones=[]
    for row,(_,_,ink) in enumerate(bands):
        colors=[]
        for x,y,z in coast[row]:
            tone='sand' if small and row>=5 else ink
            signal=land_noise(x,y)+.16*sin(x*.43+y*.19)
            amount=.24+.23*signal if tone in ('sparse grass','ground cover') else .04
            a=PALETTE[tone]
            b=PALETTE['sparse grass' if signal>0 else 'low scrub']
            pigment=tuple((u*(1-amount)+v*amount)*(1+.14*signal) for u,v in zip(a,b))
            colors.append((*pigment,1.0))
        tones.append(colors)
    n=len(waves)
    for row in range(len(bands)-1):
        for j in range(n):
            k=(j+1)%n
            p0,p1=coast[row][j],coast[row][k]
            q0,q1=coast[row+1][j],coast[row+1][k]
            offset=len(part.verts)
            for index,color in enumerate((tones[row][j],tones[row][k],tones[row+1][k],tones[row+1][j])):
                pigments[offset+index]=color
            part.geom((p0,p1,q1,q0),[(0,1,2,3)],m('ground pigment'))
    loop=coast[-1]
    face=tuple(range(len(loop)))
    for index,color in enumerate(tones[-1],len(part.verts)):
        pigments[index]=color
    part.geom(loop,[face],m('ground pigment'))

def reef(part, rng):
    # Breaks in the reef edge leave navigable-looking lagoon water in the view.
    def point(angle,radial,height):
        bend=11*sin(5*angle)+8*cos(7*angle)+4*sin(13*angle)
        return ((371+radial+bend)*cos(angle),(216+radial*.6+bend)*sin(angle)-6,height)
    for start,finish in ((-.1,2.55),(3.05,4.61),(4.92,5.98)):
        for i in range(65):
            a=start+(finish-start)*i/65
            b=start+(finish-start)*(i+1)/65
            widths=(-19,-6,2,5+2.2*sin(i*.49),17)
            depths=(-5.4,-4.8,-4.4,-4.05+.15*sin(i*.59),-5.1)
            for k,tone in enumerate(('deep reef','reef','reef crest','deep reef')):
                patch=[point(a,widths[k],depths[k]),point(b,widths[k],depths[k]),
                       point(b,widths[k+1],depths[k+1]),point(a,widths[k+1],depths[k+1])]
                sheet(part,patch,m(tone))
            if rng.random()>.45:
                strip=[point(a+(b-a)*n/4,5+.9*cos(i+n*.8),.08+.10*sin(n+i)) for n in range(5)]
                pipe(part,strip,rng.uniform(.19,.39),m('shore foam'),5)

def rect(part, frame, x,y,z, dx,dy,dz, tone):
    a,b=dx/2,dy/2
    loft(part,[[frame(x+u,y+v,h) for u,v in ((-a,-b),(a,-b),(a,b),(-a,b))]
               for h in (z-dz/2,z+dz/2)],m(tone))

def frame_at(x,y,heading=0):
    ground=land_height(x,y)
    c,s=cos(heading),sin(heading)
    def frame(u,v,z):
        return (x+c*u-s*v,y+s*u+c*v,ground+z)
    return frame

def strip(part, a,b,width,tone,height):
    x,y=a;u,v=b
    length=hypot(u-x,v-y)
    dx,dy=(y-v)*width/(2*length),(u-x)*width/(2*length)
    points=[(x+dx,y+dy),(x-dx,y-dy),(u-dx,v-dy),(u+dx,v+dy)]
    sheet(part,[(px,py,height(px,py)) for px,py in points],m(tone))

def roads(part):
    for path in ROADS:
        for a,b in zip(path,path[1:]):
            strip(part,a,b,3.8,'sand',lambda x,y: land_height(x,y)+.09)

def eastern_airfield(part, rng):
    # Each paved lane continues past its two crossings as seen in aerial 80-G-451086.
    corners=((81,-129),(278,-108),(213,29))
    for i,(p,q) in enumerate(zip(corners,corners[1:]+corners[:1])):
        dx,dy=q[0]-p[0],q[1]-p[1];length=hypot(dx,dy)
        ux,uy=dx/length,dy/length
        a=(p[0]-8*ux,p[1]-8*uy);b=(q[0]+10*ux,q[1]+10*uy)
        level=lambda _x,_y,h=2.93+i*.007: h
        strip(part,a,b,13.7,'bleached coral',lambda x,y: level(x,y)-.04)
        strip(part,a,b,10.7,'asphalt',level)
        for j in range(17):
            t=rng.uniform(.05,.95);l=rng.uniform(1.7,8.0);w=rng.uniform(.35,1.8);edge=rng.uniform(-4.0,4.0)
            x=a[0]+(b[0]-a[0])*t-uy*edge;y=a[1]+(b[1]-a[1])*t+ux*edge
            strip(part,(x-.5*l*ux,y-.5*l*uy),(x+.5*l*ux,y+.5*l*uy),w,
                  rng.choice(('asphalt repair','asphalt light')),lambda x,y: level(x,y)+.014)
    return corners

def distance_to_seg(x,y,a,b):
    ux,uy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*ux+(y-a[1])*uy)/(ux*ux+uy*uy)))
    return hypot(x-(a[0]+ux*t),y-(a[1]+uy*t))

def inland(x,y,outline,margin):
    inside=False
    for p,q in zip(outline,outline[1:]+outline[:1]):
        u,v=p;xx,yy=q
        if (v>y)!=(yy>y) and x<u+(xx-u)*(y-v)/(yy-v):
            inside=not inside
        if distance_to_seg(x,y,p,q)<margin:
            return False
    return inside

def corrugated_hut(part, x,y,length,width, heading=0, hangar=False):
    f=frame_at(x,y,heading)
    a,b=length/2,width/2;wall=5.8 if hangar else 2.8
    color='painted siding' if hangar else 'wood'
    rect(part,f,0,0,.15,length+.85,width+.85,.46,'concrete face')
    rect(part,f,0,0,wall/2,length,width,wall,color)
    for side in (-1,1):
        edge=b*side
        roof=[f(-a,edge,wall),f(a,edge,wall),f(a,0,wall+width*.26),f(-a,0,wall+width*.26)]
        sheet(part,roof if side<0 else roof[::-1],m('aged metal'))
        for i in range(1,round(length/1.15)):
            u=(i/round(length/1.15)-.5)*length
            rod(part,f(u,edge,wall+.065),f(u,0,wall+width*.26+.065),.05,
                m('concrete face' if i%4 else 'red-brown rust'),n=4)
        sheet(part,[f(side*a,-b,wall),f(side*a,b,wall),f(side*a,0,wall+width*.26)],m(color))
    if hangar:
        mspan=length*.77
        rect(part,f,0,b+.03,wall*.44,mspan,.16,wall*.88,'dark recess')
        for i in range(11):
            u=mspan*(i/10-.5)
            rect(part,f,u,b+.17,wall*.44,.19,.12,wall*.88,'aged metal')
    else:
        rect(part,f,-a*.5,b+.06,1.0,.8,.12,1.9,'dark recess')
        for u in (-a*.06,a*.52):
            rect(part,f,u,b+.065,1.94,.94,.12,.65,'dark recess')

def sand_lagoon(part):
    corrugated_hut(part,-110,39,31,20,hangar=True)
    # A concrete apron fades down into the lagoon, with panel joins along the ramp.
    for lane in range(6):
        x=-127+5.7*lane
        for j in range(5):
            y=49+7.3*j
            def ramp(px,py):
                return px,py,3.08-3.19*max(0,py-68)/17.5
            sheet(part,[ramp(x,y),ramp(x+5.58,y),ramp(x+5.58,y+7.17),ramp(x,y+7.17)],
                  m('concrete' if (lane+j)%5 else 'concrete face'))
    for x,y,length,width,heading in (
        (-147,53,13,7,.12),(-169,53,13,7,.12),(-166,37,11,6,.08),
        (-130,14,12,6,.055),(-112,10,11,6,.055),(-138,65,10,5,.12),
        (-189,36,10,6,-.03),(-191,22,10,6,-.03)):
        corrugated_hut(part,x,y,length,width,heading)
    # Timber pier and a small cluster of service supplies.
    pier=frame_at(-69,40,.18)
    rect(part,pier,12,.2,-.48,36,5,.50,'wood')
    for i in range(8):
        x=-5+5*i
        for y in (-2.2,2.2):
            rod(part,pier(x,y,-4.8),pier(x,y,-.20),.21,m('trunk'),n=7)
        rect(part,pier,x,0,-.19,.14,5.1,.10,'aged metal')
    for x,y in ((-125,8),(-121,6),(-118,7),(-113,6)):
        f=frame_at(x,y)
        rect(part,f,0,0,.53,1.2,1.03,1.06,'cabinet khaki')

def covered_shelter(part, x,y,heading, rng, pigments):
    # Exposed façade and vegetated roof represent the NPS magazine type.
    f=frame_at(x,y,heading)
    rings=[]
    for level in range(6):
        angle=1.53*level/5
        ring=[]
        for i in range(20):
            theta=i*tau/20
            footprint=cos(angle)*(1+.04*sin(3*theta+.38)+.03*cos(7*theta))
            ring.append(f(8.5*footprint*cos(theta),min(2.76,-1.25+7.0*footprint*sin(theta)),
                          .03+3.75*sin(angle)+.07*cos(3*theta)*cos(angle)))
        rings.append(ring)
    offset=len(part.verts)
    for i,(sx,sy,_) in enumerate(v for ring in rings for v in ring):
        top=(i//20)/5
        amount=.27+.43*top+.13*land_noise(sx,sy)
        pigment=tuple(a*(1-amount)+b*amount for a,b in zip(PALETTE['earth bank'],PALETTE['sparse grass']))
        pigments[offset+i]=(*pigment,1.0)
    loft(part,rings,m('ground pigment'),True)
    rect(part,f,0,3.0,1.64,8.3,.78,3.28,'concrete')
    rect(part,f,0,3.45,1.25,2.08,.11,2.46,'dark recess')
    rect(part,f,0,3.52,2.55,3.1,.32,.20,'concrete face')
    for i in range(8):
        u=rng.uniform(-3.9,3.9);v=rng.uniform(-4,.3)
        tx,ty,tz=f(u,v,3.63-.030*(u*u+(v+1.25)**2))
        oval(part,tx,ty,tz,.49,.64,.135,m('ground cover'),6,3)
    for u in (-3.64,-2.72,-1.7,1.87,3.14):
        h=rng.uniform(.44,1.61)
        sheet(part,[f(u,3.395,3.02),f(u+.32,3.395,3.02),f(u+.19,3.395,3.02-h),
                    f(u+.08,3.395,3.11-h)],m('concrete face'))
    for row in range(2):
        for side in (-1,1):
            for i in range(8):
                cx,cy,cz=f(side*(1.58+i*.65+row*.16),4.48,.20+row*.30)
                oval(part,cx,cy,cz,.36,.31,.18,m(rng.choice(('canvas','canvas highlight'))),8,4)

def low_shelter(part,x,y):
    f=frame_at(x,y,.28)
    rect(part,f,0,0,.97,6.7,5.1,1.94,'concrete face')
    rect(part,f,0,0,2.00,7.25,5.65,.55,'concrete')
    rect(part,f,0,-2.57,1.24,2.10,.09,.36,'dark recess')
    rect(part,f,-3.37,.55,1.21,.09,1.37,.32,'dark recess')

def soft_barrier(part, rng, x,y,heading):
    # A decorative short stretch of low sandbag cover at the airfield edge.
    f=frame_at(x,y,heading)
    for row in range(3):
        for i in range(22-row*2):
            shift=i*.62-6.2+row*.30
            x0,y0,z=f(shift,.30*cos(shift*.28),.18+.28*row)
            oval(part,x0,y0,z,.39,.26,.172,m(rng.choice(('canvas','canvas highlight'))),8,4)

def scrub(part, rng, corners):
    # Leave the runway margins and populated apron free of trees. The low
    # foliage follows the open 1941 landscape rather than the modern atoll.
    for cx,cy,rx,ry,count in ((-205,-30,106,61,175),(169,-70,86,45,88)):
        for i in range(count):
            a=rng.uniform(0,tau);r=rng.uniform(.1,1.)**.54
            x=cx+rx*r*cos(a);y=cy+ry*r*sin(a)
            east=x>0
            if not inland(x,y,EAST if east else SAND,14):
                continue
            if any(distance_to_seg(x,y,a,b)<3.0 for route in ROADS
                   for a,b in zip(route,route[1:])):
                continue
            if east and any(distance_to_seg(x,y,a,b)<12.5 for a,b in zip(corners,corners[1:]+corners[:1])):
                continue
            if not east and ((-177<x<-72 and y>4) or any(hypot(x-u,y-v)<9 for u,v in (
                    (-255,-42),(-285,-76),(-214,-51),(-193,22)))):
                continue
            ground=land_height(x,y)
            h=rng.uniform(.25,1.38) if east or i%7 else rng.uniform(2.8,5.7)
            if h>2:
                rod(part,(x,y,ground-.3),(x+.24,y,ground+h*.70),.13,m('trunk'),.075,5)
                for branch in range(4):
                    direction=branch*tau/4+rng.uniform(-.29,.29)
                    spread=h*rng.uniform(.18,.37)
                    dx,dy=spread*cos(direction),spread*sin(direction)
                    z=ground+h*rng.uniform(.71,1.02)
                    rod(part,(x+.12,y,ground+h*.48),(x+dx,y+dy,z-.13*h),.068,m('trunk'),.027,5)
                    width=h*rng.uniform(.19,.28)
                    oval(part,x+dx,y+dy,z,width,width*rng.uniform(.66,.97),h*.25,
                         m(rng.choice(('low scrub','ground cover','coastal trees'))),8,5)
            else:
                for tuft in range(3):
                    angle=tuft*tau/3+rng.uniform(-.42,.42)
                    dx,dy=h*.32*cos(angle),h*.32*sin(angle)
                    oval(part,x+dx,y+dy,ground+h*rng.uniform(.14,.42),h*.34,h*.29,h*.27,
                         m(rng.choice(('low scrub','ground cover','sparse grass'))),6,3)

def soil_texture():
    # One unique ground projection covers the atoll for both native and GLB.
    name='Midway ground weathering 1942'
    old=bpy.data.images.get(name)
    if old:
        return old
    size=768
    rng=np.random.default_rng(2711)
    def smooth_noise(x_cells,y_cells):
        grid=rng.uniform(-1,1,(y_cells,x_cells))
        def coordinates(cells):
            pos=np.arange(size)*cells/size
            first=pos.astype(int);t=pos-first
            return first,(first+1)%cells,t*t*(3-2*t)
        x,u,horizontal=coordinates(x_cells)
        y,v,vertical=coordinates(y_cells)
        lo=grid[y[:,None],x]*(1-horizontal)+grid[y[:,None],u]*horizontal
        hi=grid[v[:,None],x]*(1-horizontal)+grid[v[:,None],u]*horizontal
        return lo*(1-vertical[:,None])+hi*vertical[:,None]
    grain=sum(weight*smooth_noise(x,y) for x,y,weight in
              ((14,8,.094),(28,16,.102),(56,32,.093),(112,64,.068),(224,128,.044),(448,256,.035)))
    dusty=np.clip(.87+grain,.60,1.0)
    pixels=np.ones((size,size,4),'f')
    for i,tint in enumerate((1,.995,.963)):
        pixels[:,:,i]=dusty*tint
    img=bpy.data.images.new(name,size,size,alpha=False)
    img.pixels.foreach_set(pixels.ravel())
    img.file_format='PNG'
    img.pack()
    return img

def build(col):
    for key,rgb in PALETTE.items():
        name=m(key)
        existing=bpy.data.materials.get(name)
        if existing is not None:
            materials[name]=existing
        else:
            material(name,rgb,.91)
    pigment_material=m('ground pigment')
    if pigment_material not in materials:
        material(pigment_material,(1,1,1),.94)
        tree=materials[pigment_material].node_tree
        color=tree.nodes.new('ShaderNodeVertexColor');color.layer_name=GROUND
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=soil_texture()
        mix=tree.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        tree.links.new(color.outputs['Color'],mix.inputs[6])
        tree.links.new(tex.outputs['Color'],mix.inputs[7])
        shader=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
        tree.links.new(mix.outputs[2],shader.inputs['Base Color'])
    p=MeshPart(col,'midway')
    rng=Random(1942)
    pigments={}
    reef(p,rng)
    island(p,SAND,(-187,-18),pigments)
    island(p,EAST,(174,-70),pigments)
    island(p,SPIT,(-6,-80),pigments,True)
    corners=eastern_airfield(p,rng)
    roads(p)
    sand_lagoon(p)
    covered_shelter(p,-255,-42,.14,rng,pigments)
    covered_shelter(p,-285,-76,.52,rng,pigments)
    low_shelter(p,-214,-51)
    for x,y,length,width,ang in ((152,-77,12,6,.38),(134,-65,11,5,.38),(181,-63,18,8,.28),
                                 (194,-49,15,7,.31),(180,-44,9,5,.38),(162,-42,9,5,.38)):
        corrugated_hut(p,x,y,length,width,ang)
    soft_barrier(p,rng,151,-91,.08)
    soft_barrier(p,rng,198,-76,-.34)
    scrub(p,rng,corners)
    obj=p.finish()
    attr=obj.data.color_attributes.new(name=GROUND,type='FLOAT_COLOR',domain='POINT')
    color_data=array('f',(channel for i in range(len(obj.data.vertices))
                          for channel in pigments.get(i,(1,1,1,1))))
    attr.data.foreach_set('color',color_data)
    obj.data.color_attributes.active_color=attr
    uv=obj.data.uv_layers.new(name='Atoll soil projection')
    coords=np.empty(len(obj.data.vertices)*3,'f');obj.data.vertices.foreach_get('co',coords)
    corners=np.empty(len(obj.data.loops),'i');obj.data.loops.foreach_get('vertex_index',corners)
    projection=(coords.reshape(-1,3)[corners,:2]+(420,242))/(840,484)
    uv.data.foreach_set('uv',np.ascontiguousarray(projection,dtype='f').ravel())
    obj['Atoll version']=REVISION
    obj['Geography']='Sand, Eastern and Spit Islands. June 1942; compressed relief, distances and inferred building positions.'
    return obj

def install(scene):
    """Update the existing shore object while retaining its camera props and transform."""
    old=scene.objects.get('midway')
    if old is None:
        raise ValueError('The exhibit scene is missing the original Midway shore')
    if old.get('Atoll version') == REVISION:
        return old
    draft=build(old.users_collection[0])
    old.data=draft.data
    for key in ('Atoll version','Geography'):
        old[key]=draft[key]
    bpy.data.objects.remove(draft,do_unlink=True)
    return old

def export(path):
    scene=bpy.context.scene
    col=bpy.data.collections.new('Midway export')
    scene.collection.children.link(col)
    obj=build(col)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                              export_animations=False,export_cameras=False,export_lights=False)

if __name__ == '__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]))
