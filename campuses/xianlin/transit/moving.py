"""Two six-car trains ride the actual three-dimensional scene rails.

The movement is staged, without claiming an official speed profile, time
table or type of vehicle assigned to any particular run. The bodies, bogies
and pantographs use the same local dimensions as the transit library.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'campus')]
from transit.build import bogie,metro
from mesh import Mesh
import actions

FPS=24
PITCH=22.80
PIVOT=7.916
WHEELBASE=1.176


class Rail:
    def __init__(self,survey,line):
        self.xyz=survey[:,[5+line*2,6+line*2,2]]
        self.s=np.r_[0.,np.linalg.norm(np.diff(self.xyz,axis=0),axis=1).cumsum()]
        self.s-=np.interp(0.,survey[:,0],self.s)
        if (np.diff(self.s)<=0).any():
            raise ValueError('Bad rail arc lengths')

    def station(self,dist):
        if dist.min()<self.s[0] or dist.max()>self.s[-1]:
            raise ValueError('Overrunning end of guideway')
        return np.stack([np.interp(dist,self.s,v) for v in self.xyz.T],axis=-1)

    def chassis(self,s,arm,reverse=False):
        # Widen longitudinal separation on curves until chord length equals
        # the fixed spacing of the axles or bogie pivots.
        shift=arm
        for _ in range(3):
            p=self.station(s-shift)
            q=self.station(s+shift)
            shift=shift+(arm-np.linalg.norm(q-p,axis=1)*.5)
        d=q-p
        return actions.forward((p+q)*.5,-d if reverse else d),shift


def travel(dt,v=16.4,acc=.92):
    """Start with constant acceleration, limiting the maximum speed."""
    t=np.maximum(0.,dt)
    u=np.minimum(v/acc,t)
    return .5*acc*u*u+(t-u)*v


def motion(t,line):
    # The two trains meet beside the island platform. Each runs to a stop
    # at the far end of the authored track outside the close-up shots.
    if line:
        incoming=-travel(22.65-t,17.3,.938)
        outgoing=travel(t-38.5)
        end=travel(t-85.4)
        return incoming+outgoing-end
    else:
        return -travel(t-1.4,16.85,.94)+travel(t-39.8,16.85,.94)


def formation(survey,times,line):
    names=[]
    parts=[]
    matrices=[]
    rail=Rail(survey,line)
    train=motion(times,line)
    direction=-1 if line==0 else 1
    gap=[]
    error=[]
    cant=[]
    prev=None
    for j,body in enumerate(('end','power','car','car','power','end')):
        centre=train+direction*(j-2.5)*PITCH
        face=direction*(-1 if j in (0,4) else 1)
        rig=f'Line2_{line+1}_{j+1}'
        m,arc=rail.chassis(centre,PIVOT,face<0)
        names.append(rig)
        parts.append('EMU_'+body)
        matrices.append(m)
        ux=m[:,:,0]*direction*face
        if prev is not None:
            gap.extend(np.linalg.norm(m[:,:,3]-11.152*ux-prev,axis=1))
        prev=m[:,:,3]+11.152*ux
        if body=='power':
            contact=m[:,:,3]+7.19*m[:,:,0]+5.12*m[:,:,2]
            normal=rail.station(centre+face*7.19)
            cant.extend(np.abs(contact[:,2]-normal[:,2]-5.12))
        for a in (-1,1):
            track=centre+arc*a
            wheel,wheelarc=rail.chassis(track,WHEELBASE)
            names.append(rig+('_A' if a<0 else '_B'))
            parts.append('EMU_bogie')
            matrices.append(wheel)
            for b in (-1,1):
                foot=wheel[:,:,3]+wheel[:,:,0]*(WHEELBASE*b)
                target=rail.station(track+b*wheelarc)
                error.extend(np.linalg.norm(foot-target,axis=1))
    if min(gap)<.34 or max(gap)>.671 or max(error)>.001 or max(cant)>.094:
        raise ValueError(('Check curve or suspension',min(gap),max(gap),max(error),max(cant)))
    report=dict(direction=int(direction),length_range_m=[float(train.min()),float(train.max())],
                clear_shell_gap_m=[float(min(gap)),float(max(gap))],
                max_axle_centre_delta_mm=round(float(max(error))*1000,6),
                max_wire_z_delta_m=float(max(cant)),gauge_m=1.435)
    return names,parts,matrices,report


def build(stage,folder,film=False,marks=None):
    if marks and not film:
        raise ValueError('Train lettering requires the film rolling stock')
    if film:
        from transit import insignia as detailed

    folder.mkdir(exist_ok=False,parents=True)
    meshes=folder/'models'
    survey=np.array(stage['samples'])
    for form in ['end','power','car','bogie']:
        p=Mesh()
        if form=='bogie':
            (detailed.bogie if film else bogie)(p,0.)
        elif film:
            detailed.metro(p,form,trucks=False,marks=marks)
        else:
            metro(p,form,trucks=False)
        p.save(meshes,'EMU_'+form,'Rail',prototype=True,note='Original 6A study · separate bogie pivots')
    if film:
        detailed.station(stage,marks=marks).save(meshes,'EMU_station_signs','Rail')
    # Extend the 124 m central platform for the outer door positions.
    p=Mesh((*stage['anchor'],np.degrees(stage['yaw'])),stage['station_z'])
    for a in [-1,1]:
        p.instance('metro_cap',a*64.10,0.,0.,np.pi if a<0 else 0.)
    p.save(meshes,'PlatformEnds','Rail')
    names=[]
    models=[]
    frames=np.arange(1,FPS*105+2)
    times=(frames-1)/FPS
    moves=[]
    reports=[]
    for line in [0,1]:
        n,src,mat,stats=formation(survey,times,line)
        names.extend(n)
        models.extend(src)
        moves.extend(mat)
        reports.append(stats)
    actions.save(folder/'rail.npz',names,models,frames,np.stack(moves,axis=1))
    # Re-evaluate the stored animation on every output frame.
    keys=np.arange(1,FPS*105+2)
    _,matrix=actions.matrices(folder/'rail.npz',keys)
    for i,u in enumerate(reports):
        exact=np.stack(formation(survey,(keys-1)/FPS,i)[2],axis=1)
        m=matrix[:,18*i:18*(i+1)]-exact
        e=np.linalg.norm(m[:,:,:,3],axis=-1)
        u['max_interpolation_delta_mm']=round(float(e.max())*1000,3)
        if e.max()>.00013:
            raise ValueError('Sample rate insufficient at curve '+str(e.max()))
    report={'lines':reports,'frames':int(keys[-1]),'fps':FPS,'station_z':stage['station_z']}
    (folder/'rail.json').write_text(json.dumps(report,indent=1))
    print(report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--film',action='store_true')
    p.add_argument('--marks',type=Path)
    opt=p.parse_args()
    build(json.loads(opt.stage.read_text())['rail'],opt.dest,opt.film,opt.marks)
