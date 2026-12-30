"""Continuous downpipes. Independent meshes for verticals and wall ties."""
import gables as g


def build(c,s,key,i,j):
    shaft=c.part(key,"leaders")
    metal=c.part(key,"ferrules",1)
    a,b,k=g.offset(i,j)
    datum=g.plinth(i,j)
    roof=g.BASE[i][2]+k

    def vertical(x,y,z,r,mat,dx,dy):
        # The grade can be several metres below the plinth at block 8.
        # Fit the tube to the terrain at its own foot, not at the door.
        base=s.z(*shaft.pos(x,y)[:2])
        shaft.cyl(x,y,base-.176,r,z-base+.176,mat,10)
        metal.cyl(x,y,base-.061,r+.019,.186,"gunmetal",8)
        metal.cyl(x,y,base+.114,r+.026,.038,"rail",8)
        for n in range(g.LEVELS[i]+2):
            level=datum+.264+n*g.STOREY[i]
            if not base+.192<level<z-.167:continue
            metal.cyl(x,y,level-.023,r+.009,.046,"rail",8)
            metal.box(x+dx/2.,y+dy/2.,level,abs(dx)+.04,abs(dy)+.053,.038,"bracket")
        metal.cyl(x,y,z-.131,r+.016,.083,"rail",8)

    with shaft.at(*g.world(i,a,b),0.,g.ANGLE),metal.at(*g.world(i,a,b),0.,g.ANGLE):
        for u in (3.996,9.441,g.WIDTH-3.998):
            vertical(u,-.067,roof-.118,.048,"cool",0.,.143)
        for left,right in ((g.ENDS[1],g.ENDS[2]),(g.ENDS[3],g.ENDS[4])):
            for u,dx in ((left+.011,-.137),(right-.014,.137)):
                # Turn from the edge of the uncovered top landing into
                # the neighbouring masonry just below the roof line.
                z=roof-.811
                vertical(u,8.567,z,.053,"metal",dx,0.)
                metal.tube((u,8.567,z-.042),(u+dx,8.567,z-.042),.056,"metal",8)
        for n in range(3):
            left,right,_,_,v,drop=g.profile(i,j,n)
            centre=(left+right)/2.
            if n==1:
                for dx in (3.71,-3.72):
                    vertical(centre+dx,v+.018,roof+drop-.123,.056,"metal",0.,-.129)
            else:vertical(centre-.03,v,roof+drop-.121,.045,"cap_cold",0.,-.117)
        if j+1<g.count(i):
            x1,y1,z1=g.offset(i,j+1)
            x=(g.WIDTH+x1-a)/2.+.995
            y=max(b,y1)-b+2.17
            # The connecting block is flat. The upper outlet turns back
            # through the parapet and cannot terminate in the air.
            end=g.BASE[i][2]+min(k,z1)-.231
            vertical(x,y-.122,end,.052,"iron",0.,.157)
            metal.tube((x,y-.122,end-.04),(x,y+.033,end-.04),.052,"iron",9)
