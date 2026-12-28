import sys, cv2, numpy as np
sys.path.insert(0, sys.argv[1]); import litmake as L, outlines as O
P=L.P; k=L.k
def largest(m):
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    if n<=1: return m
    return (lab==1+np.argmax(st[1:,cv2.CC_STAT_AREA])).astype(np.uint8)
# The fort's lit twins are fort_sizes.py's.
jobs=[('kontor','stage0',(305,140,64,70),L.empty,13),('yard/work','stage0',L.YARD,L.yardnone,13),('yard/idle','yardidle',L.YARD,L.yardnone,13)]
cells=[]
for out,src,box,emp,merge in jobs:
    img=cv2.imread(P+src+'.png'); m=L.cut(img,emp,box,merge)
    if out.startswith('yard/'):
        # The log heap: thin logs the cut misses, found by their colour against the empty shore.
        hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(np.int16)
        dark=(hsv[...,2]<125)&~((hsv[...,0]>28)&(hsv[...,0]<95)&(hsv[...,1]>55))
        diff=np.abs(img.astype(np.int16)-emp.astype(np.int16)).max(-1)>30
        x0,y0,x1,y1=L.rect(box); logs=np.zeros(m.shape,np.uint8); logs[y0:y1,x0:x1]=(dark&diff)[y0:y1,x0:x1]
        logs=cv2.morphologyEx(logs,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
        logs=cv2.morphologyEx(logs,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
        n,lab,st,_=cv2.connectedComponentsWithStats(logs)
        for i in range(1,n):
            if st[i,cv2.CC_STAT_AREA]>=300: m[lab==i]=1
    if out=='kontor':
        # The people and crates beside the house: cut off at their thin joins, keep the house.
        m=largest(cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))))
        # And no wider than its walls and roof: not its shadow, nor who stands in it.
        house=cv2.fillPoly(np.zeros_like(m),[np.int32([(492,258),(515,243),(527,240),(553,232),(573,250),(570,256),(569,305),(531,316),(496,310),(497,262)])],1)
        m=m&house
    s=O.shape(m,'solid'); lit=O.light(img,s,'line')
    # No further than the line: in a storm the sea of a whole box would lie over the foam.
    a=cv2.GaussianBlur(cv2.dilate(s,np.ones((9,9),np.uint8)).astype(np.float32),(0,0),1.0)
    patch=np.dstack([lit,(np.clip(a,0,1)*255).astype(np.uint8)]); patch[patch[...,3]==0,:3]=0
    cv2.imwrite('assets/harbor/ny/%s_lit.png'%out,patch,[cv2.IMWRITE_PNG_COMPRESSION,9])
    x0,y0,x1,y1=L.rect(box,10); c=cv2.resize(lit[y0:y1,x0:x1],None,fx=1.5,fy=1.5)
    c=cv2.resize(c,(int(c.shape[1]*220/c.shape[0]),220)); cv2.putText(c,out,(4,18),cv2.FONT_HERSHEY_SIMPLEX,0.55,(0,0,0),2); cells.append(c)
rows=[np.hstack(cells)]
W=max(r.shape[1] for r in rows)
cv2.imwrite('.shots/outline-b-all.png',np.vstack([np.pad(r,((0,4),(0,W-r.shape[1]),(0,0)),constant_values=255) for r in rows]))
