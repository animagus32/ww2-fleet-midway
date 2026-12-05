"""Continuous engine exhaust, in ship-local coordinates. Blender and WebGL share the mesh and noise tile."""
from math import sin, cos, pi, exp
from pathlib import Path
import json, struct, zlib
import numpy as np
from mathutils import Vector
import bpy

# x, y, z above water, length, opening radius
OUTLETS={
    'carrier':[(6.15,-20.4,11.65,76,2.3)],
    'haruna':[(6.1,0,22.6,69,1.48),(-12.5,0,21.2,61,1.3)],
    'arashi':[(7.97,0,15.65,42,.88),(-8.18,0,13.8,34,.69)],
    'nowaki':[(7.97,0,15.65,45,.88),(-8.18,0,13.8,37,.69)],
    'northampton':[(9.77,0,21.7,54,1.12),(-13.41,0,23.5,60,1.25)],
    'hammann':[(.35,0,17.1,43,.95)],
    'yorktown':[(3.3,-11.5,31.45,81,1.45),(-1.7,-11.5,31.45,65,1.23),(8.3,-11.5,31.45,70,1.2)]}

def noise_tile(path):
    size=256
    rng=np.random.default_rng(1942)
    f=np.zeros((size,size))
    for periods,weight in [(4,.48),(8,.28),(16,.155),(32,.065),(64,.022)]:
        q=rng.random((periods,periods))
        x=np.arange(size)*periods/size
        ix=x.astype(int); r=x-ix; r=(r*r*(3-2*r))[None,:]; c=r.T
        a=q[ix[:,None],ix]; b=q[ix[:,None],(ix+1)%periods]
        d=q[(ix[:,None]+1)%periods,ix]; e=q[(ix[:,None]+1)%periods,(ix+1)%periods]
        f+=weight*((a*(1-r)+b*r)*(1-c)+(d*(1-r)+e*r)*c)
    f=np.uint8(np.clip((f-.22)*1.85,0,1)*255)
    def chunk(t,data):
        return struct.pack('>I',len(data))+t+data+struct.pack('>I',zlib.crc32(t+data)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',size,size,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in f)))+chunk(b'IEND',b''))

def plume(key,outlet,seed):
    x,y,z,length,radius=outlet
    def center(t):
        lift=1-exp(-4*t)
        side=(-7*lift-7*t if key=='carrier' else 6*t**1.24)
        climb=(-4.8*(1-exp(-17*t))*exp(-7*t)+length*.145*t if key=='carrier' else length*.17*lift+2.3*t)
        return Vector((x-length*t**1.34,y+side+1.6*t*sin(8*t+seed),z+climb+1.2*t*sin(9*t+seed*.76)))
    verts=[]; uvs=[]; weights=[]; faces=[]
    for k in range(3):
        for i in range(41):
            t=i/40; pt=center(t)
            tangent=(center(min(1,t+.001))-center(max(0,t-.001))).normalized()
            n=tangent.cross(Vector((0,1,0))).normalized(); b=tangent.cross(n)
            angle=k*pi/3+.20*sin(t*5+seed)+seed*.31
            across=n*cos(angle)+b*sin(angle)
            width=radius*.68+length*.104*t**.81
            for j in range(9):
                v=(j-4)/4
                verts.append(tuple(round(a,4) for a in pt+across*(width*v)))
                uvs.append((round(t*1.65,4),round(j/8*.64+seed*.23+k*.14,4)))
                fall=(1-v*v)**2
                weight=fall*min(1,t*92+.23)*(1-t)**.8
                weights.append(round(weight*(.44 if key=='carrier' else .35),5))
                a=len(verts)-1
                if i and j:faces.append((a-10,a-1,a,a-9))
    return dict(pos=verts,uv=uvs,alpha=weights,quads=faces)

def install(scene,ships,folder):
    folder=Path(folder); path=folder/'exhaust.png';noise_tile(path)
    image=bpy.data.images.load(str(path));image.name='Pacific | exhaust turbulence';image.colorspace_settings.name='Non-Color';image.pack()
    mat=bpy.data.materials.new('Underway | diluted stack exhaust');mat.use_nodes=True;mat.surface_render_method='BLENDED'
    if hasattr(mat,'use_transparent_shadow'):mat.use_transparent_shadow=False
    nt=mat.node_tree; nt.nodes.clear(); new=nt.nodes.new; link=nt.links.new
    uv=new('ShaderNodeTexCoord'); offset=new('ShaderNodeVectorMath');offset.operation='ADD';link(uv.outputs['UV'],offset.inputs[0])
    offset.inputs[1].driver_add('default_value',0).driver.expression='-frame/600'
    tex=new('ShaderNodeTexImage');tex.image=image;link(offset.outputs[0],tex.inputs[0])
    att=new('ShaderNodeAttribute');att.attribute_name='Dilution'
    amount=new('ShaderNodeMath');amount.operation='MULTIPLY';link(tex.outputs[0],amount.inputs[0]);link(att.outputs['Fac'],amount.inputs[1])
    transparent=new('ShaderNodeBsdfTransparent');gas=new('ShaderNodeEmission');gas.inputs[0].default_value=(.105,.113,.117,1)
    mix=new('ShaderNodeMixShader');link(amount.outputs[0],mix.inputs[0]);link(transparent.outputs[0],mix.inputs[1]);link(gas.outputs[0],mix.inputs[2])
    final=new('ShaderNodeOutputMaterial');link(mix.outputs[0],final.inputs[0])
    data={}
    for k,(key,ports) in enumerate(OUTLETS.items()):
        data[key]=[]
        for j,outlet in enumerate(ports):
            spec=plume(key,outlet,k*.91+j*2.1);data[key].append(spec)
            me=bpy.data.meshes.new(key+' | exhaust gauze');me.from_pydata(spec['pos'],[],spec['quads']);me.update()
            layer=me.uv_layers.new(name='Flow')
            for loop in me.loops:layer.data[loop.index].uv=spec['uv'][loop.vertex_index]
            attr=me.attributes.new('Dilution','FLOAT','POINT');attr.data.foreach_set('value',spec['alpha'])
            ob=bpy.data.objects.new(key+' | underway exhaust '+str(j+1),me);ships[key].users_collection[0].objects.link(ob)
            ob.parent=ships[key];me.materials.append(mat);ob.visible_shadow=False
    (folder/'exhaust.json').write_text(json.dumps(data,separators=(',',':')))

