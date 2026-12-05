"""Shader and geometry nodes for the same packed wake and breaker maps as the exhibit."""
import math
from pathlib import Path

import bpy


class Nodes:
    def __init__(self, tree):
        self.tree = tree
        self.new = tree.nodes.new
        self.link = tree.links.new

    def assign(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.link(value, socket)
        else:
            socket.default_value = value

    def math(self, op, *args):
        n = self.new('ShaderNodeMath')
        n.operation = op
        for s, v in zip(n.inputs, args):
            self.assign(s, v)
        return n.outputs[0]

    def vec(self, op, *args):
        n = self.new('ShaderNodeVectorMath')
        n.operation = op
        for s, v in zip(n.inputs, args):
            self.assign(s, v)
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def xyz(self, x, y, z=0):
        n = self.new('ShaderNodeCombineXYZ')
        for s, v in zip(n.inputs,(x,y,z)):
            self.assign(s,v)
        return n.outputs[0]

    def split(self, v):
        n = self.new('ShaderNodeSeparateXYZ')
        self.link(v,n.inputs[0])
        return n.outputs

    def smooth(self, value, lo, hi):
        n = self.new('ShaderNodeMapRange')
        n.interpolation_type='SMOOTHSTEP'
        self.link(value,n.inputs['Value'])
        n.inputs['From Min'].default_value=lo
        n.inputs['From Max'].default_value=hi
        return n.outputs[0]

    def blend(self, strength, a, b):
        n=self.new('ShaderNodeMixRGB')
        for socket,value in zip(n.inputs,(strength,a,b)):
            self.assign(socket,value)
        return n.outputs[0]


def arrange(tree):
    """Lay out generated graphs by dependency so their controls remain editable."""
    memo = {}
    def depth(node):
        if node not in memo:
            parents = [l.from_node for s in node.inputs for l in s.links]
            memo[node] = 1 + max((depth(p) for p in parents), default=-1)
        return memo[node]
    rows={}
    for node in tree.nodes:
        col=depth(node);row=rows.get(col,0)
        node.location=(col*188,-row*148);node.hide=node.type not in ('GROUP_INPUT','GROUP_OUTPUT','GROUP','TEX_IMAGE')
        rows[col]=row+1


def packed_image(name):
    f=Path(__file__).resolve().parents[1]/'watch_viewer'/name
    image=bpy.data.images.load(str(f),check_existing=True)
    image.colorspace_settings.name='Non-Color'
    image.pack()
    return image


def group(title, domain, inputs, outputs):
    tree=bpy.data.node_groups.new(title,domain)
    for direction,fields in [('INPUT',inputs),('OUTPUT',outputs)]:
        for name,socket in fields:
            tree.interface.new_socket(name=name,in_out=direction,socket_type='NodeSocket'+socket)
    g=Nodes(tree)
    return g,g.new('NodeGroupInput').outputs,g.new('NodeGroupOutput').inputs


def wash_group(image, geometry):
    domain='GeometryNodeTree' if geometry else 'ShaderNodeTree'
    g,ins,out=group('Pacific | moving ship wash '+('lift' if geometry else 'colour'),domain,
                    [('Ship position','Vector'),('Time','Float'),('Scale X','Float'),('Scale Y','Float')],
                    [('Bow','Float'),('Lift','Float'),('Stern','Float')])
    op=g.math
    px,py,_=g.split(ins['Ship position'])
    x=op('MULTIPLY',px,ins['Scale X']);y=op('MULTIPLY',py,ins['Scale Y'])
    stream=op('MULTIPLY_ADD',op('MULTIPLY',ins['Time'],5.9),ins['Scale X'],x)
    aft=op('MULTIPLY_ADD',g.smooth(x,-235,113),-2.7,2.94)
    def eddy(a,b,c,d,small):
        first=op('SINE',op('MULTIPLY_ADD',stream,a,op('MULTIPLY',y,b)))
        second=op('SINE',op('MULTIPLY_ADD',stream,c,op('MULTIPLY',y,d)))
        return op('MULTIPLY',aft,op('MULTIPLY_ADD',second,small,first))
    u=op('MULTIPLY_ADD',op('ADD',x,eddy(.16,.23,.31,-.08,.6)),1/640,415/640)
    v=op('MULTIPLY_ADD',op('ADD',y,eddy(.085,.13,.26,-.20,.5)),1/320,.5)
    sampler=g.new('GeometryNodeImageTexture' if geometry else 'ShaderNodeTexImage')
    if geometry:
        sampler.inputs['Image'].default_value=image
    else:
        sampler.image=image
    sampler.extension='CLIP'
    g.link(g.xyz(u,v),sampler.inputs['Vector'])
    rgb=g.new('FunctionNodeSeparateColor' if geometry else 'ShaderNodeSeparateColor')
    g.link(sampler.outputs['Color'],rgb.inputs[0])
    g.link(rgb.outputs['Red'],out['Bow'])
    g.link(op('DIVIDE',op('MULTIPLY',.98,rgb.outputs['Green']),op('SQRT',ins['Scale X'])),out['Lift'])
    g.link(rgb.outputs['Blue'],out['Stern'])
    arrange(g.tree)
    return g.tree


def wash_at(g,group,position,time,scale):
    n=g.new('GeometryNodeGroup' if g.tree.bl_idname=='GeometryNodeTree' else 'ShaderNodeGroup')
    n.node_tree=group
    for socket,value in zip(n.inputs,(position,time,*scale)):
        g.assign(socket,value)
    return n.outputs


def breaker_group(image):
    g,ins,out=group('Pacific | ageing windward breaker','ShaderNodeTree',
        [('Wave field','Vector'),('Speed','Float'),('Repeat length','Float'),('Phase offset','Float')],[('Coverage','Float')])
    op=g.math
    along,phase,time=g.split(ins['Wave field'])
    cycles=op('MULTIPLY_ADD',phase,-1/math.tau,.36)
    age=op('FRACT',cycles);wave=op('FLOOR',cycles)
    birth=op('SUBTRACT',time,op('DIVIDE',op('MULTIPLY',op('SUBTRACT',age,.11),math.tau),ins['Speed']))
    def gust(a,b,c):
        return op('SINE',op('MULTIPLY_ADD',along,a,op('MULTIPLY_ADD',birth,b,op('MULTIPLY',wave,c))))
    gustiness=op('MULTIPLY_ADD',gust(.036,.48,2.37),.26,op('MULTIPLY_ADD',gust(.081,-.27,1.71),.24,.50))
    offset=op('SINE',op('MULTIPLY_ADD',along,.047,ins['Phase offset']))
    u=op('ADD',op('DIVIDE',along,ins['Repeat length']),op('MULTIPLY_ADD',wave,.382,
            op('MULTIPLY_ADD',offset,.012,op('MULTIPLY',time,.003))))
    sample=g.new('ShaderNodeTexImage');sample.image=image;sample.extension='REPEAT'
    g.link(g.xyz(u,age),sample.inputs['Vector'])
    g.link(op('MULTIPLY',sample.outputs['Color'],g.smooth(gustiness,.17,.78)),out[0]);arrange(g.tree)
    return g.tree


def surface(sea,ships,waves,scales):
    tree=sea.data.materials[0].node_tree;g=Nodes(tree);op=g.math
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked)
    clean=next(n for n in tree.nodes if n.type=='VALTORGB').outputs['Color']
    norm=bs.inputs['Normal'].links[0].from_socket
    rough=bs.inputs['Roughness'].links[0].from_node
    break_group=breaker_group(packed_image('breaker-ribbons.png'))
    wash=wash_group(packed_image('ship-wash.png'),False)
    cap=0.
    for i,(w,repeat,weight) in enumerate(zip(waves[1:3],(295,191),(.94,.57)),1):
        field=g.new('ShaderNodeAttribute');field.attribute_name=f'Pacific wind {i}'
        n=g.new('ShaderNodeGroup');n.node_tree=break_group
        for sock,val in zip(n.inputs,(field.outputs['Vector'],w['speed'],repeat,w['phase'])):
            g.assign(sock,val)
        cap=op('MAXIMUM',cap,op('MULTIPLY',weight,n.outputs[0]))
    clock=g.split(field.outputs['Vector'])[2]
    bow=tail=lift=0.
    for ship,_ in ships:
        co=g.new('ShaderNodeTexCoord');co.object=ship;co.label=ship.name
        sample=wash_at(g,wash,co.outputs['Object'],clock,scales[ship])
        bow=op('MAXIMUM',bow,sample['Bow'])
        tail=op('MAXIMUM',tail,sample['Stern'])
        lift=op('MAXIMUM',lift,sample['Lift'])
    foam=op('SUBTRACT',1.,op('MULTIPLY',op('SUBTRACT',1.,bow),op('SUBTRACT',1.,tail)))
    coverage=op('MINIMUM',.94,op('MAXIMUM',op('MULTIPLY',.81,cap),op('MULTIPLY',1.12,foam)))
    tint=g.blend(op('MULTIPLY',tail,.64),clean,(.085,.217,.235,1))
    paint=g.blend(coverage,tint,(.69,.78,.77,1));paint.node.label='Fresh foam and bubble wash'
    bump=g.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.35;bump.inputs['Distance'].default_value=.22
    g.link(norm,bump.inputs['Normal']);g.link(lift,bump.inputs['Height'])
    g.link(bump.outputs[0],bs.inputs['Normal']);g.link(paint,bs.inputs['Base Color']);g.link(coverage,rough.inputs['Value'])
    # Preserve the original camera-distance haze, wind chop and world lighting.
    active=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    needed={active};stack=[active]
    while stack:
        for socket in stack.pop().inputs:
            for edge in socket.links:
                if edge.from_node not in needed:
                    needed.add(edge.from_node);stack.append(edge.from_node)
    for n in list(tree.nodes):
        if n not in needed:
            tree.nodes.remove(n)
    arrange(tree)
