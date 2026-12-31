"""Stohess: senate forecourt, jewellers' arcade, open coffee rooms and formal promenade."""
from random import Random
from math import pi,tau,sin,cos
from kit import Batch,instance
from urban import PLAZAS,GARDENS,place_tree
from inner_dress import put,standard,lamp,TEA,FLORIST,NEWS
from district import prop,MARKET,CARTS,HOMES
from parterre import radial_ring,bed,bench,cypress,pot,trim,fountain
from civic import lathe
from botany import coppice,meadow

PARK_X=-75.5
PARK_Y=-116.5

def piazza():
    rng=Random(275)
    instance(fountain(),'Armillary fountain  •  Great market',PLAZAS,(46.5,-106,.0))
    # Contrasting bands of hard stone, integrated flush with the surrounding paving.
    b=Batch()
    for side in (-1,1):
        for i,x in enumerate((12.4,24.316,67.982,79.883)):
            for k in range(21):
                y=-106+side*(1.501*k+.753)
                b.box((x,y,.001),(.353,1.481,.048),'stone',tint=.786+rng.random()*.334,bevel=.009)
        for x in (30.29,62.711):
            for k in range(16):
                y=-106+side*(1.452*k+.726)
                b.box((x,y,.001),(.238,1.442,.049),'marble',tint=.763+rng.random()*.194)
        for j in range(18):
            y=-106+side*(12.37+j*1.146)
            for x in (44.19,48.81):
                b.box((x,y,.001),(.313,1.137,.049),'stone',tint=.839+rng.random()*.252)
        for j in range(31):
            y=-106+side*32.311
            x=46.5+(j-15)*2.128
            b.box((x,y,.003),(2.11,.309,.046),'granite',tint=.814+rng.random()*.206)
    b.finish('Piazza  •  Travertine bands',PLAZAS)
    # Passing carriages keep the central strip clear. The east end of the square
    # is occupied by tables, florists, handcarts and a long walk of limes.
    for j,x in enumerate((18.2,74.8)):
        for k,y in enumerate((-84.84,-127.16)):
            bed(x,y,8.13,12.18,True)
            for i in range(2):
                place_tree(x,y+(-2.83 if i else 2.83),9.94+rng.uniform(-.89,1.36),51+i+j+k,2 if j==1 or k==1 else 1,z=.152)
            for side in (-1,1):
                instance(bench(False),'Seat  •  Western lime',PLAZAS,(x+side*5.24,y,.012),-side*pi/2)
            for side in (-1,1):
                lamp(x+side*4.921,y-6.64,.492*j)
    for i,x in enumerate((31.34,61.66)):
        for j,y in enumerate((-83.91,-128.16)):
            lamp(x,y,pi*(i+.25))
            instance(pot(i+j),'Pot  •  Bronze and terracotta',PLAZAS,(x,y+1.13,.014),.77*i,1.376)
    for i,x in enumerate((34.71,58.28,40.23,52.78)):
        instance(pot(i),'Urn  •  Hall steps',PLAZAS,(x,-69.92,.013),.319*i,1.24)
    for i,x in enumerate((23.33,34.34,52.7,68.88)):
        lamp(x,-140.61,.33)
    for i,x in enumerate((18.79,23.56,30.52,38.15,56.42,64,70.16,76.35)):
        instance(pot(i%4),'Urn  •  Loggia',PLAZAS,(x,-142.21,.018),i*.37,.838+rng.random()*.22)
    for i,x in enumerate((29.38,37.48,55.71,64.57)):
        for j,y in enumerate((-97.43,-114.57)):
            if i in (1,2):continue
            instance(bench(True),'Seat  •  Armillary',PLAZAS,(x,y,.021),(-1 if i else 1)*pi/2)
    for i,(x,y,a) in enumerate(((26.82,-75.19,.068),(62.81,-79.84,-.136),
                  (36.69,-135.63,1.48),(68.12,-120.58,3.244),
                  (5.991,-93.86,3.046),(5.46,-152.75,3.18),(-6.871,-166.35,-.052),
                  (-32.01,-127.36,.04),(-28.71,-48.36,3.15),(-31.36,-211.49,.145))):
        put('carriage',x,y,a,col=CARTS,tint=rng.uniform(.745,1.12))

def coffee_rooms():
    from mercantile import terrace
    rng=Random(111)
    seats=((82.293,-114.41,-pi/2),(82.438,-121.27,-pi/2+.021),
           (82.41,-81.46,-1.551),(47.49,-140.81,pi+.051),(59.58,-140.52,pi-.051),
           (-31.66,-193.93,pi/2-.047),(6.93,-212.31,-1.683),
           (-31.84,-203.55,1.608),(6.876,-170.41,-pi/2+.023))
    for i,(x,y,a) in enumerate(seats):
        tone=rng.uniform(.793,1.018)
        if i in (0,5):
            ob=put('coffee',x,y,a,z=.015,col=TEA,tint=tone,seed=8 if i==0 else 0)
            ob.name=f'Coffee and newspaper  •  {i+1:02d}'
            import hearth
            hearth.steam(ob,(.977,-.525,.847),(.054,.057,.259),2)
        else:
            terrace(i,x,y,a,tone)
    for j,(x,y,a) in enumerate(((81.81,-101.96,-1.61),(81.05,-95.79,-1.549),
             (18.07,-140.03,3.139),(23.64,-139.71,3.069),(-31.523,-54.41,1.668),
             (7.155,-195.32,-1.524),(-31.178,-212.53,1.589))):
        if j in (1,3):
            prop('cloth' if j==1 else 'baker',x,y,a,z=.014,col=MARKET,tint=rng.uniform(.793,1.071))
        else:
            put('flowers',x,y,a,z=.014,col=FLORIST,tint=rng.uniform(.793,1.071))
    for i,(k,x,y,a) in enumerate((('fruit',-6.53,-189.52,1.535),('baker',-6.71,-196,1.492),
               ('cloth',-6.64,-201.54,1.61),('cloth',29.49,-139.88,3.11),('cart',35.66,-139.47,1.61),
               ('fish',-27.71,-94.78,1.592),('wagon',5.84,-203.815,3.33),('cart',-6.572,-80.26,.143),
               ('crates',83.62,-99.17,.746),('firewood',-32.942,-201.02,1.69),('jars',13.86,-140.99,.794),
               ('baskets',19.38,-137.39,.173),('barrels',-7.64,-184.42,.416),('crates',-7.66,-197.87,.196),
               ('baskets',81.78,-106.452,.442),('baskets',6.89,-191.791,.658),('jars',8.83,-205.53,.534),
               ('crates',-30.23,-208.05,.372),('barrels',-27.52,-40.91,.468),
               ('crates',-29.02,-102.45,.047),('jars',-30.716,-59.52,.131))):
        prop(k,x,y,a,z=.012,col=MARKET,tint=rng.uniform(.749,1.119))
    for i,(x,y) in enumerate(((79.44,-106.226),(73.87,-137.56),(12.64,-137.32),
            (6.55,-224.28),(-32.17,-187.55),(-6.71,-174.51),(-6.8,-111.61),(-28.71,-66.59))):
        standard(x,y,i,True,4.67)

def quays():
    rng=Random(7818)
    for x,dates in ((-30.15,[-238.1,-223.33,-201.39,-173.61,-154.61,-135.82,-107.76,-85.4,-73.14,-46.49,-25.61]),
                    (-6.616,[-228.2,-206.96,-172.21,-151.65,-132.91,-108.61,-87.11,-69.37,-50.62,-27.47]),
                    (6.59,[-233.27,-188.66,-162.71,-141.04,-113.43,-78.68,-54.31,-28.34])):
        for i,y in enumerate(dates):
            h=rng.uniform(7.64,12.1)
            if x>0 and y>-135:h*=.869
            place_tree(x,y,h,94+i,2 if (-228<y<-170 or -114<y<-92) else 1)
            if i%2==0:
                instance(bench(False),'Bench  •  Avenue',PLAZAS,(x+(.774 if x<0 else -.84),y-2.51,.012),pi/2 if x<-25 else -pi/2)
    for i,x in enumerate((-25.63,-8.435,5.127)):
        for j,y in enumerate((-238.3,-208.3,-175.32,-150.53,-126.01,-103.46,-76.98,-52.41,-28.72)):
            if x>0 and j in (1,2,3):continue
            lamp(x,y,.228*j)
    for i,(x,y,a) in enumerate(((-26.38,-107.09,1.83),(-8.77,-180.17,1.16),(-8.61,-215.13,2.51),(-26.558,-145.5,1.33))):
        instance(pot(i),'Flower bowl  •  Bridge',PLAZAS,(x,y,.021),a,1.34)

def park():
    rng=Random(963)
    x0,y0=PARK_X,PARK_Y
    b=Batch()
    b.box((0,0,-.027),(83,97,.053),'gravel',tint=1.22)
    for j in (-1,1):
        for k in (-1,1):
            x=k*22.5
            y=j*26.5
            bed(x+x0,y+y0,30,37,True,'sandstone',.0)
            for h in (-1,1):
                for p in (-1,1):
                    loc=(x+x0+h*11.3,y+y0+p*14.73,.166)
                    instance(cypress(1+int(p==h)),'Cypress  •  Garden',GARDENS,loc,rng.uniform(0,tau),rng.uniform(.882,1.26))
            for a in range(12):
                angle=tau*a/12
                u,v=9.37*cos(angle),10.54*sin(angle)
                instance(coppice(a%3,True),'Laurel  •  Hedge',GARDENS,(x+x0+u,y+y0+v,.128),.44*a,1.43)
            for p in range(5):
                t=tau*p/5
                place_tree(x+x0+5.38*cos(t),y+y0+6.62*sin(t),rng.uniform(6.734,9.213),116+p+2*k+j,1,z=.151)
            b0=Batch()
            for i in range(14):
                t=tau*i/14
                b0.box((11.14*cos(t),11.14*sin(t),.082),(4.986,.171,.228),'sandstone',rot=t+pi/2,bevel=.018)
            b0.finish('Copied border  •  Rose garden',GARDENS,(x+x0,y+y0,.154))
    for sign in (-1,1):
        for k in range(15):
            b.box((sign*5.22,(k-7)*6.323,.004),(.276,6.297,.059),'stone',tint=.86)
        for k in range(17):
            b.box(((k-8)*4.724,sign*5.493,.003),(4.706,.219,.052),'stone')
        for i in range(7):
            y=(i-3)*12.23
            if i==3:continue
            instance(bench(True),'Promenade  •  Seat',PLAZAS,(x0+sign*6.307,y0+y,.004),-sign*pi/2)
            lamp(x0+sign*6.61,y0+y+4.38,.47*i)
        for i in range(6):
            x=(i-2.5)*13.31
            if abs(x)<10.:continue
            lamp(x0+x,y0+sign*6.61,pi/6)
    b.finish('Park  •  Promenade',GARDENS,(x0,y0,0))
    instance(fountain(),'Armillary fountain  •  West park',PLAZAS,(x0,y0,.01),pi/4,.716)

def build():
    piazza()
    coffee_rooms()
    quays()
    park()
