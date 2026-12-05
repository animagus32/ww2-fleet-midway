"""Prepare the forty-second dusk cut from the detailed Midway exterior scene."""
from pathlib import Path
from math import cos, sin, pi, radians
import sys
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build_launch_film import make_camera, photograph
from forms import MeshPart


def dusk(scene):
    sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    direction=Vector((-.47,.864,.168)).normalized()
    sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    sun.data.color=(1.0,.637,.37);sun.data.energy=2.85;sun.data.angle=radians(2.8);sun.data.specular_factor=.63
    bounce=bpy.data.lights.new('Maritime sky return','SUN')
    bounce.color=(.75,.85,1.0);bounce.energy=1.08;bounce.angle=radians(23)
    fill=bpy.data.objects.new(bounce.name,bounce);sun.users_collection[0].objects.link(fill)
    fill.rotation_euler=Vector((-.33,.63,-.71)).to_track_quat('-Z','Y').to_euler()
    # Grade the photographed cloud shapes in linear light. The analytic sun is aligned
    # with the key and the horizon has the same chromaticity as the far-sea haze.
    nt=scene.world.node_tree;node=nt.nodes.new;link=nt.links.new
    coord=next(n for n in nt.nodes if n.type=='TEX_COORD')
    hdr=next(n for n in nt.nodes if n.type=='TEX_ENVIRONMENT')
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
    height=next(n for n in nt.nodes if n.type=='MAP_RANGE')
    height.inputs['From Min'].default_value=-.008;height.inputs['From Max'].default_value=.16
    lum=node('ShaderNodeRGBToBW');link(hdr.outputs[0],lum.inputs[0])
    ramp=node('ShaderNodeValToRGB');link(lum.outputs[0],ramp.inputs[0]);r=ramp.color_ramp
    r.elements[0].position=.035;r.elements[0].color=(.096,.138,.227,1)
    r.elements[1].position=1;r.elements[1].color=(1.14,.88,.66,1)
    for t,c in ((.17,(.225,.27,.347)),(.40,(.46,.35,.365)),(.72,(.87,.59,.47))):
        r.elements.new(t).color=(*c,1)
    mist=node('ShaderNodeMixRGB');mist.inputs[1].default_value=(.87,.55,.408,1)
    link(height.outputs[0],mist.inputs[0]);link(ramp.outputs[0],mist.inputs[2])
    dot=node('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
    link(coord.outputs['Generated'],dot.inputs[0]);dot.inputs[1].default_value=direction
    def horizon_glow(source,limits,strength):
        feather=node('ShaderNodeMapRange');feather.interpolation_type='SMOOTHERSTEP'
        feather.inputs['From Min'].default_value=limits[0];feather.inputs['From Max'].default_value=limits[1]
        link(dot.outputs['Value'],feather.inputs['Value'])
        mix=node('ShaderNodeMixRGB');mix.blend_type='ADD';link(feather.outputs[0],mix.inputs[0])
        link(source,mix.inputs[1]);mix.inputs[2].default_value=(strength,.73*strength,.46*strength,1)
        return mix.outputs[0]
    colour=horizon_glow(mist.outputs[0],(.89,1.0),.42)
    colour=horizon_glow(colour,(.99990,.999974),6.)
    link(colour,bg.inputs['Color']);bg.inputs['Strength'].default_value=1.0
    scene.view_settings.exposure=-.10
    return sun


def wake(scene,escort):
    ocean=next(o for o in scene.objects if o.name.startswith('North Pacific •'))
    nt=ocean.data.materials[0].node_tree;node=nt.nodes.new;link=nt.links.new
    old=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'wake' in n.image.name.lower())
    destinations=[l.to_socket for l in old.outputs['Color'].links]
    ship=node('ShaderNodeTexCoord');ship.object=escort
    reg=node('ShaderNodeVectorMath');reg.operation='MULTIPLY_ADD'
    reg.inputs[1].default_value=(1.19/640,1.035/320,0)
    reg.inputs[2].default_value=(415/640,.5,0)
    link(ship.outputs['Object'],reg.inputs[0])
    tex=node('ShaderNodeTexImage');tex.image=old.image;tex.extension='CLIP';link(reg.outputs[0],tex.inputs[0])
    strength=node('ShaderNodeMath');strength.operation='MULTIPLY';strength.inputs[1].default_value=.83
    link(tex.outputs['Color'],strength.inputs[0])
    combine=node('ShaderNodeMath');combine.operation='MAXIMUM'
    link(old.outputs['Color'],combine.inputs[0]);link(strength.outputs[0],combine.inputs[1])
    for dst in destinations:link(combine.outputs[0],dst)
    # At film distances a water surface needs to converge to the sky colour without
    # a hard stripe of grazing-angle specular or a visible mesh boundary.
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    fade=bs.inputs['Emission Strength'].links[0].from_socket
    nt.links.remove(bs.inputs['Emission Strength'].links[0]);bs.inputs['Emission Strength'].default_value=0.
    damp=bs.inputs['Base Color'].links[0].from_node
    link(damp.inputs[1].links[0].from_socket,bs.inputs['Base Color'])
    haze=node('ShaderNodeEmission');haze.inputs['Color'].default_value=(.87,.55,.408,1)
    direction=node('ShaderNodeNewGeometry');angle=node('ShaderNodeVectorMath');angle.operation='DOT_PRODUCT'
    angle.inputs[1].default_value=(.47,-.864,-.168)
    link(direction.outputs['Incoming'],angle.inputs[0])
    halo=node('ShaderNodeMapRange');halo.interpolation_type='SMOOTHERSTEP'
    halo.inputs['From Min'].default_value=.89;halo.inputs['From Max'].default_value=1.
    link(angle.outputs['Value'],halo.inputs['Value'])
    tint=node('ShaderNodeMixRGB');tint.blend_type='ADD';tint.inputs[1].default_value=(.87,.55,.408,1)
    tint.inputs[2].default_value=(.42,.307,.193,1);link(halo.outputs[0],tint.inputs[0]);link(tint.outputs[0],haze.inputs[0])
    transition=node('ShaderNodeMixShader')
    link(fade,transition.inputs[0]);link(bs.outputs[0],transition.inputs[1]);link(haze.outputs[0],transition.inputs[2]);link(transition.outputs[0],out.inputs['Surface'])
    rough=bs.inputs['Roughness'].links[0].from_node
    if rough.type=='MAP_RANGE':rough.inputs['To Min'].default_value=.225
    glass=bpy.data.materials.get('Air | canopy')
    if glass:
        glass.surface_render_method='BLENDED'
        glass.use_transparency_overlap=False


def shutter(scene):
    # The parked aircraft keep their opaque blades. Airborne props carry a short,
    # opacity-graded exposure arc which follows the existing animated rotor.
    old=[o for o in scene.objects if o.type=='MESH' and o.parent and
         o.parent.users_collection[0].name.startswith('14') and 'propeller' in o.name]
    bands=[]
    for i,alpha in enumerate((.045,.085,.145,.235)):
        m=bpy.data.materials.new('Air | shutter exposure %d'%i);m.use_nodes=True
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=(.065,.059,.052,1);bs.inputs['Alpha'].default_value=alpha
        bs.inputs['Roughness'].default_value=.64;m.diffuse_color=(.065,.059,.052,alpha)
        try:m.surface_render_method='BLENDED'
        except (TypeError,AttributeError):pass
        bands.append(m)
    mesh_by_original={}
    for ob in old:
        original=ob.data
        if original not in mesh_by_original:
            mesh=original.copy();mesh.name=original.name+' | in-flight shutter'
            for i,mat in enumerate(list(mesh.materials)):
                if mat.name not in ('Air | blade enamel','Air | warm metal','Air | safety yellow'):continue
                m=mat.copy();m.name=mat.name+' | exposed blade'
                bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                bs.inputs['Alpha'].default_value=.51
                try:m.surface_render_method='BLENDED'
                except (TypeError,AttributeError):pass
                mesh.materials[i]=m
            from forms import materials
            for m in bands:materials[m.name]=m
            p=MeshPart(ob.users_collection[0],ob.name+' | trailing exposure')
            for k in range(3):
                a=k*2*pi/3+.19
                for j,(l,r) in enumerate([(-.84,-.59),(-.59,-.36),(-.36,-.17),(-.17,.008)]):
                    for m in range(5):
                        begin=a+l+(r-l)*m/5;end=a+l+(r-l)*(m+1)/5
                        pts=[(.006,radius*cos(t),radius*sin(t)) for radius,t in ((.24,begin),(1.477,begin),(1.477,end),(.24,end))]
                        p.geom(pts,[(0,1,2,3)],bands[j].name)
            ghost=p.finish()
            holder=bpy.data.objects.new('Temporary rotor',mesh);ghost.users_collection[0].objects.link(holder)
            bpy.ops.object.select_all(action='DESELECT');holder.select_set(True);ghost.select_set(True)
            bpy.context.view_layer.objects.active=holder;bpy.ops.object.join()
            mesh_by_original[original]=holder.data;bpy.data.objects.remove(holder,do_unlink=True)
        ob.data=mesh_by_original[original]


def reframe(scene,escort):
    markers={m.frame:m for m in scene.timeline_markers}
    new=make_camera(markers[238].camera.users_collection[0],'E • Haruna passing in the dusk',escort)
    # Slight fore-to-aft trucking keeps the pagoda readable through the cruiser-length profile.
    for f in (238,262,287,312):
        t=(f-238)/74
        photograph(new,Vector((85-37*t,-212+11*t,43-6*t)),Vector((16-10*t,0,15.5)),29.6+.65*t,f)
    markers[238].camera=new;markers[238].name=new.name
    hero=markers[1].camera;hero.animation_data_clear();hero.data.animation_data_clear()
    for f in (1,18,35):
        t=(f-1)/34
        photograph(hero,Vector((94-13*t,-245+8*t,53-3.5*t)),Vector((4-3*t,0,16.5)),29.0+.8*t,f)
    # Track the centre of the three aircraft. Their positions are evaluated in the
    # existing course-parent coordinates, so all three stay inside the wide shot.
    groupcam=markers[433].camera;groupcam.animation_data_clear();groupcam.data.animation_data_clear()
    planes=[o for o in scene.objects if o.name.startswith('SBD-3') and ('master airframe' in o.name or 'wingman' in o.name)]
    assert len(planes)==3
    for f in list(range(433,547,3))+[546]:
        scene.frame_set(f);u=(f-433)/113
        centre=sum((o.location.copy() for o in planes),Vector((0,0,0)))/3
        photograph(groupcam,centre+Vector((40.-9*u,-55.+5*u,25.+2*u)),centre+Vector((0,0,.30)),28.5+1.8*u,f)
    funnel=markers[68].camera;funnel.animation_data_clear();funnel.data.animation_data_clear()
    for f in (68,85,102):
        t=(f-68)/34
        photograph(funnel,Vector((23-6*t,-64+2*t,15+.85*t)),Vector((9.0-2*t,-16,14.4)),36.0+t,f)


def main():
    if Path(bpy.data.filepath).stem!='akagi-1942-midway-refit':raise ValueError('Load the refit model first')
    s=next(s for s in bpy.data.scenes if 'edited camera sequence' in s.name)
    bpy.context.window.scene=s
    escort=next(o for o in s.objects if o.name.startswith('Haruna •'))
    dusk(s);wake(s,escort);shutter(s);reframe(s,escort)
    s.frame_set(1);s.camera=next(m.camera for m in s.timeline_markers if m.frame==1)
    s['Film finish']='Dusk sky, ship-registered Haruna wake, airborne shutter arcs, revised establishing, funnel and Haruna shots.'
    s.render.filepath='//akagi-1942-midway-dusk.mp4';s.render.resolution_percentage=100
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'akagi-1942-midway-dusk.blend'),compress=True)


if __name__=='__main__':main()

