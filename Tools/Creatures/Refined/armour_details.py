"""Layered keratin around the scythe sockets and forearm joints."""
import math
from mathutils import Vector as V
import details


def layered_armour(pair,base_definition,mutant_definition,chitin,edge):
    for sign,side in [(1,'L'),(-1,'R')]:
        bone='aux_upper.'+side;center=V(mutant_definition[bone][0]);anchor=V(base_definition[bone][0])
        vertices=[];faces=[];uv=[];rows=7;columns=48
        for layer in range(2):
            for row in range(rows+1):
                q=row/rows
                for col in range(columns+1):
                    a=-2.15+4.40*col/columns
                    radius=.023+.039*q
                    radius*=1-.055*math.sin(a*9+.4)**8*q*q
                    flare=.003*math.sin(a*3+.6)*q
                    x=sign*(.020*(1-q*q)+.001*math.sin(a*37+q*5)*q-(.002 if layer else 0))
                    vertices.append(center+V((x,radius*math.cos(a),radius*.82*math.sin(a)+flare)))
        stride=columns+1;count=(rows+1)*stride
        for layer in range(2):
            for row in range(rows):
                for col in range(columns):
                    i=layer*count+row*stride+col;face=(i,i+1,i+stride+1,i+stride)
                    faces.append(face if layer==0 else tuple(reversed(face)))
                    uv.append([(col/columns,row/rows),((col+1)/columns,row/rows),((col+1)/columns,(row+1)/rows),(col/columns,(row+1)/rows)])
        boundary=list(range(stride))+[r*stride+columns for r in range(1,rows+1)]+[rows*stride+c for c in range(columns-1,-1,-1)]+[r*stride for r in range(rows-1,0,-1)]
        for j,a in enumerate(boundary):
            b=boundary[(j+1)%len(boundary)];faces.append((a,b,b+count,a+count));uv.append([(0,0),(1,0),(1,1),(0,1)])
        base=[anchor+(p-center)*.001 for p in vertices]
        pair.add(base,vertices,faces,[{bone:1}]*len(vertices),chitin,uv,'mutant')
        # The overlapping leaves follow the forearm axis, with the blade growing out beneath them.
        bone='aux_lower.'+side;head,tail,_=mutant_definition[bone];head,tail=V(head),V(tail)
        direction=(tail-head).normalized();normal=V((sign,0,0));normal=(normal-direction*normal.dot(direction)).normalized();across=direction.cross(normal).normalized()
        for i,t in enumerate([.14,.39,.64]):
            center=head.lerp(tail,t)+normal*(.025-i*.002)
            start=len(pair.mutant)
            details.plate(pair,(0,0,0),.026-i*.003,.065-i*.005,.010,chitin,bone,base_definition[bone][0])
            for k in range(start,len(pair.mutant)):
                p=pair.mutant[k];pair.mutant[k]=center+across*p.x+direction*p.y+normal*p.z
