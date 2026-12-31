"""Check that a valid mid-route contact passes and mutations are rejected."""
import argparse
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from entryproof import tracks,compare_hits,load_hits


def check(model,folder):
    _,_,parts=tracks(model,folder)
    original=load_hits(folder/'verify.csv')
    dense=load_hits(folder/'dense.csv')
    compare_hits(original,dense,parts)
    # Choose a stride off the first leg. Its leg index is not zero.
    i=next(j for j,row in enumerate(original) if row[1]>0)
    j=next(j for j,row in enumerate(dense) if tuple(row[:2])==tuple(original[i,[0,2]]))
    rejected=0
    for array,row,columns in [(original,i,range(12)),(dense,j,[0,1,*range(3,12)])]:
        for col in columns:
            old=array[row,col]
            try:
                array[row,col]=old+1
                compare_hits(original,dense,parts)
            except ValueError as exc:
                if str(exc)!='original stride ray mismatch':raise
                rejected+=1
            else:raise ValueError(('unexpected pass',row,col))
            finally:array[row,col]=old
    compare_hits(original,dense,parts)
    print('strides',len(original),'dense',len(dense),'corruptions rejected',rejected)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path)
    p.add_argument('folder',type=Path)
    check(**vars(p.parse_args()))
