"""One conforming two-colour surface for each SBD fuselage roundel."""
from math import cos, pi, sin, sqrt, tau

import bmesh
from refit_aircraft import SHAPES, fuse_section, xat

def repair(mesh):
    if mesh.get('SBD roundel revision',0)>=1:return False
    # Wing markings are several metres from the fuselage.
    def label(m):return m.name.split('.')[0] if m else ''
    slots={label(m):i for i,m in enumerate(mesh.materials)}
    if not {'US stencil white','Insignia blue'}<=slots.keys():return False
    white,blue=slots['US stencil white'],slots['Insignia blue']
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        old=[]
        for face in bm.faces:
            if face.material_index not in (white,blue):continue
            x,y,z=face.calc_center_median()
            if -2.48<x<-1.47 and abs(y)<1.15 and abs(z)<.55:
                old.append(face)
        if not old:return False
        bmesh.ops.delete(bm,geom=old,context='FACES')
        s=SHAPES['SBD-3'];radius=.355;n=80;nwhite=7;ntotal=12
        for side in (-1,1):
            def vertex(dx,dz):
                t=.637-dx/s.length;w,h,zc=fuse_section(s,t)
                y=w*sqrt(max(.04,1-(dz/h)**2))+.018
                return bm.verts.new((xat(s,t),side*y,zc+dz))
            def facet(vertices,color):
                face=bm.faces.new(vertices if side>0 else vertices[::-1]);face.material_index=color;face.smooth=True
            center=vertex(0,0);rings=[[] for k in range(ntotal)]
            for j in range(n):
                theta=tau*j/n;sector=j//8;f=theta-sector*pi/5
                ra,rb=(.94,.36) if sector%2==0 else (.36,.94)
                bound=radius*ra*rb*sin(pi/5)/(rb*sin(pi/5-f)+ra*sin(f))
                for k,ring in enumerate(rings,1):
                    r=bound*k/nwhite if k<=nwhite else bound+(radius-bound)*(k-nwhite)/(ntotal-nwhite)
                    ring.append(vertex(r*sin(theta),r*cos(theta)))
            for j in range(n):
                k=(j+1)%n;facet([center,rings[0][j],rings[0][k]],white)
                for i in range(1,ntotal):
                    facet([rings[i-1][j],rings[i][j],rings[i][k],rings[i-1][k]],
                          white if i<nwhite else blue)
        bm.normal_update();bm.to_mesh(mesh);mesh.update()
        mesh['SBD roundel revision']=1
        return True
    finally:
        bm.free()
