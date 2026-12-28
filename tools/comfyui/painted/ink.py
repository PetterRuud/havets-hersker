import cv2, numpy as np, sys
k=1.6
def building_mask(img, empty, box, thr=24, merge=13):
    x,y,w,h=box; x0,y0,x1,y1=int(x*k),int(y*k),int((x+w)*k),int((y+h)*k)
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(np.int16)
    H,S,V=hsv[...,0],hsv[...,1],hsv[...,2]
    stone=(S<52)&(V>55)
    roof=((H<14)|(H>165))&(S>90)&(V>60)
    shadow=(V<80)&(S<120)&~((H>30)&(H<95)&(S>70))
    wood=(H>=8)&(H<22)&(S>70)&(V<150)
    green=(H>28)&(H<95)&(S>55)
    tan=(H>=12)&(H<=28)&(S>=52)&(S<130)&(V>150)
    looks=(stone|roof|shadow|wood)&~green&~tan
    d=np.abs(img.astype(np.int16)-empty.astype(np.int16)).max(-1)>thr
    m=np.zeros(img.shape[:2],np.uint8); m[y0:y1,x0:x1]=(looks&d)[y0:y1,x0:x1]
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(merge,merge)))
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    keep=np.zeros_like(m)
    if n>1:
        big=st[1:,cv2.CC_STAT_AREA].max()
        for i in range(1,n):
            if st[i,cv2.CC_STAT_AREA]>=big*(0.15 if merge<20 else 0.5): keep[lab==i]=1
    cnts,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    filled=np.zeros_like(keep); cv2.drawContours(filled,cnts,-1,1,-1)
    filled=(cv2.GaussianBlur(filled.astype(np.float32),(0,0),1.5)>0.5).astype(np.uint8)
    return filled
def ink(img, m, px=2):
    ring=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*px+1,2*px+1)))-m
    out=img.copy(); out[ring>0]=(out[ring>0]*0.2+np.array([15,18,23])*0.8).astype(np.uint8)
    return out, ring
