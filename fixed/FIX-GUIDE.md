# Kya karna hai — fix guide (easy version)

Main branch buggy hi rahegi, taaki recording wahi se shuru ho. Ye branch
(`easy-task-fixed`) sirf reference hai: fix kaisa dikhega, ye yahan hai.
Recording me fix haath se type karna hai, yahan se paste nahi karna.

## Bug kahan hai
`app/rate_limit.py` ke `_resolve_limit` function me. Code pehle Redis cache
padhta hai aur value milte hi wahi return kar deta hai. Customer registry
(`app/customers.json`) kabhi check nahi hoti. Northwind ka plan 100 se 1000
ho gaya, lekin cache me purana 100 pada raha (TTL 24 ghante), isliye usage
300-400 hone par bhi false 429 aata raha.

## Fix kya hai
1. Registry ko source of truth banao: sahi limit `customers.json` se lo.
2. Cache se compare karo.
3. Agar cache purana ya khaali hai, to cache ko sahi limit se refresh karo.
4. Sahi limit return karo.

## Test kaise karna hai
`tests/test_tier_upgrade.py` wahi situation banata hai: cache me 100,
registry me 1000. Fix se pehle test fail, fix ke baad pass. Saath me ye bhi
check hota hai ki Acme ka 100 wala limit nahi badla.

Chalao: `pytest -v` — saare 5 test pass hone chahiye.

## Recording me bolna kya hai
`RECORDING-SCRIPT.md` me step-by-step script hai.
