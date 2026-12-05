"""Ocean swell, broken foam and a packed wake field in ship-space metres."""
import math
import numpy as np
from ship import WIDTH
from forms import *


def noise(x,y,spacing,seed):
    """Smooth lattice noise, evaluated over a 2D numpy grid without image dependencies."""
    u=x/spacing; v=y/spacing
    i=np.floor(u).astype(np.int32); j=np.floor(v).astype(np.int32)
    u=u-i; v=v-j
    u=u*u*(3-2*u); v=v*v*(3-2*v)
    table=np.random.default_rng(seed).random((257,257),dtype=np.float32)
    a=table[j%257,i%257]*(1-u)+table[j%257,(i+1)%257]*u
    b=table[(j+1)%257,i%257]*(1-u)+table[(j+1)%257,(i+1)%257]*u
    return a*(1-v)+b*v


def raised(u): return np.clip(u,0,1)


def foam_image():
    nx,ny=2048,1024
    x=np.linspace(-415,225,nx,dtype=np.float32)[None,:]
    y=np.linspace(-160,160,ny,dtype=np.float32)[:,None]
    # Distorted coordinates break periodic streaks and leave narrow dark-water channels.
    dx=noise(x,y,14.1,15)*10+noise(x,y,5.3,9)*3.5
    dy=noise(x,y,16.6,12)*7+noise(x,y,4.9,22)*2
    u=x+dx; v=y+dy
    n=noise(u,v,4.8,19)
    n2=noise(u,v,1.65,21)
    micro=noise(x,y,.53,46)
    froth=raised(.12+1.03*n+.62*n2+.20*micro-.54)
    lace=np.exp(-((noise(u,v,3.8,66)-.5)/.10)**2)
    distance=128-x
    radius=np.interp(x,[a for a,w in WIDTH],[w for a,w in WIDTH])
    gap=abs(y)-radius
    on=raised((x+140)/12)*raised((130.2-x)/2)
    hullwash=on*np.exp(-((gap-.6-(n-.5)*2.6)/(1.95+2.15*raised(distance/150)))**2)
    bow_y=radius+1.2+.105*np.maximum(distance,0)
    side=np.sign(y)
    wobble=2.2*(noise(x,y,10,6)-.5)+1.3*np.sin(distance*.11+.32*side)
    crest=np.zeros((ny,nx),dtype=np.float32)
    for j in range(3):
        center=bow_y+j*(2.2+.028*np.maximum(distance,0))+wobble
        strength=(.99,.55,.30)[j]
        crest+=strength*np.exp(-((abs(y)-center)/(.80+.013*np.maximum(distance,0)+.35*j))**2)
    crest*=raised(distance/8)*np.exp(-np.maximum(distance,0)/99)
    # A turbulent wake starts between the two sides of the afterbody and fans out.
    aft=-x-103
    spread=7.8+.092*np.maximum(aft,0)
    offset=2.3*np.sin(aft*.045)+2.2*(noise(x,y,24,42)-.5)
    rel=abs(y-offset)/(spread+1e-6)
    tail=raised((aft+5)/30)*np.exp(-np.maximum(aft,0)/181)*np.exp(-rel**2*1.55)
    wakebands=(.30+.53*lace+.64*np.exp(-((rel-.54-(n-.5)*.5)/.25)**2))
    hullfoam=(.34+.57*froth+.32*lace)*hullwash
    field=raised(hullfoam+crest*(.22+.80*froth+.53*lace)+tail*(.39+froth)*wakebands)
    field*=raised((x+415)/34)
    # Convert foam coverage into pigment; dark openings remain between white crests.
    fracture=raised(.49+.67*micro+.62*n2-.22*n)
    foam=raised((field*fracture-.081)*1.64)
    pix=np.ones((ny,nx,4),dtype=np.float32)
    pix[:,:,:3]=foam[:,:,None]
    img=bpy.data.images.new('Wake · local foam density | packed',width=nx,height=ny,alpha=False)
    img.colorspace_settings.name='Non-Color'
    img.pixels.foreach_set(pix.ravel())
    img.pack()
    return img


def swell(x,y):
    return (.21*np.sin(.058*x+.118*y+.39*np.sin(.065*x))+
            .125*np.sin(-.102*x+.178*y+.6*np.cos(.031*y))+
            .061*np.sin(.25*x+.47*y+.7*np.sin(.069*x-.046*y)))


def ocean(scene):
    col=collection(scene,'07  |  Ocean and ship wake')
    mx=np.unique(np.r_[[-9000,-2500,-1200,-700],np.arange(-510,410,1.75),[500,850,1400,3500,9000]])
    my=np.unique(np.r_[[-9000,-2500,-900,-450],np.arange(-290,290,1.75),[450,850,1400,3500,9000]])
    x,y=np.meshgrid(mx,my)
    gap=abs(y)-np.interp(x,[a for a,w in WIDTH],[w for a,w in WIDTH])
    bow=np.exp(-((gap-1.0)/2.85)**2)*np.exp(-((x-110)/22)**2)*raised((130.5-x)/3)
    z=swell(x,y)+bow*.87
    vertices=np.stack((x,y,z),axis=-1).reshape((-1,3)).astype(np.float32)
    nx=len(mx); ny=len(my)
    base=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)[None,:]).ravel()
    quads=np.stack([base,base+1,base+nx+1,base+nx],axis=-1).astype(np.int32)
    mesh=bpy.data.meshes.new('Cross swell and bow pressure wave')
    mesh.vertices.add(len(vertices)); mesh.vertices.foreach_set('co',vertices.ravel())
    mesh.loops.add(quads.size); mesh.loops.foreach_set('vertex_index',quads.ravel())
    mesh.polygons.add(len(quads)); mesh.polygons.foreach_set('loop_start',np.arange(0,quads.size,4,dtype=np.int32))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(quads),dtype=bool)); mesh.update(calc_edges=True)
    uv=mesh.uv_layers.new(name='Wake projection')
    uvcoords=(vertices[:,:2]-np.array([-415,-160],np.float32))/np.array([640,320],np.float32)
    uv.data.foreach_set('uv',uvcoords[quads.ravel()].ravel())
    ob=bpy.data.objects.new('Indian Ocean • swells, wind ripples and turbulent wake',mesh)
    col.objects.link(ob)
    m=bpy.data.materials.new('Sea • teal scattering, crest foam and wind chop')
    m.diffuse_color=(.036,.18,.21,1)
    m.use_nodes=True
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    coord=nodes.new('ShaderNodeTexCoord')
    scale=nodes.new('ShaderNodeVectorMath'); scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(.87,1.36,.55); link(coord.outputs['Object'],scale.inputs[0])
    def tex(freq,detail,dist):
        n=nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=freq
        n.inputs['Detail'].default_value=detail; n.inputs['Distortion'].default_value=dist
        link(scale.outputs[0],n.inputs['Vector']); return n
    pigment=tex(.049,3,.57)
    ramp=nodes.new('ShaderNodeValToRGB')
    for el,c,pos in zip(ramp.color_ramp.elements,[(.005,.026,.045,1),(.022,.112,.126,1)],[.17,.86]):
        el.color=c; el.position=pos
    link(pigment.outputs['Fac'],ramp.inputs[0])
    wake=nodes.new('ShaderNodeTexImage'); wake.image=foam_image(); wake.extension='CLIP'
    link(coord.outputs['UV'],wake.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB'); mix.inputs[2].default_value=(.78,.89,.86,1)
    link(wake.outputs['Color'],mix.inputs[0]); link(ramp.outputs[0],mix.inputs[1]); link(mix.outputs[0],bs.inputs['Base Color'])
    rough=nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value=.188; rough.inputs['To Max'].default_value=.78
    link(wake.outputs['Color'],rough.inputs['Value']); link(rough.outputs[0],bs.inputs['Roughness'])
    bs.inputs['IOR'].default_value=1.333
    # Differently scaled wavelets catch highlights across the large geometry swells.
    large=nodes.new('ShaderNodeBump'); large.inputs['Strength'].default_value=.68; large.inputs['Distance'].default_value=.43
    link(tex(.45,2.7,1.15).outputs['Fac'],large.inputs['Height'])
    small=nodes.new('ShaderNodeBump'); small.inputs['Strength'].default_value=.27; small.inputs['Distance'].default_value=.065
    link(tex(1.9,2.2,.43).outputs['Fac'],small.inputs['Height']); link(large.outputs[0],small.inputs['Normal'])
    link(small.outputs[0],bs.inputs['Normal']); mesh.materials.append(m)
    return col
