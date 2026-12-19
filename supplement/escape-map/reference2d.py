"""Direct, nonperturbative Mandelbrot check. Python standard library only."""
from decimal import Decimal, localcontext
from pathlib import Path
from collections import Counter
from time import perf_counter
from hashlib import sha256

W,H = 513,257
N = 48

def evaluate(digits):
    zero, two, four = Decimal(0), Decimal(2), Decimal(4)
    with localcontext() as context:
        context.prec = digits
        h = Decimal.from_float(1e-20)
        codes = bytearray()
        for y in range(-H//2+1,H//2+1):
            ci = h*y
            for x in range(-W//2+1,W//2+1):
                cr = h*x - two
                a=b=aa=bb=zero
                for k in range(1,N+1):
                    a,b=aa-bb+cr,two*a*b+ci
                    aa,bb = a*a,b*b
                    if aa+bb>four:
                        codes.append(k)
                        break
                else:
                    codes.append(0)
        assert len(codes)==W*H
        return codes

if __name__=='__main__':
    prev=None
    for digits in [80,160]:
        start=perf_counter()
        buf=evaluate(digits)
        (Path(__file__).parent/f'decimal{digits}.bin').write_bytes(buf)
        print(digits, 'digits', 'pixels', len(buf),'sha256',sha256(buf).hexdigest(),'histogram',sorted(Counter(buf).items()),'wall seconds',perf_counter()-start,flush=True)
        if prev is not None:
            print('Disagreeing first-escape counts across decimal precision settings',sum(a!=b for a,b in zip(prev,buf)))
        prev=buf
