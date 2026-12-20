# Recording script — upgraded version (Visual Studio only, 20-25 min)

Target: 20-25 minute, minimum 15. Har step me bolo **kya**, **kahan**, **kyun**.
Har 30 second me jagah dobara batao. 15 second se zyada chup mat raho.
Symptoms se shuru karo — cause pehle mat batao, diagnosis karke dikhao.

## 0:00-3:00 Symptoms (incident folder)
- Visual Studio me incident/incident-report.md kholo.
- Bolo: "Main Visual Studio me hoon, incident folder me incident-report.md khol raha hoon."
- Bolo symptoms only: "Enterprise tenant ko plan upgrade ke baad bhi 300-400 requests per minute par 429 mil raha hai, jabki naya limit 1000 hai. Saath me p95 latency 450-500ms hai, SLA 300ms hai. Do symptoms hain, wajah abhi nahi pata — teen hypotheses hain: shared bucket, window reset bug, ya purana cached limit. Aur latency ke liye synchronous audit shaq hai."
- Bolo constraint: "Ek constraint hai: registry file har request par padhna latency budget tod dega, isliye cache hatana seedha solution nahi hai. Jo bhi design chununga, load check se time karke chununga."

## 3:00-6:00 Baseline (terminal)
- Terminal kholo, bolo kahan ho. Load check chalao, numbers padho: kitne 429, p95 kitna.
- Bolo: "Ye baseline hai. Fix ke baad yahi numbers dobara naapunga, target hai zero false 429 aur p95 300ms ke neeche — target miss bhi ho sakta hai, isiliye measurement zaroori hai."

## 6:00-10:00 Diagnosis (app folder)
- app/customers.json kholo: "Registry me Northwind 1000 hai, upgrade sahi apply hua."
- app/rate_limit.py kholo, _resolve_limit par jao, line by line bolo: cache mila to wahi return, registry check nahi hoti, TTL 24 ghante.
- Bolo: "Shared bucket hypothesis galat hai, count key per-customer hai. Window bhi sahi hai. Asli wajah purana cached limit 100 hai."
- dispatch me _legacy_compliance_check dikhao: "Ye har request par 120ms sota hai — yahi p95 tod raha hai."

## 10:00-15:00 Teen designs time karo (terminal + notes)
- Bolo teen candidates: "Ek, registry har request par padho — sahi limit milega lekin latency badhegi. Do, cache TTL chhota karo — purana limit kuch der chalega, incident dobara hoga. Teen, registry ko source of truth rakho, cache mismatch par refresh karo, aur synchronous audit hatao."
- Har design ka load-check number bolo, jo target miss kare use reject karo wajah ke saath.
- Bolo: "Teesra design dono target pass karta hai, isiliye wahi implement karunga. Ye decision measurement se aaya hai, guess se nahi."

## 15:00-20:00 Implement (rate_limit.py, haath se type)
- _resolve_limit ka fix dheere type karo, har line par kya/kahan/kyun bolo. Paste mat karo.
- _legacy_compliance_check ki call hatao, bolo kyun: audit list Redis me pehle se likhi jaati hai, synchronous sleep sirf latency hai.
- File > Save, bolo: "Main rate_limit.py ko File menu se save kar raha hoon."

## 20:00-23:00 Verify (terminal)
- `pytest -v` chalao, har test ka naam padho: upgraded tenant allowed, doosra customer unchanged, abusive traffic ab bhi limited.
- Load check dobara chalao, baseline se compare karo: 429 zero, p95 target ke neeche.

## 23:00-25:00 Summary (epilogue)
- Bolo: "Root cause do the: stale cached tier limit, aur synchronous audit sleep. Teen designs time karke teesra chuna. Saboot: baseline vs final load check, saare test pass. Bacha risk: plan-change par cache invalidation alag se jodna chahiye."
- Bolo: "Task complete hai, dhanyavaad." Phir TaskRecorder band karo.
