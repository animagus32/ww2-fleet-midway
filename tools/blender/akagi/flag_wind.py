"""Wind on the hoist. The original cloth is covered using a reversible vertex mask.
Flag coordinates are local to each ship (metres). No run-time Python is required."""
import json
from math import cos, sin, pi
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np

LAYOUT=json.loads((Path(__file__).parent/'watch_viewer'/'flag_layout.json').read_text())
ROOTS={'ship':'Deck • gentle pitch and roll','arashi':'Arashi • Japanese escort','nowaki':'Nowaki • Japanese escort',
       'northampton':'USS Northampton • CA-26','hammann':'USS Hammann • DD-412',
       'yorktown':'USS Yorktown • CV-5','haruna':'Haruna • Kongo-class battleship and foaming wake'}
FLAG_CENTRES={k:[((a['anchor'][0]-a['size'][0]*.50,a['anchor'][1],a['anchor'][2]-a['size'][1]*.54),
                  ((a['size'][0]*.5)**2+(a['size'][1]*.53)**2)**.5+.32) for a in rows]
              for k,rows in LAYOUT.items()}
PERIOD=(4.2,2.54)

def artwork(style):
    """Paint single-layer artwork on both faces of the cloth, including the 1912 US canton."""
    name='Bunting | '+style
    mat=bpy.data.materials.get(name)
    if mat:return mat
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Roughness'].default_value=.88
    node.inputs['Sheen Weight'].default_value=.11
    w,h=760,400
    u,v=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
    colors=np.array([[.85,.83,.76],[.64,.198,.147],[.18,.263,.348]])
    ink=np.zeros((h,w),int)
    if style=='48 stars':
        ink[(v*13).astype(int)%2==0]=1
        ink[(u<.4)&(v<7/13)]=2
        dx=((u%.05)-.025)*1.90
        dy=(v%(7/78))-7/156
        theta=np.arctan2(dx,-dy)%(2*pi)
        idx=np.floor(theta/(pi/5)).astype(int);a=theta-idx*pi/5
        ra=np.where(idx%2==0,1.,.382);rb=np.where(idx%2==0,.382,1.)
        radius=.0307*ra*rb*sin(pi/5)/(rb*np.sin(pi/5-a)+ra*np.sin(a))
        ink[(u<.40)&(v<7/13)&(dx*dx+dy*dy<radius*radius)]=0
    elif style in ('akagi','rays'):
        dx=(u-(.36 if style=='akagi' else .385))*(1.636 if style=='akagi' else 1.847)
        dy=v-.50
        ink[(dx*dx+dy*dy<.22**2)|(np.cos(16*np.arctan2(dy,dx))>0)]=1
    elif style=='red signal':ink[(u>.3)&(u<.7)]=1
    else:ink[v<.5]=2
    rgb=colors[ink]
    grain=1+.009*np.sin(u*351*pi)+.009*np.sin(v*177*pi)+.005*np.sin((u+v)*79*pi)
    rgba=np.ones((h,w,4),np.float32);rgba[:,:,:3]=np.flipud(rgb*grain[:,:,None])
    image=bpy.data.images.new(name,w,h,alpha=False)
    image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(rgba.ravel())
    with TemporaryDirectory() as tmp:
        image.filepath_raw=str(Path(tmp)/'bunting.png');image.file_format='PNG';image.save()
        image.colorspace_settings.name='sRGB';image.pack()
    sampler=mat.node_tree.nodes.new('ShaderNodeTexImage');sampler.image=image;sampler.extension='EXTEND'
    mat.node_tree.links.new(sampler.outputs['Color'],node.inputs['Base Color'])
    return mat

def base(a,u,v):
    l,h=a['size'];phase=a['phase'];sx,sy=a['edge']
    taper=.24 if 'signal' in a['style'] else .025
    return (sx*h*v-l*u,sy*h*v+u*l*(.034*sin(5.7*u+.65*v+phase)-.014),
            -h*v*(1-taper*u)-.063*l*u**1.3+.019*l*u*sin(5.*u+.6*v+phase))

def harmonic(a,u,v,k,quarter):
    l=a['size'][0];p=a['phase']
    if k==0:
        angle=6.18*u+.55*v+p-quarter
        return (0,l*.091*u**1.12*sin(angle),l*.023*u**1.12*cos(angle-.58))
    angle=12.44*u-.78*v+.69*p-quarter
    return (0,l*.030*u**1.17*sin(angle),l*.012*u**1.17*sin(angle+.4))

def cloth(scene,col,parent,a):
    nx,ny=32,14
    coords=[(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    pts=[base(a,u,v) for u,v in coords];quads=[]
    for j in range(ny):
        for i in range(nx):
            m=j*(nx+1)+i;quads.append((m,m+1,m+nx+2,m+nx+1))
    mesh=bpy.data.meshes.new(a['name']+' | woven cloth');mesh.from_pydata(pts,[],quads);mesh.materials.append(artwork(a['style']))
    uv=mesh.uv_layers.new(name='Warp and weft')
    for face in mesh.polygons:
        face.use_smooth=True
        for li in face.loop_indices:
            u,v=coords[mesh.loops[li].vertex_index];uv.data[li].uv=(u,1-v)
    mesh.update()
    ob=bpy.data.objects.new(a['name']+' | wind',mesh);col.objects.link(ob);ob.parent=parent;ob.location=a['anchor']
    ob['Wind hoist']=a['name'];ob.shape_key_add(name='Rest cloth')
    fps=scene.render.fps/scene.render.fps_base
    for k,per in enumerate(PERIOD):
        for q,fn in ((0.,'cos'),(pi/2,'sin')):
            shape=ob.shape_key_add(name=('Broad fold' if k==0 else 'Trailing ripple')+' | '+fn)
            shape.slider_min=-1;shape.slider_max=1
            for i,(u,v) in enumerate(coords):
                d=harmonic(a,u,v,k,q);shape.data[i].co=tuple(n+m for n,m in zip(pts[i],d))
            fp=shape.driver_add('value');fp.driver.type='SCRIPTED'
            fp.driver.expression=f'{fn}((frame-{scene.frame_start})*{2*pi/(fps*per):.12f})'
    return ob

def cloth_material(style,name):
    if style=='48 stars' and name.startswith('CV5 Signal '):return True
    if any(x in name for x in ('Hinomaru','Flag white','stencil white','Insignia blue')):return True
    return 'signal' in style and ('blue serge' in name or name.startswith('Canvas.'))

def inside(a,x,y,z):
    ux,uy,uz=a['anchor'];l,h=a['size']
    return ux-l-.06<=x<=ux+.07 and abs(y-uy)<.68 and uz-h-.43<=z<=uz+.065

def mask_source(scene,parent,a):
    if not a['source']:return
    ob=next((x for x in parent.children if a['source'] in x.name),None)
    if not ob:raise ValueError('Missing source for '+a['name'])
    good={i for i,m in enumerate(ob.data.materials) if m and cloth_material(a['style'],m.name)}
    indices={vid for face in ob.data.polygons if face.material_index in good and inside(a,*face.center)
             for vid in face.vertices}
    if not indices:raise ValueError('Missing measured cloth on '+ob.name)
    group=ob.vertex_groups.get('Original bunting') or ob.vertex_groups.new(name='Original bunting')
    group.add(list(indices),1,'REPLACE')
    modifier=ob.modifiers.get('Display replacement cloth') or ob.modifiers.new('Display replacement cloth','MASK')
    modifier.vertex_group=group.name;modifier.invert_vertex_group=True

def staff(col,parent):
    from forms import MeshPart,materials,oval,rod
    for m in bpy.data.materials:materials.setdefault(m.name,m)
    frame=MeshPart(col,'Haruna | stern ensign staff and halyard')
    rod(frame,(-108.81,0,5.01),(-109.10,0,10.66),.075,'Haruna | edge',.043,10)
    rod(frame,(-108.82,0,5.03),(-108.86,0,5.74),.126,'Haruna | steel',.093,12)
    oval(frame,-109.10,0,10.68,.073,.073,.084,'Haruna | edge',12,6)
    rod(frame,(-109.08,0,10.32),(-108.88,0,5.70),.014,'Haruna | shadow',n=6)
    ob=frame.finish();ob.parent=parent

def install(scene):
    if scene.get('Wind at the hoist')==1:return FLAG_CENTRES
    col=bpy.data.collections.new('Ensigns and signal bunting | underway wind');scene.collection.children.link(col)
    for key,rows in LAYOUT.items():
        parent=scene.objects.get(ROOTS[key])
        if not parent:raise KeyError(ROOTS[key])
        if key=='haruna':staff(col,parent)
        for a in rows:
            mask_source(scene,parent,a)
            cloth(scene,col,parent,a)
    scene['Wind at the hoist']=1
    return FLAG_CENTRES
