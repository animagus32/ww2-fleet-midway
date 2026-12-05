"""Packed marine daylight, distant consorts and breaking bow water."""
import math
import random
import bpy
import numpy as np
from mathutils import Vector
from forms import MeshPart, box, loft, material, materials, oval, pipe, rod
from build_akagi import aim
from build_scramble import HERE
from ship import width
from water import swell


def daylight(scene):
    world=scene.world
    world.name='Indian Ocean | maritime cumulus'
    tree=world.node_tree;tree.nodes.clear()
    node=tree.nodes.new;link=tree.links.new
    coords=node('ShaderNodeTexCoord')
    mapping=node('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value[2]=math.radians(97)
    link(coords.outputs['Generated'],mapping.inputs[0])
    hdr=node('ShaderNodeTexEnvironment')
    hdr.image=bpy.data.images.load(str(HERE/'kloofendal-48d-sky.hdr'),check_existing=False)
    hdr.image.pack();link(mapping.outputs[0],hdr.inputs[0])
    # Blend the lowest two degrees of photographed sky into marine haze at the horizon.
    direction=node('ShaderNodeSeparateXYZ');link(coords.outputs['Generated'],direction.inputs[0])
    haze=node('ShaderNodeMapRange');haze.interpolation_type='SMOOTHERSTEP'
    haze.inputs['From Min'].default_value=-.012;haze.inputs['From Max'].default_value=.105
    link(direction.outputs['Z'],haze.inputs[0])
    mist=node('ShaderNodeMixRGB');link(haze.outputs[0],mist.inputs[0])
    mist.inputs[1].default_value=(.56,.64,.66,1);link(hdr.outputs[0],mist.inputs[2])
    clipped=node('ShaderNodeVectorMath');clipped.operation='MINIMUM'
    clipped.inputs[1].default_value=(3.6,3.6,3.6);link(mist.outputs[0],clipped.inputs[0])
    bg=node('ShaderNodeBackground');bg.inputs['Strength'].default_value=.95
    link(clipped.outputs[0],bg.inputs[0])
    out=node('ShaderNodeOutputWorld');link(bg.outputs[0],out.inputs['Surface'])
    sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.location=(44,-128,67);aim(sun,(0,0,0))
    sun.data.energy=2.75;sun.data.angle=math.radians(2.2);sun.data.color=(1,.864,.694)
    scene.view_settings.exposure=-.35
    scene.cycles.max_bounces=7
    scene.cycles.transmission_bounces=5


def silhouette(col,name,position,yaw,scale):
    p=MeshPart(col,name)
    shade='Fleet • blue haze';deep='Fleet • steel in haze'
    stations=[(-54,2.0,4.1),(-49,4.5,4.2),(-32,5,4.4),(17,5.45,4.65),(33,4.3,6.6),(48,2.2,7.1),(55,.08,7.6)]
    rings=[]
    for x,y,z in stations:
        rings.append([(x,-y*.68,-1.2),(x,-y,1.0),(x,-y,z),(x,y,z),(x,y,1.0),(x,y*.68,-1.2)])
    loft(p,rings,deep)
    for x,wide,z in [(18,6.5,7.5),(15,5.9,10.3),(16,4.9,12.1),(-26,4.6,6.0)]:
        box(p,x,0,z,9,wide,2.5,shade)
    for x in [-11,2]:
        rod(p,(x,0,4.8),(x-1,0,12.5),2,shade,1.72,n=14)
        rod(p,(x-1,0,12.5),(x-1.1,0,13.2),1.77,deep,n=14)
    for x,h in [(12,23),(-23,17)]:
        rod(p,(x,0,6),(x-1.1,0,h),.31,deep,.1)
        rod(p,(x-1,-3.9,h-3),(x-1,3.9,h-3),.14,deep)
        for s in (-1,1):rod(p,(x-5,s*2,6),(x-.9,0,h-4),.17,deep)
    # Sea feathering stays low enough for the wake to break around the hull.
    for s in (-1,1):
        strand=[]
        for j in range(30):
            x=50-j*5; y=s*(2+max(0,50-x)*.076)
            strand.append((x,y,0.38+.12*math.sin(j)))
        pipe(p,strand,.47,'Fleet • wake',7)
    obj=p.finish();obj.location=position;obj.rotation_euler.z=math.radians(yaw)
    obj.scale=(scale,)*3


def breaking_water(scene,col):
    ocean=next(o for o in scene.objects if o.name.startswith('Indian Ocean •'))
    tree=ocean.data.materials[0].node_tree;node=tree.nodes.new;link=tree.links.new
    output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    sea=output.inputs['Surface'].links[0].from_socket
    depth=node('ShaderNodeCameraData');fade=node('ShaderNodeMapRange')
    fade.interpolation_type='SMOOTHERSTEP'
    fade.inputs['From Min'].default_value=330;fade.inputs['From Max'].default_value=4900
    link(depth.outputs['View Distance'],fade.inputs[0])
    glow=node('ShaderNodeEmission');glow.inputs[0].default_value=(.44,.52,.55,1)
    mix=node('ShaderNodeMixShader');link(fade.outputs[0],mix.inputs[0]);link(sea,mix.inputs[1])
    link(glow.outputs[0],mix.inputs[2]);link(mix.outputs[0],output.inputs['Surface'])
    uv=ocean.data.uv_layers.active.data
    v=np.empty(len(uv)*2,dtype=np.float32);uv.foreach_get('uv',v)
    u=v[::2].copy()
    # Stretch only the wake aft of the transom, keeping the break around the bow registered.
    threshold=(-135+415)/640
    v[::2]=np.where(u<threshold,threshold+(u-threshold)*.73,u);uv.foreach_set('uv',v)
    mat=material('Surf • aerated seawater',(.61,.72,.71),.50,.035)
    p=MeshPart(col,'Broken crests • pressure wave at the bow')
    rng=random.Random(73059)
    for side in [-1,1]:
        for j in range(390):
            x=rng.uniform(92,129); gap=(129-x)/37
            y=side*(width(x)+.40+gap*1.05+rng.uniform(-.45,.55))
            z=float(swell(x,y))+.76*math.exp(-((x-110)/22)**2)+.1
            run=rng.uniform(.15,.85);ht=rng.uniform(.035,.25)*(1.15-gap*.62)
            verts=[(x-run,y,z),(x-.44*run,y+side*.19,z+ht),
                   (x+.19*run,y+side*.16,z+ht*.85),(x+run,y,z-ht*.12),
                   (x,y-side*.18,z-ht*.4)]
            p.geom(verts,[(0,1,4),(1,2,4),(2,3,4)],mat,True)
        for j in range(125):
            x=rng.uniform(106,127);y=side*(width(x)+rng.uniform(.18,1.12))
            z=float(swell(x,y))+.89*math.exp(-((x-110)/22)**2)+rng.uniform(.1,.49)
            r=rng.uniform(.014,.065)
            oval(p,x,y,z,1.3*r,r,.8*r,mat,6,3)
    p.finish()


def exhaust_haze(col):
    name=material('Exhaust • wind-stretched haze',(.22,.23,.23))
    t=materials[name].node_tree;t.nodes.clear()
    node=t.nodes.new;link=t.links.new
    tex=node('ShaderNodeTexCoord')
    sep=node('ShaderNodeSeparateXYZ');link(tex.outputs['Generated'],sep.inputs[0])
    def calc(op,a,b=0,c=0):
        m=node('ShaderNodeMath');m.operation=op
        for i,v in enumerate((a,b,c)):
            if isinstance(v,(int,float)):m.inputs[i].default_value=v
            else:link(v,m.inputs[i])
        return m.outputs[0]
    x,y,z=sep.outputs[:3]
    dy=calc('SUBTRACT',y,calc('MULTIPLY_ADD',x,.28,.35))
    dz=calc('SUBTRACT',z,calc('MULTIPLY_ADD',x,-.30,.66))
    radial=calc('ADD',calc('MULTIPLY',dy,dy),calc('MULTIPLY',dz,dz))
    falloff=calc('MAXIMUM',0,calc('SUBTRACT',1,calc('MULTIPLY',radial,8.4)))
    stretch=node('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
    link(tex.outputs['Generated'],stretch.inputs[0]);stretch.inputs[1].default_value=(3.1,1.2,1.0)
    noise=node('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.2;noise.inputs['Detail'].default_value=3.4
    link(stretch.outputs[0],noise.inputs[0])
    holes=calc('MAXIMUM',0,calc('MULTIPLY_ADD',noise.outputs['Fac'],2.1,-.79))
    tips=calc('MULTIPLY',x,calc('MINIMUM',1,calc('MULTIPLY',calc('SUBTRACT',1,x),14)))
    density=calc('MULTIPLY',calc('MULTIPLY',falloff,holes),calc('MULTIPLY',tips,.083))
    fog=node('ShaderNodeVolumePrincipled');link(density,fog.inputs['Density'])
    fog.inputs['Color'].default_value=(.20,.213,.212,1)
    out=node('ShaderNodeOutputMaterial');link(fog.outputs[0],out.inputs['Volume'])
    p=MeshPart(col,'Funnel • diluted exhaust carried aft')
    box(p,-24,-23,11.8,62,14,8,name);p.finish()


def underway(scene):
    daylight(scene)
    col=bpy.data.collections.new('11  |  Sea spray and distant consorts')
    scene.collection.children.link(col)
    for name,rgb in [('Fleet • blue haze',(.20,.235,.249)),('Fleet • steel in haze',(.135,.172,.184)),('Fleet • wake',(.43,.53,.54))]:
        material(name,rgb,.84)
        shader=next(n for n in materials[name].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Emission Color'].default_value=(*rgb,1)
        shader.inputs['Emission Strength'].default_value=.67
    silhouette(col,'Distant consort • farther ahead',(2280,253,-.3),-16,1.40)
    silhouette(col,'Distant consort • starboard horizon',(1240,-210,-.3),7,.94)
    breaking_water(scene,col)
    exhaust_haze(col)
