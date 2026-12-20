# Recording script — 20 minute version (Visual Studio only)

Target: 18-22 minute. Minimum 15 minute se kam nahi. Har step me bolo:
**kya** kar raha hoon, **kahan** kar raha hoon, **kyun** kar raha hoon.
Har 30 second me jagah dobara batao. 15 second se zyada chup mat raho.
Jaldi mat karo — har file khol kar 1-2 minute usi par bolo.

## 0:00-2:00 Opening (incident folder)
- Visual Studio me incident folder kholo, incident-report.md kholo.
- Bolo: "Main Visual Studio me hoon, incident folder ke andar incident-report.md file khol raha hoon."
- Bolo: "Northwind Traders ka plan Growth se Enterprise ho gaya, limit 100 se 1000 requests per minute. Lekin upgrade ke baad bhi unhe 429 mil raha hai, jabki unka usage sirf 300-400 hai. Mera kaam hai is false 429 ki wajah dhoondhna, fix karna, aur test se prove karna."
- Report ki background table dheere padho aur bolo: purana plan, naya plan, usage, kab shuru hua.

## 2:00-4:00 Repo samjho (app folder)
- app folder kholo, customers.json kholo.
- Bolo: "Ab main app folder me customers.json khol raha hoon. Yahan Northwind ka limit 1000 saaf dikh raha hai, aur Acme ka 100. Matlab registry me upgrade sahi se apply ho gaya hai, galti kahin aur hai."
- main.py kholo, bolo service kya karti hai, /v1/data endpoint, X-API-Key header.

## 4:00-7:00 Failing test (tests folder + terminal)
- tests folder me test_tier_upgrade.py kholo, line by line samjhao.
- Bolo: "Ye test wahi situation banata hai jo incident me hui: Redis cache me purana limit 100 pada hai, registry me naya 1000 hai."
- Terminal kholo, bolo kahan ho, chalao: `pytest tests/test_tier_upgrade.py -v`
- Bolo: "Test fail ho raha hai. Code ab bhi purana cached limit 100 use kar raha hai. Yahi bug hai, aur ye test mera saboot hai."

## 7:00-11:00 Bug tak trace (app/rate_limit.py)
- rate_limit.py kholo, _resolve_limit function par jao.
- Bolo: "Ab main app folder me rate_limit.py khol raha hoon, _resolve_limit function me."
- Line by line bolo: pehle cache padha, value mili to wahi return, registry kabhi check nahi hoti, TTL 24 ghante hai isliye purana 100 din bhar chalta raha.
- Bolo: "Isiliye usage limit se kam hone par bhi 429 aaya. Limit galat nahi thi, cache purana tha."
- dispatch function bhi dikhao: count key, 429 response, Retry-After header.

## 11:00-15:00 Fix karo (wahi function, haath se type)
- Bolo: "Fix ye hai: registry source of truth hai. Main pehle registry se sahi limit lunga, phir cache se compare karunga, aur cache purana hai to use refresh kar dunga."
- Code dheere haath se type karo, har line par bolo kya likh raha hoon aur kyun. Paste mat karo.
- File > Save se save karo, bolo: "Main rate_limit.py ko File menu se save kar raha hoon."

## 15:00-18:00 Verify karo (terminal)
- Bolo: "Ab main Visual Studio ke terminal me wahi test dobara chala raha hoon."
- Chalao: `pytest -v`
- Har test ka naam padho aur bolo: "Saare 5 test pass hain. Northwind ko ab 1000 milta hai, Acme ka 100 waisa hi hai, doosre customer par asar nahi pada."
- Diff dikhao, bolo kya-kya badla, sirf ek function.

## 18:00-20:00 Summary (epilogue)
- Bolo: "Root cause: tier limit ka Redis cache plan upgrade ke baad refresh nahi hota tha. Fix: registry ko source of truth banaya, stale cache refresh hota hai. Saboot: pehle failing test, ab saare test pass. Ek bacha hua risk: cache ab bhi hai, isliye plan-change par cache invalidation alag se jodna chahiye."
- Bolo: "Task complete hai, dhanyavaad." Phir TaskRecorder band karo.
