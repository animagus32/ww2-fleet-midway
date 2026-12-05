"""Airframe-space paint wear for the five Midway aircraft types.

The RGB mask stores soot, rubbed or chalked paint, and exposed metal. The
three stacked projections are upper, profile and belly (from bottom to top).
Both the Blender coating and the web coating use the same packed data.
"""
from pathlib import Path
import re
import struct
import zlib

import bpy
import numpy as np

ATLAS=Path(__file__).parent/'watch_viewer'/'airframe-wear.png'
SPECS={'F4F-4':(8.76,11.58,.84),'SBD-3':(10.06,12.65,.95),'A6M2':(9.06,12.,.68),
       'D3A1':(10.2,14.37,.82),'TBD-1':(10.67,15.24,1.)}
PAINT=re.compile(r'^Air \| (?:Atlantic blue grey|Pacific blue grey|warm ash grey|amber grey|naval light grey|cowl lacquer)(?: fabric)?(?:\.\d+)?$')
WEAR='Airframe | paint in service'
IMAGE='Airframe | rubbed paint and exhaust'

def generate_atlas(path=ATLAS):
    """Optional regeneration. This PNG contains mask values, with no colour transform."""
    h,w=322,1260
    rng=np.random.default_rng(19420604)
    x,v=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
    def gauss(a,b,rx,ry):return np.exp(-((x-a)/rx)**2-((v-b)/ry)**2)
    def grit():
        cloud=np.zeros_like(x)
        for _ in range(13):
            direction=rng.uniform(-1,1)
            cloud+=np.sin(x*rng.uniform(11,54)+v*direction*rng.uniform(11,56)+rng.uniform(0,6))*.032
        return cloud
    def scratch(mask,cx,cy,length,angle,amount):
        # Compact nib scratches, with anti-aliased ends and irregular length.
        rx=int(cx*w);ry=int(cy*h);reach=max(3,int(length*w)+3)
        a,b=max(0,rx-reach),min(w,rx+reach+1);c,d=max(0,ry-reach),min(h,ry+reach+1)
        if a>=b or c>=d:return
        dx=x[c:d,a:b]-cx;dy=(v[c:d,a:b]-cy)*.83
        along=dx*np.cos(angle)+dy*np.sin(angle);across=-dx*np.sin(angle)+dy*np.cos(angle)
        patch=np.exp(-((along/max(.001,length))**4)-((across/.00165)**2))*amount
        np.maximum(mask[c:d,a:b],patch,out=mask[c:d,a:b])
    panels=[]
    for band in ('top','side','belly'):
        random=rng.random((h,w));cloud=grit()
        # Fine variation remains even where the service staining is slight.
        soot=np.maximum(.0,.024+.040*cloud+.026*(random-.5))
        chalk=np.clip(.17+.47*cloud+.106*(random-.5),0,.49)
        chip=np.zeros_like(x)
        if band=='top':
            # Scuffed port wing root below the cockpit and a quieter opposite side.
            for cy,strength in ((.594,1.),(.410,.46)):
                shoe=gauss(.555,cy,.116,.036)*strength
                soot+=shoe*(.20+np.maximum(0.,cloud)*.73)
                chalk+=shoe*(.38+.40*random)
                for _ in range(178):
                    sx=rng.normal(.555,.049);sy=rng.normal(cy,.018)
                    scratch(chip,sx,sy,rng.uniform(.0007,.0040),rng.uniform(-1.1,.85),rng.uniform(.26,.90)*strength)
                # Boot soles pull aft from the sill. Avoid artificial mirrored footprints.
                for i in range(11):
                    sx=rng.uniform(.455,.65);sy=rng.normal(cy,.019)
                    soot+=gauss(sx,sy,rng.uniform(.008,.022),rng.uniform(.0018,.0043))*.19*strength
            y=np.abs(v-.5)*2
            lead=.825-.060*y-.071*y**4
            edge=np.exp(-((x-lead)/.0057)**2)*np.clip((y-.11)*4,0,1)
            chalk+=edge*(.18+.23*random)
            chip+=edge*np.maximum(0.,(random-.77))*1.7
            # Sea spray and servicing leave discontinuous scuffs on the same lip.
            for _ in range(170):
                sy=rng.uniform(.080,.920)
                span=abs(sy-.5)*2
                if span<.19:continue
                sx=.825-.060*span-.071*span**4+rng.normal(0,.0037)
                scratch(chip,sx,sy,rng.uniform(.0008,.0032),rng.uniform(-1.,1.),rng.uniform(.18,.54))
        if band=='side':
            # Narrow collector stains broaden and break up downstream of the cowling.
            for origin,amp,dy in ((.835,.71,.302),(.815,.42,.36),(.845,.28,.254)):
                dist=origin-x
                curve=dy+.11*np.clip(dist,0,.7)+.011*np.sin(15*x)
                spread=.009+.104*np.clip(dist,0,.7)
                plume=np.exp(-((v-curve)/spread)**2)*np.exp(-np.maximum(dist,0)/.176)*np.clip(dist/.014,0,1)
                soot+=plume*amp*(.87+.24*cloud+.16*random)
            # Lower cowl fasteners and access doors show scattered rub-through.
            for _ in range(105):
                sx=rng.normal(.806,.021);sy=rng.uniform(.21,.69)
                scratch(chip,sx,sy,rng.uniform(.0008,.0034),rng.uniform(-1.5,1.4),rng.uniform(.19,.70))
            chalk+=gauss(.535,.60,.15,.082)*(.23+.17*random)
            # Repeated briefings and servicing scuff the sill and the cowl joints.
            chalk+=gauss(.536,.658,.098,.017)*(.25+.44*random)
            for cx in (.80,.835,.89):
                chalk+=np.exp(-((x-cx)/.0019)**2)*(.09+.17*random)*np.clip((v-.21)*3.,0,1)
                for _ in range(53):
                    scratch(chip,rng.normal(cx,.0036),rng.uniform(.25,.74),rng.uniform(.0007,.0033),
                            rng.uniform(-1.2,1.2),rng.uniform(.15,.61))
            for cx,amp in ((.44,.16),(.319,.13),(.169,.095)):
                seam=gauss(cx,.422,.0065,.182)
                soot+=amp*seam*(.52+.96*random)
                chalk+=.16*gauss(cx+.002,.57,.0022,.078)*random
        if band=='belly':
            for cy,width,amp in ((.50,.022,.59),(.47,.009,.39),(.529,.011,.30)):
                oil=gauss(.61,cy,.204,width)
                soot+=oil*amp*(.74+.31*random+cloud)
            for _ in range(37):
                scratch(chip,rng.uniform(.52,.84),rng.uniform(.445,.55),rng.uniform(.001,.005),0,.36)
            for side in (-1,1):
                drain=.50+side*.100
                runoff=gauss(.582,drain,.103,.016)
                soot+=.095*runoff*(.56+.65*random)
        panels.append(np.dstack([soot,chalk,chip]))
    total=np.clip(np.concatenate(panels,axis=0)[::-1],0,1)
    source=np.rint(total*255).astype(np.uint8)
    def chunk(t,b):
        return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    rows=b''.join(b'\x00'+row.tobytes() for row in source)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,3*h,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))
    return path

def load_packed_atlas():
    image=bpy.data.images.load(str(ATLAS),check_existing=False)
    image.colorspace_settings.name='Non-Color'
    image.pack()
    return image

def refresh_atlas():
    """Replace the packed map in an already coated blend."""
    previous=bpy.data.images.get(IMAGE)
    if previous is None:
        return False
    image=load_packed_atlas()
    previous.user_remap(image)
    bpy.data.images.remove(previous)
    image.name=IMAGE
    return True

def coating_group():
    group=bpy.data.node_groups.get(WEAR)
    if group:return group
    group=bpy.data.node_groups.new(WEAR,'ShaderNodeTree')
    for io in ('INPUT','OUTPUT'):
        for name,typ in [('Paint','NodeSocketColor'),('Roughness','NodeSocketFloat'),('Metallic','NodeSocketFloat')]:
            group.interface.new_socket(name=name,in_out=io,socket_type=typ)
    tree=group.nodes;links=group.links
    def node(typ):return tree.new(typ)
    def bind(value,port):
        if isinstance(value,(float,int,tuple)):port.default_value=value
        else:links.new(value,port)
    def calc(op,a,b=0):
        n=node('ShaderNodeMath');n.operation=op;bind(a,n.inputs[0]);bind(b,n.inputs[1]);return n.outputs[0]
    def mix(a,b,f,mode='MIX'):
        n=node('ShaderNodeMixRGB');n.blend_type=mode
        for value,port in zip((f,a,b),n.inputs):bind(value,port)
        return n.outputs[0]
    inp=node('NodeGroupInput');out=node('NodeGroupOutput')
    image=bpy.data.images.get(IMAGE)
    if image is None:
        image=load_packed_atlas();image.name=IMAGE
    reads=[]
    for uv in ('Air wear overhead','Air wear profile'):
        coords=node('ShaderNodeUVMap');coords.uv_map=uv
        tex=node('ShaderNodeTexImage');tex.image=image;tex.extension='EXTEND'
        links.new(coords.outputs[0],tex.inputs[0]);reads.append(tex.outputs['Color'])
    weights=node('ShaderNodeVertexColor');weights.layer_name='Air wear weights'
    sep=node('ShaderNodeSeparateColor');links.new(weights.outputs[0],sep.inputs[0])
    mask=node('ShaderNodeSeparateColor');links.new(mix(reads[1],reads[0],sep.outputs[0]),mask.inputs[0])
    soot=calc('MULTIPLY',mask.outputs[0],sep.outputs[1])
    chalk=calc('MULTIPLY',mask.outputs[1],sep.outputs[1])
    chipped=calc('MULTIPLY',mask.outputs[2],sep.outputs[1])
    shade=mix(inp.outputs['Paint'],(.41,.425,.404,1),calc('MULTIPLY',chalk,.19))
    shade=mix(shade,(.036,.032,.026,1),calc('MULTIPLY',soot,.80))
    shade=mix(shade,(.45,.46,.425,1),calc('MULTIPLY',chipped,.68))
    rough=calc('ADD',inp.outputs['Roughness'],calc('ADD',calc('MULTIPLY',soot,.19),calc('MULTIPLY',chalk,.10)))
    rough=calc('SUBTRACT',rough,calc('MULTIPLY',chipped,.21))
    metal=calc('ADD',inp.outputs['Metallic'],calc('MULTIPLY',chipped,.37))
    for value,port in zip((shade,rough,metal),out.inputs):links.new(value,port)
    return group

def worn_material(original):
    name=original.name+' | airframe wear'
    coated=bpy.data.materials.get(name)
    if coated:return coated
    coated=original.copy();coated.name=name
    shader=next(n for n in coated.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    group=coated.node_tree.nodes.new('ShaderNodeGroup');group.node_tree=coating_group()
    group.label='Exhaust deposits, walkways and paint loss';group.location=(shader.location.x-225,shader.location.y+100)
    for i,key in enumerate(('Base Color','Roughness','Metallic')):
        port=shader.inputs[key]
        if port.is_linked:coated.node_tree.links.new(port.links[0].from_socket,group.inputs[i])
        else:group.inputs[i].default_value=port.default_value
        coated.node_tree.links.new(group.outputs[i],port)
    return coated

def register(mesh,kind,folded=False,stance=False):
    length,span,severity=SPECS[kind]
    verts=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',verts);verts=verts.reshape(-1,3)
    vid=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',vid)
    coords=verts[vid]
    normals=np.empty(len(mesh.polygons)*3,np.float32);mesh.polygons.foreach_get('normal',normals)
    counts=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get('loop_total',counts)
    normals=np.repeat(normals.reshape(-1,3),counts,axis=0)
    if stance:
        from refit_midway import val_stance
        inverse=np.array(val_stance().inverted())
        coords=coords@inverse[:3,:3].T+inverse[:3,3];normals=normals@inverse[:3,:3].T
    x,y,z=coords.T
    if folded:
        c,s=np.cos(1.34),np.sin(1.34);sign=np.sign(y)
        dy=np.abs(y)-2.73;dz=z+.18
        active=(dy>-.31)&(dz>.25)&(x>-1.8)&(x<3.36)&((c*dy+s*dz)>0)
        ny,nz=normals[:,1].copy(),normals[:,2].copy()
        normals[active,1]=(c*ny+s*sign*nz)[active];normals[active,2]=(-s*sign*ny+c*nz)[active]
        y=np.where(active,sign*(2.73+c*dy+s*dz),y);z=np.where(active,-.18-s*dy+c*dz,z)
    u=np.clip(.56+x/length,.001,.999)
    plan=np.clip(.5+y/span,.002,.998);profile=np.clip((z+1.22)/2.95,.002,.998)
    nz=normals[:,2]
    for name,ordinate in [('Air wear overhead',(np.where(nz<0,2.,0.)+plan)/3.),('Air wear profile',(1+profile)/3.)]:
        uv=mesh.uv_layers.get(name) or mesh.uv_layers.new(name=name)
        uv.data.foreach_set('uv',np.stack((u,ordinate),axis=1).astype(np.float32).ravel())
    exposure=np.clip((np.abs(nz)-.22)/.55,0,1);exposure*=exposure*(3.-2.*exposure)
    colors=np.ones((len(vid),4),np.float32)
    colors[:,0]=exposure;colors[:,1]=severity
    att=mesh.color_attributes.get('Air wear weights') or mesh.color_attributes.new('Air wear weights','FLOAT_COLOR','CORNER')
    att.data.foreach_set('color',colors.ravel());mesh.update()

def install(scene):
    """Attach the coating once to each original airframe mesh, sharing linked deck instances."""
    seen=set();inventory={}
    for ob in scene.objects:
        if ob.type!='MESH':continue
        mesh=ob.data
        if mesh in seen:continue
        seen.add(mesh)
        kind=next((k for k in SPECS if k in mesh.name),None)
        if not kind or not any(k in mesh.name.lower() for k in ('reconstructed airframe','deck aircraft','corrugated wings','undercarriage')):
            continue
        if kind=='SBD-3':
            from sbd_badge import repair
            repair(mesh)
        if mesh.get('airframe wear installed'):
            inventory[mesh.name]=0;continue
        selected=[(i,m) for i,m in enumerate(mesh.materials) if m and PAINT.match(m.name)]
        if not selected:continue
        register(mesh,kind,folded=kind=='TBD-1' and 'CV-5' in mesh.name,stance=kind=='D3A1')
        for i,m in selected:mesh.materials[i]=worn_material(m)
        mesh['airframe wear installed']=True;inventory[mesh.name]=len(selected)
    return inventory
