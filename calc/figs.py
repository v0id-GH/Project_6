import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Rectangle, Polygon
plt.rcParams['font.family']='DejaVu Sans'
B=16.85;H=8;hdd=1.4;bds=1.6;R=1.7;b2=B/2
def hull(side):
    t=np.linspace(0,np.pi/2,30)
    xs=side*(b2-R+R*np.sin(t)); zs=R-R*np.cos(t)
    return xs,zs
fig,ax=plt.subplots(figsize=(8,4.6))
# outer
xp,zp=hull(-1); xs,zs=hull(1)
X=list(xp[::-1])+list(xs)+[b2,-b2]; Z=list(zp[::-1])+list(zs)+[H,H]
ax.plot(X+[X[0]],Z+[Z[0]],'k',lw=1.6)
# flooded port DD + wing
zz=np.linspace(0,hdd,30); xin=-(b2-(R-np.sqrt(R**2-(R-zz)**2)))
poly=[(0,0)]+list(zip(xin,zz))+[(0,hdd)]
ax.add_patch(Polygon(poly,closed=True,fc='#9ecae1',ec='none'))
T1=4.62
ax.add_patch(Rectangle((-b2,hdd),bds,T1-hdd,fc='#9ecae1',ec='none'))
# counterflood stbd
poly2=[(-x,z) for x,z in poly]
ax.add_patch(Polygon(poly2,closed=True,fc='#c7e9c0',ec='none'))
ax.add_patch(Rectangle((b2-bds,hdd),bds,T1-hdd,fc='#c7e9c0',ec='none'))
# inner structure
ax.plot([-b2+1.0,b2-1.0],[hdd,hdd],'k',lw=1)
for s in (-1,1):
    ax.plot([s*(b2-bds)]*2,[hdd,H],'k',lw=1)
    for zd in (3.6,5.8): ax.plot([s*b2,s*(b2-bds)],[zd,zd],'k',lw=0.8)
for zd in (3.6,5.8): ax.plot([-(b2-bds),b2-bds],[zd,zd],'k',lw=1)
ax.plot([0,0],[0,hdd],'k',lw=1); 
for s in (-1,1): ax.plot([s*4.2]*2,[0,hdd],'k',lw=0.7)
ax.plot([0,0],[-0.6,H+0.8],'k-.',lw=0.7); ax.text(0.15,H+0.45,'ДП',fontsize=8)
ax.plot([-b2-1.5,b2+1.5],[4.5,4.5],'b--',lw=0.9); ax.text(b2+0.3,4.6,'ВЛ 4,5',color='b',fontsize=8)
# damage zone
th=np.linspace(np.arccos(1-0.3/R),np.pi/2,20)
dx=-(b2-R+R*np.sin(th)); dz=R-R*np.cos(th)
ax.plot(list(dx)+[-b2,-b2],list(dz)+[2.3,2.3],'r',lw=4)
ax.annotate('Пробоина 4×2 м\n(зона 3, левый борт)',xy=(-b2,1.2),xytext=(-b2-5.5,-1.4),color='r',fontsize=8,arrowprops=dict(arrowstyle='->',color='r'))
ax.text(-5.5,0.4,'ДД л.б.\n(затоплено)',fontsize=7,ha='center')
ax.text(3.6,0.4,'ДД пр.б.\n(контрзатопл.)',fontsize=7,ha='center')
ax.text(0,H+0.15,'ВП',ha='center',fontsize=7); ax.text(-3,5.9,'2-я палуба',fontsize=7); ax.text(-3,3.7,'3-я палуба',fontsize=7)
ax.text(-b2-1.6,9.0,'B = 16,85 м; H = 8,0 м; hдд = 1,4 м; bдб = 1,6 м; Rскулы = 1,7 м',fontsize=8)
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-b2-6,b2+3); ax.set_ylim(-2,9.6)
plt.tight_layout(); plt.savefig('../figures/Sechenie_G_povrezhdenie.png',dpi=200)

# dock plan
fig,ax=plt.subplots(figsize=(9,3.4))
Ld=132;Bd=22
ax.add_patch(Rectangle((-Ld/2,-Bd/2),Ld,Bd,fc='none',ec='k',lw=1.5))
ax.text(-Ld/2+1,Bd/2+0.8,'Плавучий док №4: L=132 м, Bсв=22,0 м',fontsize=8)
# ship outline (approx) centered: midship at x=0, bow to right
L=116; x=np.linspace(-58,58,200)
def hb(x):
    xs=(x+53)/106*20  # station from stern? use mirrored simple shape
    return np.clip(8.425*np.minimum(1,np.minimum((58-x)/40,(x+58)/18)**0.5),0,8.425)
yb=hb(x); ax.plot(x,yb,'k',lw=1); ax.plot(x,-yb,'k',lw=1)
ax.plot([-46.9,46.9],[0,0],color='saddlebrown',lw=4,alpha=0.6); ax.text(10,0.6,'килевая дорожка 93,8 м',fontsize=7)
cells=[-30,-16,16,30]
for cx in cells:
    for s in (-1,1): ax.add_patch(Rectangle((cx-1,s*4.1-0.75),2,1.5,fc='#bbbbbb',ec='k'))
for s in (-1,1): ax.add_patch(Rectangle((0-1,s*4.1-1),2,2,fc='#fdae6b',ec='r',lw=1.2))
ax.text(-14,-9.8,'доп. клетки 2000×2000 на 10 шп. (мидель)',fontsize=7,color='r')
ax.add_patch(Rectangle((-5,8.425-0.9),4,0.9,fc='r',ec='r'))
ax.text(-42,9.3,'пробоина л.б. (1…5 м в корму от миделя)',fontsize=7,color='r')
ax.plot([0,0],[-12.5,10.5],'k-.',lw=0.6); ax.text(0.5,-12.3,'10 шп.',fontsize=7)
ax.annotate('нос',xy=(62,0),fontsize=8)
ax.set_aspect('equal'); ax.axis('off'); plt.tight_layout(); plt.savefig('../figures/Razmeshchenie_v_doke_4.png',dpi=200)
