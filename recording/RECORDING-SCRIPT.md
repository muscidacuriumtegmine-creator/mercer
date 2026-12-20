# Recording script — upgraded version (Visual Studio only, 30-35 min)

Target: 30-35 minute, minimum 15 se bohot upar, 59:59 ke andar.
Har step me bolo **kya** kar raha hoon, **kahan** kar raha hoon, **kyun** kar raha hoon.
Har 30 second me jagah dobara batao. 15 second se zyada chup mat raho.
Jaldi mat karo — har file khol kar 2-3 minute usi par bolo, har line samjhao.
Symptoms se shuru karo — cause pehle mat batao, diagnosis karke dikhao.

## 0:00-4:00 Symptoms (incident folder)
- Visual Studio me incident folder kholo, incident-report.md kholo.
- Bolo: "Main Visual Studio me hoon, incident folder ke andar incident-report.md file khol raha hoon. Ye file main isliye khol raha hoon taaki pehle symptoms samajh lun, code baad me dekhunga."
- Bolo symptoms only: "Enterprise tenant Northwind ka plan Growth se Enterprise ho gaya, limit 100 se 1000 requests per minute. Lekin upgrade ke baad bhi unhe 300-400 requests per minute par 429 mil raha hai. Saath me p95 latency 450-500 millisecond hai, jabki SLA 300 millisecond hai."
- Bolo: "Do symptoms hain, wajah abhi nahi pata. Teen hypotheses hain: ek, saare customers ek hi bucket share kar rahe hain; do, window reset ka bug hai; teen, kahin purana cached limit chal raha hai. Latency ke liye synchronous audit par shaq hai."
- Report ki table dheere padho: purana plan, naya plan, usage, kab shuru hua, kitne 429.
- Bolo constraint: "Ek constraint hai: registry file har request par padhna latency budget tod dega, isliye cache hatana seedha solution nahi hai. Jo bhi design chununga, load check se time karke chununga, guess se nahi."

## 4:00-7:00 Repo samjho (app folder)
- app folder kholo, ek-ek file ka naam bolo aur kyun hai.
- customers.json kholo: "Ab main app folder me customers.json khol raha hoon. Yahan Northwind ka limit 1000 saaf dikh raha hai, Acme ka 100. Matlab registry me upgrade sahi apply hua hai, galti kahin aur hai."
- main.py kholo: "Ab main app folder me main.py khol raha hoon. Ye service kya karti hai, /v1/data endpoint, X-API-Key header kaise aata hai, middleware kahan judta hai — ye sab main isliye dekh raha hoon taaki request ka pura rasta samajh aaye."

## 7:00-11:00 Baseline (terminal)
- Terminal kholo, bolo: "Ab main Visual Studio ke neeche wale terminal me hoon. Main yahan load check chala raha hoon taaki fix se pehle ke numbers mil jayen."
- Load check chalao, numbers dheere padho: kitne requests, kitne 429, p95 kitna.
- Bolo: "Ye baseline hai. Fix ke baad yahi numbers dobara naapunga. Target hai zero false 429 aur p95 300 millisecond ke neeche. Target miss bhi ho sakta hai, isiliye measurement zaroori hai, sirf code padhna kaafi nahi."
- Baseline numbers ek jagah note karo aur bolo kahan note kiye.

## 11:00-17:00 Diagnosis (app/rate_limit.py)
- rate_limit.py kholo: "Ab main app folder me rate_limit.py khol raha hoon, kyunki rate limit ka saara logic yahi hai."
- Upar ke constants line by line samjhao: cache key, count key, audit key, TTL 24 ghante — har ek par bolo ye kya hai aur kyun hai.
- _resolve_limit function par jao: "Ab main rate_limit.py me _resolve_limit function me hoon. Pehle cache padha jata hai, value mili to wahi return ho jati hai, registry kabhi check nahi hoti. TTL 24 ghante hai, isliye purana 100 din bhar chalta raha."
- Hypotheses ek-ek karke kaato: "Shared bucket hypothesis galat hai, kyunki count key per-customer hai, yahan dikh raha hai. Window reset bhi sahi hai, minute wali key ban rahi hai. Bachi teesri hypothesis — purana cached limit. Yahi wajah hai."
- dispatch function dikhao: count badhana, 429 response, Retry-After header — har line bolo kahan ho aur kyun.
- _legacy_compliance_check dikhao: "Ab main rate_limit.py me _legacy_compliance_check function me hoon. Ye har request par 120 millisecond sota hai. Yahi p95 latency tod raha hai, kyunki har request bina wajah rukti hai."

## 17:00-23:00 Teen designs time karo (terminal + notes)
- Bolo: "Ab main Visual Studio ke terminal me hoon, aur teen candidate designs ko ek-ek karke time karunga."
- Design ek: "Pehla design, registry har request par padho. Sahi limit hamesha milega, lekin har request par file padhna latency badha dega. Load check ka number ye hai, p95 target se upar hai, isliye ye design reject hai."
- Design do: "Doosra design, cache ka TTL chhota kar do. Purana limit kuch der chalega, matlab plan upgrade ke baad incident dobara hoga, bas chhota. Ye bhi reject hai, kyunki false 429 zero nahi hota."
- Design teen: "Teesra design, registry ko source of truth rakho, cache mismatch par refresh karo, aur synchronous audit hatao kyunki audit entry Redis me pehle se likhi jaati hai. Iska load check dono target pass karta hai — zero false 429, p95 300 ke neeche."
- Bolo: "Teesra design main isliye chun raha hoon kyunki measurement ne use jeetaya hai, guess se nahi. Yehi main decision hai is task ka."

## 23:00-29:00 Implement (rate_limit.py, haath se type)
- Bolo: "Ab main rate_limit.py me _resolve_limit function me wapas hoon, aur fix haath se type kar raha hoon. Paste nahi karunga taaki har line samajh kar likhun."
- Code dheere type karo, har line par bolo: "Ye line registry se sahi limit leti hai, kyunki registry source of truth hai." "Ye line cache se compare karti hai." "Mismatch hai to cache refresh hota hai, taaki agli request sahi limit dekhe."
- _legacy_compliance_check ki call hatao: "Ab main dispatch function me hoon, yahan se synchronous audit ki call hata raha hoon, kyunki audit entry Redis me pehle se likhi jaati hai aur 120 millisecond ki neend sirf latency hai."
- File > Save: "Main rate_limit.py ko File menu se save kar raha hoon."
- Diff dikhao, bolo kya-kya badla aur kyun, sirf yehi do jagah.
- Ab tests folder me nayi file test_tier_upgrade.py banao: "Ab main tests folder me hoon, aur ek nayi test file test_tier_upgrade.py haath se likh raha hoon, taaki ye bug dobara aaye to test pakad le."
- Test ki har line type karo aur bolo kyun: fake Redis kyun, stale 100 kyun daala, registry 1000 kyun, pehla assert kya prove karta hai, cache refresh wala assert kyun, Acme wala doosra test kyun.
- File > Save: "Main test_tier_upgrade.py ko File menu se save kar raha hoon."

## 29:00-33:00 Verify (terminal)
- Bolo: "Ab main Visual Studio ke terminal me hoon, aur poora test suite chala raha hoon."
- `pytest -v` chalao, har test ka naam padho aur bolo wo kya prove karta hai: upgraded tenant allowed hai, doosra customer unchanged hai, abusive traffic ab bhi limited hai.
- Load check dobara chalao: "Ab main wahi load check dobara chala raha hoon jo baseline me chalaya tha, taaki numbers compare ho saken."
- Baseline se compare karo: pehle itne 429 the, ab zero; pehle p95 itna tha, ab target ke neeche.

## 33:00-35:00 Summary (epilogue)
- Bolo: "Root cause do the: ek, stale cached tier limit jo plan upgrade ke baad refresh nahi hota tha; do, synchronous audit sleep jo har request ko 120 millisecond rokta tha."
- Bolo: "Teen designs time karke teesra chuna, kyunki wahi dono target pass karta tha. Saboot hai baseline banam final load check, aur saare test pass."
- Bolo: "Ek bacha hua risk hai: plan-change par cache invalidation alag se jodna chahiye, taaki cache kabhi purana rahe hi na."
- Bolo: "Task complete hai, dhanyavaad." Phir TaskRecorder band karo.
