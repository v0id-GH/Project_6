raw=open('../drawing/Dokovyy_chertezh_DOU-G2_ishodnyy.dxf','rb').read().decode('utf-8')
L=raw.split('\r\n')
# locate HANDSEED value
i=L.index('$HANDSEED'); assert L[i+1].strip()=='5'; seed=int(L[i+2],16)
# end of ENTITIES
e=None
for k in range(len(L)-1):
    if L[k].strip()=='2' and L[k+1]=='ENTITIES': s=k
for k in range(s,len(L)):
    if L[k].strip()=='0' and L[k+1]=='ENDSEC': e=k;break
h=[seed]
def nh():
    v=h[0]; h[0]+=1; return format(v,'X')
def G(c,v): return [f'{c:>3}',str(v)]
STY=['  6','K5LT_BASIC',' 62','   150','420','    33023','370','    60']
def rect(x0,y0,x1,y1):
    out=['  0','LWPOLYLINE']+G(5,nh())+G(330,'1F')+G(100,'AcDbEntity')+G(8,'0')+STY+G(100,'AcDbPolyline')+G(90,'        4')+G(70,'     1')+G(43,'0.0')
    for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]: out+=G(10,repr(x))+G(20,repr(y))
    return out
def line(x0,y0,x1,y1):
    return ['  0','LINE']+G(5,nh())+G(330,'1F')+G(100,'AcDbEntity')+G(8,'0')+STY+G(100,'AcDbLine')+G(10,repr(x0))+G(20,repr(y0))+G(30,'0.0')+G(11,repr(x1))+G(21,repr(y1))+G(31,'0.0')
def mtext(x,y,hgt,s):
    return ['  0','MTEXT']+G(5,nh())+G(330,'1F')+G(100,'AcDbEntity')+G(8,'0')+G(62,'     7')+G(100,'AcDbMText')+G(10,repr(x))+G(20,repr(y))+G(30,'0.0')+G(40,repr(hgt))+G(41,'0.0')+G(46,'0.0')+G(71,'     1')+G(72,'     1')+G(1,f'\\H3.5;\\W0.965;\\Q15;\\Q15;\\H{hgt:.2f};{s}')+G(7,'KTEXTSTYLE')+G(73,'     1')+G(44,'1.0')
cx,cy=263.2227837725745,242.6175351306526
new=[]
new+=rect(cx-4,cy-4,cx+4,cy+4)
new+=line(cx-4,cy-4,cx+4,cy+4)+line(cx-4,cy+4,cx+4,cy-4)   # крест — отличает доп. клетку
new+=mtext(cx+5.2,cy-1.8,2.5,'Д')
new+=mtext(35.2,19.3,5.0,'8. Подкрепление миделя (ПЗ-6): при постановке по варианту №2 установить 2 доп. клетки Д 2000х2000 мм')
new+=mtext(35.2,12.2,5.0,'на 10 шп. (по одной с каждого борта, yср = 4,25 м от ДП); ординаты торцов a/b/c - 585/760/975 мм, как у клетки №2.')
L=L[:e]+new+L[e:]
L[i+2]=format(h[0],'X')
open('../drawing/Dokovyy_chertezh_DOU-G2_PZ6.dxf','wb').write('\r\n'.join(L).encode('utf-8'))
print('seed',format(seed,'X'),'->',L[i+2])
