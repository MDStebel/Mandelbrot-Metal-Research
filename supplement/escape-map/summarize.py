"""Verify the binary masks and report differences from direct Decimal."""
from pathlib import Path
from collections import Counter
from reference2d import W,H,N

root=Path(__file__).resolve().parent
count=W*H
size=(count+7)//8
def load(key):
    values=(root/(key+'.bin')).read_bytes()
    assert len(values)==count and max(values)<=N
    return values
def readmask(key):
    values=(root/(key+'.bits')).read_bytes()
    assert len(values)==N*size
    return values
def pack(values,limit):
    mask=bytearray(size)
    for i,value in enumerate(values):
        if 0<value<=limit:
            mask[i//8] |= 1<<(i%8)
    return mask
def report():
    direct=load('decimal160')
    print('Grid',W,H,'pixels',count)
    print('80 vs 160 decimal digits, differing first counts',sum(x!=y for x,y in zip(load('decimal80'),direct)))
    print('Fast source vs preview, differing pixel-budget pairs',sum((x^y).bit_count() for x,y in zip(readmask('fast'),readmask('preview'))))
    print('Fast source vs safe source, differing pixel-budget pairs',sum((x^y).bit_count() for x,y in zip(readmask('fast'),readmask('safe'))))
    oracle=[pack(direct,k) for k in range(1,N+1)]
    for key in ['preview','fast','safe']:
        vals=load(key)
        raw=readmask(key)
        print('\n',key)
        classification=[]
        for k in range(1,N+1):
            mask=raw[(k-1)*size:k*size]
            if pack(vals,k)!=mask:
                raise ValueError(f'Nonmonotone or inconsistent rendered response for {key}, N={k}')
            classification.append(sum((x^y).bit_count() for x,y in zip(mask,oracle[k-1])))
        print('Monotonicity check passed for every pixel.')
        print('Disagreeing classifications for N=1...48, in order',classification)
        print('Detected by N=48, Decimal and Metal',count-direct.count(0),count-vals.count(0))
        print('No escape in either at N=48',sum(a==0 and b==0 for a,b in zip(vals,direct)))
        delta=Counter(a-b for a,b in zip(vals,direct) if a and b)
        print('First detection differences in updates, Metal minus Decimal, for samples escaping in both',sorted(delta.items()))
        print('Earlier, same, later updates',sum(v for k,v in delta.items() if k<0),delta[0],sum(v for k,v in delta.items() if k>0))
        early=[(i%W-W//2,i//W-H//2,vals[i],direct[i]) for i in range(count) if 0<vals[i]<direct[i]]
        print('Early pixels (x,y,Metal,Decimal), first 10',early[:10])
        late=[(i%W-W//2,i//W-H//2) for i in range(count) if 0<direct[i]<vals[i]]
        print('Late counts at x negative, zero and positive',sum(x<0 for x,y in late),sum(x==0 for x,y in late),sum(x>0 for x,y in late))
        print('At (−1,0), Metal and Decimal',vals[count//2-1], direct[count//2-1])
if __name__=='__main__': report()
