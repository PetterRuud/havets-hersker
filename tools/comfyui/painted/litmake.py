import sys, cv2, numpy as np
sys.path.insert(0, sys.argv[1]); import ink
P=sys.argv[1]+('/sources/' if sys.argv[1].endswith('painted') else '/paint/'); k=1.6
empty=cv2.imread(P+'empty.png'); yardnone=cv2.imread(P+'yardnone.png')
FORT=(200,116,100,82); KONTOR=(305,140,66,70); YARD=(428,236,197,98)
def rect(box,pad=0):
    x,y,w,h=box; return int((x-pad)*k),int((y-pad)*k),int((x+w+pad)*k),int((y+h+pad)*k)
def box_alpha(shape, box):
    x0,y0,x1,y1=rect(box); a=np.zeros(shape[:2],np.float32); a[y0:y1,x0:x1]=1
    return cv2.GaussianBlur(a,(0,0),3.0)
def cut(img, emp, box, merge):
    seed=ink.building_mask(img,emp,box,merge=merge)
    diff=(np.abs(img.astype(np.int16)-emp.astype(np.int16)).max(-1)>24).astype(np.uint8)
    x0,y0,x1,y1=rect(box)
    gc=np.full(img.shape[:2],cv2.GC_BGD,np.uint8)
    gc[y0:y1,x0:x1]=cv2.GC_PR_BGD
    gc[(diff>0)&(gc==cv2.GC_PR_BGD)]=cv2.GC_PR_FGD
    gc[(cv2.erode(seed,np.ones((5,5),np.uint8))>0)]=cv2.GC_FGD
    gc[(diff==0)&(gc!=cv2.GC_BGD)]=cv2.GC_BGD  # unchanged from the empty hill: not the building
    bg=np.zeros((1,65),np.float64); fg=np.zeros((1,65),np.float64)
    cv2.grabCut(img,gc,None,bg,fg,6,cv2.GC_INIT_WITH_MASK)
    m=((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(m); keep=np.zeros_like(m)
    if n>1:
        big=st[1:,cv2.CC_STAT_AREA].max()
        for i in range(1,n):
            if st[i,cv2.CC_STAT_AREA]>=big*0.05: keep[lab==i]=1
    return (cv2.GaussianBlur(keep.astype(np.float32),(0,0),1.0)>0.5).astype(np.uint8)
def lit(img, m):
    m=m.astype(np.float32)
    inner=cv2.erode(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    rim=cv2.GaussianBlur(m-inner,(0,0),1.0)*m
    out=img.astype(np.float32)*(1+0.25*m[...,None])+np.array([128,220,255],np.float32)*(0.6*rim)[...,None]
    return np.clip(out,0,255).astype(np.uint8)
def main():
    jobs=[('kontor','stage0',KONTOR,empty,13),('yard/work','stage0',YARD,yardnone,13),('yard/idle','yardidle',YARD,yardnone,13)]
    cells=[]
    for out,src,box,emp,merge in jobs:
        img=cv2.imread(P+src+'.png'); a=box_alpha(img.shape,box); m=cut(img,emp,box,merge); L=lit(img,m)
        cv2.imwrite('assets/harbor/ny/%s_lit.png'%out,np.dstack([L,(a*255).astype(np.uint8)]))
        x0,y0,x1,y1=rect(box,8); a2=img[y0:y1,x0:x1]; b2=L[y0:y1,x0:x1]
        h=200; ra=cv2.resize(a2,(int(a2.shape[1]*h/a2.shape[0]),h)); rb=cv2.resize(b2,(ra.shape[1],h))
        c=np.vstack([ra,np.full((4,ra.shape[1],3),255,np.uint8),rb]); cv2.putText(c,out,(4,18),cv2.FONT_HERSHEY_SIMPLEX,0.55,(0,0,0),2); cells.append(c)
    rows=[]
    for i in range(0,len(cells),6):
        r=cells[i:i+6]; rows.append(np.hstack(r))
    W=max(r.shape[1] for r in rows); rows=[np.hstack([r,np.full((r.shape[0],W-r.shape[1],3),255,np.uint8)]) for r in rows]
    cv2.imwrite('.shots/painted-lit.png',np.vstack(rows))


if __name__=="__main__":
    main()
