"""Packed, original atmospheric sprites, water disturbance and underwater stage."""
import math
import random
import bpy
import numpy as np
from mathutils import Vector
from forms import MeshPart, materials, oval, pipe, rod, sheet

RNG=random.Random(4406)


def nodes(name):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    tree=mat.node_tree;tree.nodes.clear()
    return mat,tree.nodes.new,tree.links.new


def texture(col,name,kind,seed):
    # Integrate shaded irregular lobes into a straight-alpha render impostor.
    # Multiple independent plates are emitted at different heights in the animation.
    n=256;r=np.random.default_rng(seed)
    y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
    def field(x,y,scale):
        p=r.uniform(-8,8,(4,2));return sum(np.sin((x*cx+y*cy)*scale+px)*np.cos((y*cx-x*cy)*scale+py)
             for (cx,cy),(px,py) in zip([(1.8,.6),(.7,1.3),(1.1,2.2),(.72,1.83)],p))/4
    w=field(x,y,5); fine=field(x,y,14); micro=field(x,y,41)
    X=x+.071*w+.027*fine;Y=y+.059*field(x,y,6)+.020*micro
    rgba=np.zeros((n,n,4),'f')
    def over(color,alpha):
        rgba[:,:,:3]=rgba[:,:,:3]*(1-alpha[:,:,None])+color*alpha[:,:,None]
        rgba[:,:,3]=rgba[:,:,3]*(1-alpha)+alpha
    if kind in ('smoke','burst','fire','mist'):
        # Raymarch a turbulent 3-D density field. The integrated edge stays soft
        # when several independently moving cloudlets overlap at full resolution.
        lattice=r.random((37,37,37)).astype('f')
        def value(px,py,pz):
            ix=np.floor(px).astype(int);iy=np.floor(py).astype(int);iz=int(np.floor(pz))
            fx=px-ix;fy=py-iy;fz=pz-iz
            fx*=fx*(3-2*fx);fy*=fy*(3-2*fy);fz=fz*fz*(3-2*fz)
            a,b=(ix%37),(iy%37);c=(a+1)%37;d=(b+1)%37
            def layer(zz):
                z=zz%37
                return ((lattice[a,b,z]*(1-fx)+lattice[c,b,z]*fx)*(1-fy)
                       +(lattice[a,d,z]*(1-fx)+lattice[c,d,z]*fx)*fy)
            return layer(iz)*(1-fz)+layer(iz+1)*fz
        off=r.uniform(1,19,(4,3))
        for z in np.linspace(-.90,.90,52):
            turbulence=0
            for j,(fr,wt) in enumerate(((3.6,.55),(7.2,.26),(14.4,.135),(28.8,.055))):
                dx,dy,dz=off[j];turbulence+=wt*(value(x*fr+dx,y*fr+dy,z*fr+dz)-.5)
            envelope=.64-np.sqrt((x+.08*w)**2+(y+.06*fine)**2+(.86*z)**2)
            if kind=='fire':
                envelope=.53-np.sqrt((x*(1.16+.32*y)+.13*np.sin(y*8+seed)+.09*w)**2+((y+.18)*.80)**2+z*z)
            density=np.maximum(0,envelope+1.07*turbulence)
            if kind=='fire':
                heat=np.clip(density*2.8+.18-.21*y+.56*turbulence,0,1)
                color=np.stack([.56+.43*heat,.027+.90*heat**2,.006+.38*heat**4],-1)
                alpha=1-np.exp(-density*.79)
            else:
                gy,gx=np.gradient(density)
                lit=np.clip(.48+.30*y+.13*z+(gy*.83-gx*.59)*12+1.24*turbulence,.04,1)
                dark,bright={'smoke':((.016,.018,.022),(.22,.218,.205)),'burst':((.047,.051,.057),(.28,.28,.267)),'mist':((.32,.47,.50),(.91,.96,.94))}[kind]
                color=np.array(dark)+lit[:,:,None]*(np.array(bright)-dark)
                alpha=1-np.exp(-density*(.78 if kind=='mist' else 1.40))
            over(color,alpha)

    else:
        # Individual arcing fingers and falling droplets; positive image Y points up.
        for j in range(225):
            h=r.uniform(.25,1.66);foot=r.normal(0,.075);flare=r.uniform(-.66,.66)
            v=(y+.82)/h
            center=foot+flare*np.maximum(v,0)**1.3+.018*w
            width=r.uniform(.006,.08)*(1.01-np.clip(v,0,1))**.77+.004
            d=np.abs(x-center)/width
            alpha=np.exp(-d*d*1.5)*np.clip(v*10,0,1)*np.clip((1-v)*14,0,1)*np.clip(.64+.45*fine+.35*micro,0,1)
            tint=r.uniform(.48,1.0);color=np.array((.58,.77,.79))*tint
            over(color,alpha*r.uniform(.36,.86))
        for j in range(540):
            cx=r.uniform(-.69,.69);cy=r.uniform(-.65,.86);a=r.uniform(.002,.009)
            if abs(cx)>.16+.57*(cy+.65)/1.51:continue
            d=((x-cx)/a)**2+((y-cy)/(1.8*a))**2
            over(np.array((.74,.86,.86)),np.exp(-d)*.65)
    rgba[:,:,:3]/=np.maximum(rgba[:,:,3:],.00001)
    img=bpy.data.images.new(name,n,n,alpha=True,float_buffer=False)
    img.colorspace_settings.name='Non-Color';img.alpha_mode='STRAIGHT'
    img.pixels.foreach_set(np.clip(rgba,0,1).ravel());img.pack()
    mat,new,link=nodes(name); tex=new('ShaderNodeTexImage');tex.image=img;tex.extension='CLIP'
    e=new('ShaderNodeEmission');link(tex.outputs['Color'],e.inputs[0]);e.inputs[1].default_value=3.4 if kind=='fire' else 1.12
    mix=new('ShaderNodeMixShader');link(tex.outputs['Alpha'],mix.inputs[0]);link(new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1]);link(e.outputs[0],mix.inputs[2]);link(mix.outputs[0],new('ShaderNodeOutputMaterial').inputs['Surface'])
    mat.surface_render_method='BLENDED'
    mesh=bpy.data.meshes.new(name);mesh.from_pydata([(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[],[(0,1,2,3)])
    uv=mesh.uv_layers.new()
    for loop,v in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=v
    mesh.materials.append(mat);return mesh


def transform(ob,p,scale,frame):
    ob.location=p;ob.scale=tuple(max(.00001,k) for k in scale)
    ob.keyframe_insert(data_path='location',frame=frame);ob.keyframe_insert(data_path='scale',frame=frame)


def plate(col,mesh,name,parent,keys,az=0):
    ob=bpy.data.objects.new(name,mesh);col.objects.link(ob);ob.parent=parent
    ob.rotation_euler.z=math.radians(az)
    if keys[0][0]>1:
        f=keys[0][0];ob.hide_render=True;ob.keyframe_insert(data_path='hide_render',frame=1)
        ob.hide_render=False;ob.keyframe_insert(data_path='hide_render',frame=f)
    for f,p,w,h in keys:transform(ob,p,(w,1,h),f)
    end=keys[-1][0]+1
    if end<=960:
        ob.hide_render=True;ob.keyframe_insert(data_path='hide_render',frame=end)
    return ob


def effects(scene,col,deck,course):
    bank={k:[texture(col,'Plate • '+k+' %d'%i,k,19+j*31+i) for i in range(count)] for j,(k,count) in enumerate([('smoke',4),('burst',3),('fire',3),('water',2),('mist',2)])}
    def plume(t0,x,y,height):
        for j in range(6):
            f=t0+j*2;dx=RNG.uniform(-3,3);dy=RNG.uniform(-3,3);h=height*RNG.uniform(.61,1)
            plate(col,bank['water'][j%2],'Splash • curtain %d'%j,course,[
                (f,(x+dx,y+dy,0),.5,.2),(f+8,(x+dx,y+dy,h*.40),h*.27,h*.49),
                (f+19,(x+dx-1,y+dy,h*.48),h*.37,h*.58),(f+34,(x+dx-3,y+dy,h*.29),h*.42,h*.40),
                (f+51,(x+dx-5,y+dy,0),h*.47,.25)],RNG.uniform(-28,28))
        for j in range(9):
            f=t0+7+j*2;a=RNG.uniform(0,math.tau); rr=RNG.uniform(2,10);dx=rr*math.cos(a);dy=rr*math.sin(a)
            plate(col,bank['mist'][j%2],'Spindrift at waterline',course,[
                (f,(x+dx,y+dy,.2),.3,.1),(f+16,(x+dx,y+dy,2.2),5.8,3.3),
                (f+45,(x+dx*1.8-6,y+dy*1.6,.5),8,.9),(f+64,(x+dx*2-10,y+dy*2,.08),3,.08)],18)
    plume(690,18,-47,36);plume(750,-57,49,46)
    for j in range(73):
        f=735+j*3;x=-5+RNG.uniform(-5.5,5.5);y=RNG.uniform(-5,5)
        gust=RNG.uniform(-13,13);drift=RNG.uniform(-3,12)
        h=RNG.uniform(16,36);r=RNG.uniform(6.3,13.5)
        plate(col,bank['smoke'][j%4],'Hangar smoke • windborne billow %02d'%j,course,[
            (f,(x,y,21),1.1,1.3),(f+15,(x-2,y+1,24.3),5.8,5.1),
            (f+45,(x-10,y+2,29),r,r*.91),(f+101,(x-30+gust,y+5+drift,21+h),r*1.49,r*1.22),
            (f+185,(x-67+2*gust,y+11+drift,35+h),r*1.85,r*1.48),(f+246,(x-106+3*gust,y+15+drift,52+h),.5,.5)],RNG.uniform(-27,14))
    for j in range(16):
        f=735+j*3;x=-7+RNG.uniform(-4,4);y=RNG.uniform(-5.5,3)
        plate(col,bank['fire'][j%3],'Flash inside hangar',course,[
            (f,(x,y,20.7),.12,.15),(f+4,(x-1,y,23.9),4,5.5),(f+11,(x-3,y,25.8),4.8,3.4),
            (f+21,(x-6,y+1,27),.15,.12)],8)
    # Spatially separated smoke puffs, held long enough to read against the sky.
    for j in range(24):
        f=RNG.choice([*range(166,275),*range(456,673)]);t=(f-1)/24
        if t<13:
            x=-345+(t-6)*61+RNG.uniform(-50,130);y=RNG.uniform(-32,98);z=RNG.uniform(63,114)
        else:
            u=(t-18)/9;x=-570+u*620+RNG.uniform(-62,75);y=-275+u*283+RNG.uniform(-45,50);z=440-u*410+RNG.uniform(-15,65)
        ob=plate(col,bank['burst'][j%3],'Airburst • drifting smoke',course,[
            (f,(x,y,z),.22,.2),(f+4,(x,y,z),3.2,3.0),(f+18,(x-2,y,z+1),4.9,4.1),
            (f+45,(x-7,y+1,z+3),6.2,4.1),(f+67,(x-13,y+3,z+5),.18,.15)],-18)
    light=bpy.data.lights.new('Reflected flash • amber','POINT');light.color=(1,.26,.04);light.shadow_soft_size=5
    ob=bpy.data.objects.new(light.name,light);col.objects.link(ob);ob.parent=deck;ob.location=(-7,-5,19)
    for f,power in [(1,0),(734,0),(738,150000),(745,36000),(752,85000),(775,12000),(801,0)]:
        light.energy=power;light.keyframe_insert(data_path='energy',frame=f)


def underwater(col,sub,origin):
    # A very distant backlit water column gives the submarine shot its own marine light.
    mat,new,link=nodes('Pelagic water • veiled sunlight')
    tex=new('ShaderNodeTexCoord');sep=new('ShaderNodeSeparateXYZ');link(tex.outputs['Generated'],sep.inputs[0])
    noise=new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.4;noise.inputs['Detail'].default_value=3.7
    stretch=new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(3,1,.62)
    link(tex.outputs['Generated'],stretch.inputs[0]);link(stretch.outputs[0],noise.inputs[0])
    mul=new('ShaderNodeMath');mul.operation='MULTIPLY';link(noise.outputs[0],mul.inputs[0]);mul.inputs[1].default_value=.24
    plus=new('ShaderNodeMath');plus.operation='ADD';link(mul.outputs[0],plus.inputs[0]);link(sep.outputs['Z'],plus.inputs[1])
    ramp=new('ShaderNodeValToRGB');r=ramp.color_ramp;r.elements[0].position=.23;r.elements[0].color=(.006,.030,.044,1)
    r.elements[1].position=.93;r.elements[1].color=(.135,.37,.39,1);m=r.elements.new(.58);m.color=(.026,.123,.157,1)
    link(plus.outputs[0],ramp.inputs[0]);e=new('ShaderNodeEmission');link(ramp.outputs[0],e.inputs[0]);link(e.outputs[0],new('ShaderNodeOutputMaterial').inputs[0]);materials[mat.name]=mat
    p=MeshPart(col,'Water column • depth gradient');sheet(p,[(-1100,180,-220),(1100,180,-220),(1100,180,240),(-1100,180,240)],mat.name)
    bg=p.finish();bg.location=origin;bg.scale.z=2.75
    mat,new,link=nodes('Sunlight • submarine caustics')
    tex=new('ShaderNodeTexCoord');sep=new('ShaderNodeTexNoise');sep.inputs['Scale'].default_value=.19;sep.inputs['Detail'].default_value=1.6
    link(tex.outputs['Object'],sep.inputs['Vector'])
    ramp=new('ShaderNodeValToRGB');r=ramp.color_ramp
    for p,c in [(0,(.023,.066,.078,1)),(1,(.027,.083,.094,1))]:
        r.elements[p].color=c
    for t,c in [(.47,(.049,.116,.132,1)),(.526,(.059,.134,.143,1)),(.548,(.065,.151,.16,1))]:
        r.elements.new(t).color=c
    link(sep.outputs[0],ramp.inputs[0]);bs=new('ShaderNodeBsdfPrincipled');link(ramp.outputs[0],bs.inputs['Base Color']);bs.inputs['Metallic'].default_value=.28
    bs.inputs['Roughness'].default_value=.43;link(bs.outputs[0],new('ShaderNodeOutputMaterial').inputs[0])
    for i,m in enumerate(sub.data.materials):
        if m.name=='Pressure hull':sub.data.materials[i]=mat
    # Sunshafts are sampled in the water column, with a dark falloff toward depth.
    from math import pi
    img=bpy.data.images.new('Subsurface • refracted daylight',512,320,alpha=False)
    yy,xx=np.mgrid[0:1:320j,0:1:512j];ray=(xx-.56)/(.37+1.55*(1-yy))
    band=(.5+.5*np.sin(ray*367+1.9*np.sin(ray*107)))**3
    wash=(.5+.5*np.cos(ray*201+.9*np.sin(ray*62)))**4
    v=np.clip(.19+.86*yy,0,1)
    arr=np.ones((320,512,4),'f')
    for k,(low,high) in enumerate([(.011,.079),(.046,.252),(.067,.279)]):
        arr[:,:,k]=low+(high-low)*v+(.020*band+.015*wash)*v**2*(.55 if k==0 else 1)
    img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(arr.ravel());img.pack()
    t=bg.data.materials[0].node_tree;tx=t.nodes.new('ShaderNodeTexImage');tx.image=img
    uv=bg.data.uv_layers.new()
    for lp,vert in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):lp.uv=vert
    em=next(n for n in t.nodes if n.type=='EMISSION');t.links.new(tx.outputs['Color'],em.inputs[0])
    particles=MeshPart(col,'Suspended particulate • near and far')
    for j in range(440):
        x=RNG.uniform(-105,105);y=RNG.uniform(-50,51);z=RNG.uniform(-16,24);r=RNG.uniform(.009,.043)
        oval(particles,x,y,z,r,r,r*1.2,'Phosphor',6,3)
    ob=particles.finish();ob.location=origin

