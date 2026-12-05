"""Build the standalone fleet edition from the dusk .blend in a background Blender process."""
from pathlib import Path
import sys
from math import tau, pi, cos, sin
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forms import MeshPart, material, materials, rod, sheet
from build_launch_film import make_camera, photograph
import fleet_exteriors as ships
import fleet_action as fx


def new_col(s,name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c


def wake(scene,ship,design):
    sea=next(o for o in scene.objects if o.name.startswith('North Pacific •'))
    nt=sea.data.materials[0].node_tree;node=nt.nodes.new;link=nt.links.new
    image=next(n.image for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'wake' in n.image.name.lower())
    current=[n for n in nt.nodes if n.type=='MATH' and n.operation=='MAXIMUM' and any(l.to_node.type!='MATH' or l.to_node.operation!='MAXIMUM' for l in n.outputs[0].links)]
    current=next(n for n in current if n.label.startswith('Fleet foam') or any(l.from_node.type=='TEX_IMAGE' and l.from_node.image==image for l in n.inputs[0].links))
    previous=current.outputs[0];targets=[l.to_socket for l in previous.links]
    co=node('ShaderNodeTexCoord');co.object=ship
    uv=node('ShaderNodeVectorMath');uv.operation='MULTIPLY_ADD'
    uv.inputs[1].default_value=(261/(design.length*640),31.5/(design.beam*320),0)
    uv.inputs[2].default_value=(415/640,.5,0)
    link(co.outputs['Object'],uv.inputs[0])
    im=node('ShaderNodeTexImage');im.image=image;im.extension='CLIP';link(uv.outputs[0],im.inputs[0])
    loud=node('ShaderNodeMath');loud.operation='MULTIPLY';loud.inputs[1].default_value=.84
    link(im.outputs[0],loud.inputs[0]);union=node('ShaderNodeMath');union.operation='MAXIMUM';union.label='Fleet foam '+ship.name
    link(previous,union.inputs[0]);link(loud.outputs[0],union.inputs[1])
    for dst in targets:link(union.outputs[0],dst)


def flags(col,root,pos,us,phase):
    p=MeshPart(col,root.name+' | ensign and halyards')
    x,y,z=pos
    rod(p,(x,y,z-1.8),(x,y,z+.36),.054,'Haruna | edge',.036,7)
    def wave(u,v):
        return (x-2.18*u, y+.39*sin(6.3*u+phase)*u+.11*sin(13*u+v*2)*u,z-v*1.18-.17*u*u+.085*u*sin(9*u+v))
    def corner(u,v):return wave(u,v)
    for i in range(32):
        for j in range(26):
            u=(i+.5)/32;v=(j+.5)/26
            if us:
                paint=('Insignia blue' if u<.42 and v<7/13 else ('US stencil white' if (j//2)%2 else 'Hinomaru'))
            else:
                from math import atan2
                dx=(u-.385)*2.18;dy=(v-.50)*1.18
                paint='Hinomaru' if dx*dx+dy*dy<.065 or cos(16*atan2(dy,dx))>0 else 'US stencil white'
            sheet(p,[corner(i/32,j/26),corner((i+1)/32,j/26),corner((i+1)/32,(j+1)/26),corner(i/32,(j+1)/26)],paint)
    if us:
        for j in range(6):
            for i in range(8):
                u=.027+i*.051;v=.044+j*.088; a,b,c=wave(u,v)
                sheet(p,[(a-.013,b-.014,c-.011),(a+.013,b-.014,c-.011),(a,b-.014,c+.013)],'US stencil white')
    ob=p.finish();ob.parent=root


def moving_ship(col,course,ob,name,pos,bearing,i):
    ob.name=name;ob.parent=course
    for f in list(range(1,961,24))+[960]:
        t=(f-1)/24
        fx.keys(ob,(pos[0]+.66*t,pos[1]+(.15+i*.025)*t,-.13+.093*sin(t*.67+i)),f,'location')
        fx.keys(ob,(.005*sin(t*.79+i),.0029*cos(t*.516+i),bearing),f,'rotation_euler')


def shot(s,cams,title,start,end,parent,views):
    cam=make_camera(cams,title,parent)
    cam.data.clip_end=15000
    s.timeline_markers.new(title,frame=start).camera=cam
    for f,pos,look,lens in views:
        photograph(cam,Vector(pos),Vector(look),lens,f)
    return cam


def main():
    if Path(bpy.data.filepath).stem!='akagi-1942-midway-dusk':raise ValueError('Open the dusk film as source.')
    s=bpy.data.scenes['Akagi • Midway | edited camera sequence']
    bpy.context.window.scene=s;s.frame_set(1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    materials.update({m.name.removesuffix('.001'):m for m in bpy.data.materials})
    materials.update({m.name:m for m in bpy.data.materials})
    ships.palette();fx.palette()
    col=new_col(s,'21 | Midway surface ships');cfx=new_col(s,'22 | Naval flashes, flight and water entry')
    cams=new_col(s,'23 | Fleet photography')
    course=next(o for o in s.objects if o.name.startswith('Course •'))
    ar,guns,light=ships.build(col,ships.KAGERO)
    no=bpy.data.objects.new('Nowaki',ar.data);col.objects.link(no)
    us,crguns,_=ships.build(col,ships.CRUISER);dd,_,aa=ships.build(col,ships.SIMS)
    assigned=[(ar,'Arashi • Japanese escort',(112,171),.14,ships.KAGERO),(no,'Nowaki • Japanese escort',(-37,106),.10,ships.KAGERO),
      (us,'USS Northampton • CA-26',(2100,-2320),-.23,ships.CRUISER),(dd,'USS Hammann • DD-412',(3400,-3320),.49,ships.SIMS)]
    for i,(ob,title,position,bearing,d) in enumerate(assigned):
        moving_ship(col,course,ob,title,position,bearing,i);wake(s,ob,d)
        flags(col,ob,(-34.7 if d==ships.CRUISER else -21.3,0,28.20 if d==ships.CRUISER else 15.25 if d==ships.KAGERO else 13.1),i>=2,i*1.37)
        ob['Reference basis']={'Kagero class':'Kure Maritime Museum, Yukikaze sea trials, December 1939; sister-ship approximation.','Sims class':'US Navy NH 96827 & NH 96828, Hammann.','Northampton class':'US Navy NH 94596, Northampton at Brisbane, August 1941.'}[d.title]
    plane=fx.torpedo_scene(cfx,course)
    markers={m.frame:m for m in s.timeline_markers}
    # Reposition original cut points while keeping their animated cameras.
    markers[433].frame=468
    markers[547].frame=599
    events=[]
    for f,tip in ((202,guns[0]),(206,guns[-1])):
        fx.muzzle(cfx,ar,tip,-.38,f,True);events.append((f,'heavy',.28))
    for j,f in enumerate((419,422,425)):
        fx.muzzle(cfx,us,crguns[j],.025,f,True);events.append((f,'heavy',.12))
    for j,f in enumerate((775,778,781,791,794,797,803)):
        fx.muzzle(cfx,dd,aa[j%len(aa)],-1.13,f,False);events.append((f,'short',-.22))
    events.append((fx.ENTRY,'water',.24))
    shot(s,cams,'Fleet A • Arashi firing, Nowaki astern',182,237,ar,[(182,(89,104,23),(-4,0,6.4),33),(209,(81,105,21),(-3,0,6.5),33),(237,(72,105,20),(-2,0,6.5),33)])
    shot(s,cams,'Fleet B • Northampton at sea',405,467,us,[(405,(112,158,34),(4,0,10.4),32),(439,(100,159,31),(3,0,11),32.4),(467,(87,160,29.8),(2,0,11.5),32.8)])
    photos=[]
    for f in list(range(fx.START,fx.END+1,3))+[fx.END]:
        u=(f-fx.START)/(fx.END-fx.START);a=fx.plane_pos(f);t=fx.prop_pos(f)
        split=max(0,min(1,(f-fx.RELEASE)/26));keep=max(0,min(1,(f-fx.ENTRY)/23))
        # Start at canopy height; after release let the camera fall behind to read the splash.
        aim=a.lerp(t,.50*split+.36*keep);aim.z+=.20
        pos=aim+Vector((18.0-29.0*u,-25.4-8.0*split,10.3-4.3*u))
        photos.append((f,pos,aim,33.0-1.8*split))
    shot(s,cams,'Fleet C • Devastator drops away from the water entry',fx.START,fx.END,course,photos)
    shot(s,cams,'Fleet D • Hammann deck gun flashes',754,816,dd,[(754,(-49,-84,14),(-8,0,7.2),30),(777,(-43,-72,13),(-12,0,7.35),32.1),(803,(-34,-68,12),(-13,0,7.6),32.8),(816,(-29,-68,12),(-11,0,7.6),33)])
    # Separate deck-level study camera for the contact sheet and viewport review.
    shot(s,cams,'Fleet E • after machine-gun gallery',774,816,dd,[(774,(-30,-15.3,10.0),(-20.5,-1.35,7.15),30),(795,(-28.1,-14.7,9.65),(-20.6,-1.45,7.16),31),(816,(-26.9,-14.7,9.40),(-20.5,-1.4,7.2),32)])
    close=make_camera(cams,'Review • Hammann gun gallery',dd)
    photograph(close,Vector((-26,-12,9.9)),Vector((-20.2,-.8,7.1)),34,780)
    fx.mix_audio(s,events)
    s['Editorial note']='Ships are depicted in separate cinematic vignettes. Japanese destroyers use class photographs. Encounters, dusk and timings are dramatized.'
    s.frame_set(1);s.camera=markers[1].camera
    s.render.filepath='//akagi-1942-midway-fleet.mp4'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'akagi-1942-midway-fleet.blend'),compress=True)
    print('FLEET CUT',len(s.timeline_markers),flush=True)

if __name__=='__main__':main()

