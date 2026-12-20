# Recording script — easy version (Visual Studio only)

Har step me teen cheezein bolo: **kya** kar raha hoon, **kahan** kar raha hoon, **kyun** kar raha hoon. Har 30 second me jagah dobara batao. 15 second se zyada chup mat raho.

## 1. Opening (incident report)
- Bolo: "Main Visual Studio me incident report khol raha hoon, incident folder ke andar incident-report.md file me."
- Bolo: "Northwind ka plan 100 se 1000 requests per minute ho gaya, lekin unhe ab bhi 429 mil raha hai, jabki usage sirf 300-400 hai. Mera kaam hai is false 429 ki wajah dhoondhna aur fix karna."

## 2. Failing test dikhao (tests folder)
- Bolo: "Ab main tests folder me test_tier_upgrade.py khol raha hoon. Ye test wahi situation banata hai: Redis cache me purana limit 100 pada hai, registry me naya limit 1000 hai."
- Terminal me chalao: `pytest tests/test_tier_upgrade.py -v`
- Bolo: "Test fail ho raha hai, kyunki code ab bhi purana cached limit 100 use kar raha hai. Yahi bug hai."

## 3. Bug tak trace karo (app/rate_limit.py)
- Bolo: "Ab main app folder me rate_limit.py khol raha hoon, _resolve_limit function me."
- Bolo: "Dekho, yahan pehle Redis cache padha jata hai, aur agar value mil gayi to wahi return ho jati hai. Registry kabhi check hi nahi hoti. Isliye upgrade ke baad bhi purana 100 chalta raha, 24 ghante ke TTL ke saath."

## 4. Fix karo (wahi function)
- Bolo: "Fix ye hai: registry source of truth hai. Main pehle registry se sahi limit lunga, phir cache se compare karunga, aur agar cache purana hai to use refresh kar dunga."
- Code haath se type karo, paste mat karo. File > Save se save karo, aur bolo kahan save kiya.

## 5. Verify karo (terminal)
- Bolo: "Ab main Visual Studio ke terminal me wahi test dobara chala raha hoon."
- Chalao: `pytest -v`
- Bolo: "Saare test pass hain. Northwind ko ab 1000 milta hai, aur Acme ka 100 wala limit waisa hi hai, matlab doosre customer par koi asar nahi pada."

## 6. Summary (epilogue)
- Bolo: "Root cause: tier limit ka Redis cache upgrade ke baad refresh nahi hota tha. Fix: registry ko source of truth banaya, stale cache refresh hota hai. Saboot: pehle failing test, ab saare test pass. Ek bacha hua risk: cache ab bhi hai, isliye aage chal kar plan-change par cache invalidation alag se jodna chahiye."
