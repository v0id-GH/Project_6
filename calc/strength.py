import numpy as np, json
B=16.85;H=8.0;hdd=1.4;bds=1.6;Rb=1.7
# elements: name, F (cm2), z (m), i0 own (cm2*m2), side ('P' port,'S' stbd,'C')
E=[]
def add(n,F,z,i0=0.0,side='C'): E.append([n,F,z,i0,side])
# Upper deck
for sd in 'PS':
    add('Настил ВП (s11)',B/2*100*1.1,H,side=sd)
    add('Продольные балки ВП, ф10 ×13',13*9.4,H-0.06,side=sd)
    for zd,nm in [(5.8,'2-й палубы'),(3.6,'3-й палубы')]:
        add(f'Настил {nm} (s6)',(B/2-bds)*100*0.6,zd,side=sd)
        add(f'Продольные балки {nm}, ф10 ×10',10*9.4,zd-0.06,side=sd)
    add('Ширстрек (s12), h=1,5 м',150*1.2,H-0.75,(1.5**2/12)*150*1.2,sd)
    add('Обшивка борта (s10), h=4,8 м',480*1.0,1.7+2.4,(4.8**2/12)*480*1.0,sd)
    add('Продольные балки борта, ф10 ×6',6*9.4,4.3,side=sd)
    # bilge strake quarter arc R=1.7, t=15mm : z centroid R(1-2/pi); I about own centroid
    Lb=np.pi/2*Rb*100
    zc=Rb*(1-2/np.pi)
    Iz0=Rb**3*(np.pi/4-2/np.pi*1) # I about center for quarter arc (thin, per unit thickness): R^3*(pi/4) about horizontal axis through center; shift
    # proper: I about center axis = t*R^3*∫cos^2 = t R^3 (pi/4); centroid dist from center d=2R/pi
    Ic=1.5*Rb**3*np.pi/4*100 # cm*m^3 -> cm2*m2 (t cm * R m^... ) handle: t[cm]*R[m]^3*100? keep consistent below
    Ic=1.5*100*Rb**3*np.pi/4      # t(cm)*length scale(cm/m=100)*m^3 -> cm2*m2
    d=2*Rb/np.pi
    i0=Ic-1.5*Lb*d**2
    add('Скуловой пояс (s15), R=1,7 м',1.5*Lb,zc,i0,sd)
    add('Обшивка днища (s14)',(B/2-Rb)*100*1.4,0.0,side=sd)
    add('Продольные балки днища, р24а ×9',9*31.8,0.14,side=sd)
    add('Днищевой стрингер (s10), h=1,4',140*1.0,0.7,(1.4**2/12)*140,sd)
    add('Настил второго дна (s7)',(B/2-1.0)*100*0.7,hdd,side=sd)
    add('Продольные балки второго дна, р20а ×9',9*26.0,hdd-0.12,side=sd)
    add('Внутренний борт (s8), h=6,6',660*0.8,hdd+3.3,(6.6**2/12)*660*0.8,sd)
    for zd in (3.6,5.8):
        add(f'Платформа двойного борта на {zd} м (s9)',bds*100*0.9,zd,side=sd)
add('Вертикальный киль (s14), h=1,4',140*1.4,0.7,(1.4**2/12)*140*1.4,'C')
def table(E):
    F=sum(e[1] for e in E); S=sum(e[1]*e[2] for e in E)
    I=sum(e[1]*e[2]**2+e[3] for e in E)
    zn=S/F; In=I-F*zn**2
    return F,S,I,zn,In
F,S,I,zn,In=table(E)
Wd=In/(H-zn)/1e4; Wb=In/zn/1e4   # cm2*m2 -> m3: cm2=1e-4 m2
print('intact',F,zn,In*1e-4,Wd,Wb)
# ---- damage: port bilge zone 3, hole 4x2m (z 0.3..2.3) + deformed elements
dam=[]
# bilge strake portion z 0.3..1.7: arc length
phi1=np.arccos(1-0.3/Rb); arc=Rb*(np.pi/2-phi1)
# centroid of arc from phi1 to pi/2: z = R - R*avg(cos) ; avg cos = (1-sin phi1)/(pi/2-phi1)
zc_arc=Rb-Rb*(1-np.sin(phi1))/(np.pi/2-phi1)
dam.append(['Скуловой пояс (участок пробоины, дуга %.2f м)'%arc,-1.5*arc*100,zc_arc,0,'P'])
dam.append(['Обшивка борта z=1,7…2,3 м',-60*1.0,2.0,-(0.6**2/12)*60,'P'])
dam.append(['Продольные балки скулы/борта в зоне пробоины, 2 шт',-2*9.4,1.5,0,'P'])
dam.append(['Продольные балки днища у скулы (деформ.), 2 шт р24а',-2*31.8,0.14,0,'P'])
dam.append(['Крайний лист второго дна (деформ.), 1,0 м',-100*0.7,hdd,0,'P'])
dam.append(['Продольные балки второго дна (деформ.), 2 шт р20а',-2*26.0,hdd-0.12,0,'P'])
dam.append(['Внутренний борт z=1,4…2,4 (деформ.)',-100*0.8,1.9,-(1.0**2/12)*100*0.8,'P'])
E2=E+dam
F2,S2,I2,zn2,In2=table(E2)
Wd2=In2/(H-zn2)/1e4; Wb2=In2/zn2/1e4
print('damaged',F2,zn2,In2*1e-4,Wd2,Wb2, 'dW%',(1-min(Wd2,Wb2)/min(Wd,Wb))*100)
# moments
L=106;D=5250
q=json.load(open('r1.json'))
M0=D*L/200
qa=q['q']; a=abs(q['xq'])
dM1=qa*(L/8-a/4)
M1=(D+qa)*L/200+dM1
qs=q['q2']; dM2=qs*(L/8-a/4); M2=(D+qs)*L/200+dM2
Wmin=min(Wd2,Wb2); W0=min(Wd,Wb)
sig0=M0/W0/10; sig1=M1/Wmin/10; sig2=M2/Wmin/10
print(M0,dM1,M1,dM2,M2,sig0,sig1,sig2)
out=dict(E=E,dam=dam,F=F,S=S,I=I,zn=zn,In=In,Wd=Wd,Wb=Wb,F2=F2,S2=S2,I2=I2,zn2=zn2,In2=In2,Wd2=Wd2,Wb2=Wb2,M0=M0,dM1=dM1,M1=M1,dM2=dM2,M2=M2,sig0=sig0,sig1=sig1,sig2=sig2,arc=arc)
json.dump(out,open('r2.json','w'),default=float,ensure_ascii=False,indent=1)
