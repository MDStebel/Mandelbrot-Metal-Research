"""Independent real-axis reference for the illustrative kernel probes. Python 3, standard library."""
from decimal import Decimal as D, localcontext
from math import nextafter, inf
from struct import pack, unpack

def fp32(x):
    return unpack("f", pack("f", x))[0]

def run(digits):
    with localcontext() as ctx:
        ctx.prec = digits
        print("Decimal precision", digits)
        for center, width, step, index, budget in [
            (-1.,257,2**-27,256,8),(-2.,3,1e-20,0,128),(-2.,3,1e-20,1,128),(-2.,3,1e-20,2,128),
            (2+2**-27,32,2**-27,14,32),(2+2**-27,32,2**-27,16,32),
            (0.25+1e-5,257,1e-8,0,2048),(0.25+1e-5,257,1e-8,128,2048),(0.25+1e-5,257,1e-8,256,2048)
        ]:
            # Exact binary64 input converted before addition. No absolute binary64 center + offset.
            dc = D.from_float(step) * (D(index)-D(width-1)/2)
            c = D.from_float(center) + dc
            z = D(0)
            escape = None
            for k in range(1,budget+1):
                z = z*z+c
                if abs(z)>2:
                    escape = k
                    break
            print(f"anchor {center}, column {index}, dc {dc:.10g}, c {c:.24g}, budget {budget}, escape {escape}, z {z:.18g}")
            if (center,index)==(0.25+1e-5,0): assert escape==1062
            if (center,index)==(-2.,0): assert escape==1
        z = D(0)
        c = -D(2)-D("1e-20")
        for k in range(1,25):
            z = z*z+c
            if k in (1,2,22,23,24):
                print(f"ideal decimal c, update {k}, z {z:.31g}, |z|-2 {abs(z)-2:.13g}, rounded component {fp32(z):.10g}")
        print()

for d in (80,160):
    run(d)
print("Adjacent binary64 gaps around -2", -2-nextafter(-2,-inf), nextafter(-2,inf)+2)
print("Distinct binary64 absolute coordinates, 9 columns near -2 at 1e-20",len(set(-2+i*1e-20 for i in range(-4,5))))
print("Distinct binary32 local offsets for those columns",len(set(fp32(i*1e-20) for i in range(-4,5))))
