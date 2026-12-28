import sys, cv2, numpy as np
sys.path.insert(0, sys.argv[1]); import litmake as L
P=L.P; k=L.k
WARM=np.array([128,220,255],np.float32)
def solid(m, close=15):
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(close,close)))
    cnts,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    out=np.zeros_like(m); cv2.drawContours(out,cnts,-1,1,-1)
    return (cv2.GaussianBlur(out.astype(np.float32),(0,0),2.0)>0.5).astype(np.uint8)
def shape(m, kind):
    s=solid(m)
    cnts,_=cv2.findContours(s,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    out=np.zeros_like(s)
    if kind=='solid': return s
    if kind=='hull':
        cv2.fillPoly(out,[cv2.convexHull(np.vstack(cnts))],1)
    elif kind=='facets':
        for c in cnts: cv2.fillPoly(out,[cv2.approxPolyDP(c,0.012*cv2.arcLength(c,True),True)],1)
    elif kind=='box':
        x,y,w,h=cv2.boundingRect(np.vstack(cnts)); p=6
        cv2.rectangle(out,(x-p,y-p),(x+w+p,y+h+p),1,-1)
    return out
def light(img, s, mode):
    f=s.astype(np.float32); out=img.astype(np.float32)
    if mode=='inner':      # brighter, warm rim inside the edge (the ships' look)
        rim=cv2.GaussianBlur(f-cv2.erode(f,np.ones((5,5))),(0,0),1.2)*f
        out=out*(1+0.25*f[...,None])+WARM*(0.7*rim)[...,None]
    elif mode=='line':     # brighter, a thin warm line just outside
        ring=cv2.dilate(f,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))-f
        ring=cv2.GaussianBlur(ring,(0,0),0.8)
        out=out*(1+0.25*f[...,None]); out=out*(1-ring[...,None])+WARM*ring[...,None]
    elif mode=='glow':     # brighter, a soft warm halo outside
        halo=cv2.GaussianBlur(cv2.dilate(f,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15))),(0,0),5)*(1-f)
        out=out*(1+0.25*f[...,None])+WARM*(0.55*halo)[...,None]
    elif mode=='frame':    # a thin warm box line only
        ring=cv2.dilate(f,np.ones((5,5)))-f
        out=out*(1-ring[...,None])+WARM*ring[...,None]
    return np.clip(out,0,255).astype(np.uint8)
STYLES=[('A  solid shape, inner rim','solid','inner'),('B  solid shape, thin line outside','solid','line'),
        ('C  solid shape, soft glow outside','solid','glow'),('D  faceted shape, line outside','facets','line'),
        ('E  box frame','box','frame')]
if __name__=='__main__':
    jobs=[('kontor','stage0',L.KONTOR,L.empty,13),('fort','stage0',L.FORT,L.empty,13)]
    rows=[]
    for title,src,box,emp,merge in jobs:
        img=cv2.imread(P+src+'.png'); m=L.cut(img,emp,box,merge)
        x0,y0,x1,y1=L.rect(box,12); cells=[]
        plain=cv2.resize(img[y0:y1,x0:x1],None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
        cv2.putText(plain,title+': plain',(6,22),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,0),2); cells.append(plain)
        for name,sh,mode in STYLES:
            o=light(img,shape(m,sh),mode)[y0:y1,x0:x1]
            o=cv2.resize(o,None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
            cv2.putText(o,name,(6,22),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,0),2); cells.append(o)
        rows.append(np.hstack([np.pad(c,((4,4),(4,4),(0,0)),constant_values=255) for c in cells]))
    W=max(r.shape[1] for r in rows)
    cv2.imwrite('.shots/outline-boxes.png',np.vstack([np.pad(r,((0,0),(0,W-r.shape[1]),(0,0)),constant_values=255) for r in rows]))
