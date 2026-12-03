import numpy as np, json
from scipy.integrate import simpson, quad
R={}
# ---- ship G var2
L=106.0; Lmax=116; B=16.85; H=8.0; D=5250.0; T=4.5; xG=-1.5; zG=7.6; rho=1.025
dL=L/20
y=np.array([0.05,1.25,2.0,4.5,6.4,7.45]+[8.425]*11+[8.05,7.30,6.02,3.9,0.15][1:] ) if False else None
y=np.array([0.05,1.25,2.0,4.5,6.4,7.45,8.425,8.425,8.425,8.425,8.425,8.425,8.425,8.425,8.425,8.425,8.05,7.30,6.02,3.9,0.15])
x=np.arange(21)*dL; xs=L/2-x
S=2*simpson(y,x=x); Ix=2/3*simpson(y**3,x=x)
xf=2*simpson(y*xs,x=x)/S; IyF=2*simpson(y*xs**2,x=x)-S*xf**2
V=D/rho; Cb=V/(L*B*T); Cw=S/(L*B)
zC=T*(5/6-Cb/(3*Cw)); r=Ix/V; Rl=IyF/V
KM=zC+r; h0=KM-zG
TPC=rho*S/100; MTC=D*Rl/(100*L)
R.update(S=S,Ix=Ix,xf=xf,IyF=IyF,V=V,Cb=Cb,Cw=Cw,zC=zC,r=r,Rl=Rl,KM=KM,h0=h0,TPC=TPC,MTC=MTC)
# ---- section geometry
hdd=1.4; bds=1.6; Rb=1.7; mu=0.98; lc=2*dL  # compartment 10-12 шп
# DD left half area (rect minus bilge corner below hdd)
corner=quad(lambda z: Rb-np.sqrt(Rb**2-(Rb-z)**2),0,hdd)[0]
Add=B/2*hdd-corner
# centroid of DD half area
My=quad(lambda z: (B/2-(Rb-np.sqrt(Rb**2-(Rb-z)**2)))**2/2,0,hdd)[0]
Mz=quad(lambda z: (B/2-(Rb-np.sqrt(Rb**2-(Rb-z)**2)))*z,0,hdd)[0]
ydd=My/Add; zdd=Mz/Add
# wing: from hdd to water level, width bds (ignore tiny bilge part above hdd)
xq=-dL  # centroid of compartment 10-12
def flood(T1,both=False):
    hw=T1-hdd
    qdd=rho*mu*Add*lc; qw=rho*mu*bds*hw*lc
    yw=B/2-bds/2; zw=hdd+hw/2
    return qdd,qw,yw,zw
# iterate draft (asym)
T1=T
for i in range(30):
    qdd,qw,yw,zw=flood(T1+ ( (0) ))
    q=qdd+qw
    dT=q/(100*TPC)
    # trim
    tr=q*(xq-xf)/MTC/100   # m, negative = by stern
    Tloc=T+dT - tr*(xq-xf)/L*(-1)*0  # keep simple: level at compartment
    Tloc=T+dT+ (-tr)*( (xf-xq)/L )
    T1=Tloc
yq=-(qdd*ydd+qw*yw)/q; zq=(qdd*zdd+qw*zw)/q
D1=D+q
s=lc*bds; ixw=lc*bds**3/12
h1=h0+q/D1*(T+dT/2-h0-zq) - rho*(ixw+s*yw**2)/D1
Mh=q*abs(yq)
th=np.degrees(np.arctan(Mh/(D1*h1)))
m1=D1*h1*np.radians(1)
thdeck=np.degrees(np.arctan((H-(T+dT))/(B/2)))
tr=q*(xq-xf)/MTC/100
Tf=T+dT+tr*(L/2-xf)/L; Ta=T+dT-tr*(L/2+xf)/L
R.update(Add=Add,corner=corner,ydd=ydd,zdd=zdd,qdd=qdd,qw=qw,q=q,yq=yq,zq=zq,xq=xq,dT=dT,D1=D1,h1=h1,Mh=Mh,th=th,m1=m1,thdeck=thdeck,trim=tr,Tf=Tf,Ta=Ta,T1=T+dT,hw=T1-hdd,s=s,ixw=ixw)
# ---- counterflooding: starboard DD + wing (intact, via kingstons/ballast) symmetric
q2=2*q
dT2=q2/(100*TPC)
D2=D+q2
zq2=zq
h2=h0+q2/D2*(T+dT2/2-h0-zq2)-rho*(ixw+s*yw**2)/D2   # only port wing communicates with sea
tr2=q2*(xq-xf)/MTC/100
Tf2=T+dT2+tr2*(L/2-xf)/L; Ta2=T+dT2-tr2*(L/2+xf)/L
R.update(q2=q2,dT2=dT2,D2=D2,h2=h2,trim2=tr2,Tf2=Tf2,Ta2=Ta2,T2=T+dT2)
json.dump(R,open('r1.json','w'),indent=1,default=float)
for k,v in R.items(): print(k,round(float(v),4))
