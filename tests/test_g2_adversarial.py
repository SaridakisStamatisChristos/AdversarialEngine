"""Deterministic independent oracles and negative contracts for G2."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations, product
import json
import random
from statistics import median as reference_median
import unittest

from adversarial_engine import bounds, estimators, inference, robust, math_suite
from adversarial_engine.studio.contracts import decode, encode
from adversarial_engine.studio.registry import validate
from adversarial_engine.studio import evidence


class Adversarial(unittest.TestCase):
    def test_exact_median_and_trim(self):
        rng=random.Random(0xAE6201)
        for i in range(512):
            n=rng.randrange(1,13)
            xs=[F(rng.randrange(-10**18,10**18+1),10**6) for _ in range(n)]
            if i%4==0:
                xs=[F(rng.randrange(-2,3)) for _ in range(n)]
            center=reference_median(xs)
            self.assertEqual(robust.median(xs),center,(i,xs))
            self.assertEqual(robust.median_absolute_deviation(xs),
                             reference_median([abs(x-center) for x in xs]),i)
            t=rng.randrange((n+1)//2)
            ordered=sorted(xs)
            kept=ordered[t:n-t]
            expected=sum(kept,F(0))/len(kept)
            self.assertEqual(estimators.trimmed_mean(xs,t),expected,i)
            clamped=[max(kept[0],min(kept[-1],x)) for x in xs]
            self.assertEqual(estimators.winsorized_mean(xs,t),sum(clamped,F(0))/n,i)
            p=F(rng.randrange(101),100)
            self.assertEqual(robust.quantile(xs,p),-robust.quantile([-x for x in xs],1-p),i)
            rng.shuffle(xs)
            self.assertEqual(robust.median(xs),center,i)
        self.assertEqual(robust.median([1,4]),F(5,2))
        self.assertEqual(estimators.trimmed_mean([0,2,4,50],1),3)

    def test_retained_bounds_enumeration(self):
        rng=random.Random(0xAE6202)
        for i in range(180):
            xs=tuple(F(rng.randrange(-5,6),10) for _ in range(rng.randrange(1,10)))
            for d in range(len(xs)):
                retained=list(combinations(xs,len(xs)-d))
                ms=[reference_median(s) for s in retained]
                av=[sum(s,F(0))/len(s) for s in retained]
                self.assertEqual(bounds.median_retained_enclosure(xs,d),(min(ms),max(ms)),(i,d))
                self.assertEqual(bounds.retained_mean_enclosure(xs,d),(min(av),max(av)),(i,d))
        self.assertEqual(bounds.median_retained_enclosure([0,3,9],1),(F(3,2),F(6)))

    def test_binomial_enumeration(self):
        # Exhaustive bit strings, not production combinatorial weights.
        for n in range(11):
            counts=Counter(sum(bits) for bits in product((0,1),repeat=n))
            for k in range(n+1):
                for alt in ("less","greater","two-sided"):
                    if alt=="less":
                        total=sum(v for j,v in counts.items() if j<=k)
                    elif alt=="greater":
                        total=sum(v for j,v in counts.items() if j>=k)
                    else:
                        total=sum(v for v in counts.values() if v<=counts[k])
                    self.assertEqual(inference.binomial_half_test(k,n,alt),F(total,2**n),(n,k,alt))

    def test_fisher_enumeration(self):
        # Enumerate assignments of row membership among labeled observations.
        for n in range(8):
            for row in range(n+1):
                for col in range(n+1):
                    counts=Counter(sum(i<col for i in group)
                                   for group in combinations(range(n),row))
                    for a,weight in counts.items():
                        b,c,d=row-a,col-a,n-row-col+a
                        expected=F(sum(w for w in counts.values() if w<=weight),sum(counts.values()))
                        self.assertEqual(inference.fisher_exact(a,b,c,d),expected,(a,b,c,d))
                        self.assertEqual(inference.fisher_exact(c,d,a,b),expected)
                        self.assertEqual(inference.fisher_exact(b,a,d,c),expected)

    def test_holm_oracle(self):
        rng=random.Random(0xAE6203)
        for i in range(300):
            values=[F(rng.randrange(21),20) for _ in range(rng.randrange(0,20))]
            ordered=sorted(values)
            expected=tuple(min(F(1),max((len(values)-j)*p for j,p in enumerate(ordered) if p<=x))
                           for x in values)
            self.assertEqual(inference.holm_adjust(values),expected,i)

    def test_request_boundaries(self):
        rng=random.Random(0xAE6204)
        for i in range(512):
            seed=rng.randrange(2**64)
            req={"schema":1,"operation":"reference","backend":"python",
                 "parameters":{"sessions":rng.randrange(1,10_000_001),"seed":seed}}
            a=validate(req)
            self.assertEqual(a.payload(),req)
            self.assertEqual(validate(decode(encode(req))).fingerprint,a.fingerprint)
            for value in (True,False,None,str(seed),-1,2**64,float(seed)):
                bad=deepcopy(req)
                bad["parameters"]["seed"]=value
                with self.assertRaises(ValueError,msg=(i,value)):
                    validate(bad)
        for seed in (0,2**64-1):
            self.assertEqual(validate({"schema":1,"operation":"reference","backend":"python",
                                      "parameters":{"seed":seed}}).payload()["parameters"]["seed"],seed)
        with self.assertRaises(ValueError):
            validate({"schema":1,"operation":"replicated","backend":"python",
                      "parameters":{"sessions":10_000_000,"replicates":2}})

    def test_strict_json(self):
        rng=random.Random(0xAE6205)
        for i in range(256):
            k="key"+str(rng.randrange(100_000))
            raw='{"'+k+'":1,"'+k+'":2}'
            with self.assertRaises(ValueError,msg=i):
                decode(raw)
        for value in ("NaN","Infinity","-Infinity","1e999","-1e999"):
            with self.assertRaises(ValueError):
                decode('{"x":'+value+'}')
        self.assertEqual(decode('{"x":1e-300}'),{"x":1e-300})

    def test_portable_hash_and_members(self):
        raw=math_suite.encode(math_suite.build())
        package=evidence.pack("c5",{"mathematics.json":raw})
        self.assertEqual(evidence.unpack(package),("c5",{"mathematics.json":raw}))
        obj=json.loads(package)
        old=obj["members"]["mathematics.json"]["sha256"]
        rng=random.Random(0xAE6206)
        for i in range(64):
            changed=deepcopy(obj)
            pos=rng.randrange(64)
            changed["members"]["mathematics.json"]["sha256"]=old[:pos]+("0" if old[pos]!="0" else "1")+old[pos+1:]
            with self.assertRaises(ValueError,msg=i):
                evidence.unpack(encode(changed))
        for name in ("../outside","/tmp/outside","extra.json","C:/outside"):
            changed=deepcopy(obj)
            changed["members"][name]=changed["members"].pop("mathematics.json")
            with self.assertRaises(ValueError):
                evidence.unpack(encode(changed))
        for cut in (1,10,len(package)//2):
            with self.assertRaises(ValueError):
                evidence.unpack(package[:cut])

    def test_depth_budget(self):
        for depth in (33,40,64,100):
            raw=b'{"x":'+b'['*depth+b'0'+b']'*depth+b'}'
            with self.assertRaises(ValueError):
                evidence.bounded_json(raw)
        self.assertEqual(evidence.bounded_json(b'{"x":[1]}'),{"x":[1]})
