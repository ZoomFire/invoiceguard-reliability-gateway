# 06 — Provider integration, HTTPX, and uncertainty (Phase 4)

> **Hinglish walkthrough:** InvoiceGuard ka local invoice database provider se alag hai. `POST /invoices` sirf hamara invoice banata hai. Provider ko bhejna alag, explicit operation hai. Is boundary se normal create ya uska idempotent replay galti se external side effect nahi chalata.

## 1. HTTP request ka safar

Client request `X-Request-ID` bhej sakta hai. Middleware valid UUID ko correlation ID ke roop mein use karta hai, warna naya UUID banata hai. Ye ID response ke `X-Request-ID`, provider ke `X-Correlation-ID`, aur stored submission record mein jaati hai. Is se support logs ko same flow dhoondhne mein madad milti hai. Correlation ID secret ya authentication credential nahi hai.

`MockMarminProvider` adapter `httpx.Client` ke pooled connection se independent mock service ko POST karta hai. Pool reuse ka matlab har request par TCP connection dobara banane ki zaroorat nahi; timeout ka matlab call kitni der wait kare; redirect band rakhne se configured loopback destination kisi redirect ke zariye doosri jagah nahi jaata. Base URL configuration se aata hai aur client factory sirf loopback HTTP allow karti hai. User invoice data se URL construct nahi hota—ye SSRF risk kam karta hai.

Mock service apne alag process aur SQLite file mein commit karti hai. InvoiceGuard ka PostgreSQL transaction us service ko cover nahi karta. Isliye do databases ke beech atomic commit/exactly-once ka dawa mumkin nahi. Mock ka stable external reference uske apne duplicate POST ko same provider record par le aata hai.

## 2. Timeout ka matlab “fail” hamesha nahi hota

Before-accept timeout mein provider ne request process nahi ki; lekin client ko sirf timeout dikhta hai. After-accept timeout mein provider record commit kar chuka hota hai par response der se aata hai. Dono mein client ko network se ye pata nahi chalta ki provider ne accept kiya ya nahi. Isliye submission row provider call se pehle PostgreSQL mein commit hoti hai. Timeout ya malformed response par status `uncertain` hota hai. API caller status endpoint se external reference ke zariye check karta hai. Is phase mein automatic POST retry nahi hoti.

Invoice create Idempotency-Key aur provider idempotency do alag guarantees hain. Pehli guarantee sirf InvoiceGuard ke create operation ko cover karti hai. Provider ka stable external reference/mock dedup provider boundary par kaam karta hai. Real provider ki documented dedup behavior verify kiye bina wahi guarantee assume nahi karni chahiye.

## 3. Adapter aur SOLID

`EInvoiceProvider` ek Python `Protocol` port hai: service sirf submit/status operations jaanta hai. `MockMarminProvider` HTTP implementation adapter hai. Service kisi HTTP library, URL, ya provider JSON schema par depend nahi karta. Ye Dependency Inversion ka seedha example hai. Single Responsibility yahan dikh rahi hai: route HTTP, service use case, repository PostgreSQL, adapter provider protocol, mock service simulator.

Normalized result statuses: `pending`, `accepted`, `rejected`, `validation_failed`, aur `uncertain`. Provider ka raw error body user ko/log ko copy nahi hota; status code, safe error code, controlled message aur `Retry-After` integer record hote hain. 429 ka `Retry-After` batata hai kitni der baad retry ki salah hai, lekin sirf header dekh kar is phase mein retry ki nahi jaati.

## 4. Marmin facts aur model gap

Official public docs Businesses API Integration surface ko alag Partners/SFTP surfaces se distinguish karti hain. Access ke liye Marmin provisioning aur API Integration flag chahiye. Token backend se HMAC-SHA256 signature ke saath liya jaata hai, phir short-lived JWT Bearer ke roop mein use hota hai. Sales invoice endpoint UBL 2.1/PINT AE ke UAE-specific fields maangta hai. Hamara current MVP sirf parties ke naam/optional tax ID/email, currency/date, line item amounts aur totals rakhta hai. Ye Marmin-compliant payload banane ke liye paryapt nahi. Research ke direct links aur decisions: [docs/MARMIN_INTEGRATION_RESEARCH.md](../docs/MARMIN_INTEGRATION_RESEARCH.md).

Isliye code ek generic demo adapter aur local mock dikhata hai; ye live Marmin adapter nahi hai. Secret values kabhi source code, query strings, logs ya mock request fixture mein nahi daalne chahiye. Real integration se pehle account, feature flag, sandbox credentials, target API version aur complete regulatory data mapping confirm honi chahiye.

## 5. Local exercise

Ek terminal mein mock start karo:

```powershell
python -m uvicorn mock_provider.main:app --host 127.0.0.1 --port 8010
```

Doosre terminal mein `PROVIDER_MODE=mock` set karke InvoiceGuard chalao. Ek invoice create karo, `POST /api/v1/invoices/{id}/provider-submissions` call karo, phir `GET /api/v1/provider-submissions/{submission_id}`. `X-Mock-Scenario: after_accept_timeout` se pehla POST 504/uncertain dega; status GET accepted result dhoondhega. Same invoice create key replay karne par provider mock ka call count nahi badhna chahiye.

Scenario list `docs/API.md` mein hai. Local development mock loopback par run hota hai aur `.local/mock-provider.sqlite3` mein state rakhta hai; prepared portfolio topology mein provider private service hostname use hota hai. Dono mock-only hain; Marmin compatibility prove nahi hoti.

## 6. Interview questions with short answers

1. **Why use an adapter?** Provider-specific HTTP/JSON badlav ko boundary par isolate karne ke liye.
2. **What is a port?** Application ka provider-neutral interface/contract.
3. **Why a Protocol?** Structural typing; adapter ko base class inherit karna zaroori nahi.
4. **Dependency inversion yahan kaise hai?** Service `EInvoiceProvider` par depend karti hai, concrete HTTP implementation par nahi.
5. **HTTPX client reuse kyun?** Connection pooling aur shared timeout/TLS/redirect policy ke liye.
6. **Timeout aur cancellation kya batate hain?** Client wait rok sakta hai; remote server kaam rok chuka hai, ye guarantee nahi.
7. **After-accept timeout ambiguous kyun?** Provider commit ho gaya ho sakta hai, response client tak nahi pahuncha.
8. **Uncertain state kyun?** Unknown outcome ko jhootha success/failure na bana kar recovery decision tak preserve karta hai.
9. **Why persist before network call?** Process crash ke baad bhi humein pata rahe ki external side effect shuru hua tha.
10. **Exactly-once HTTP POST kyun mushkil hai?** Network response lost ho sakta hai; caller aur provider ki commit boundary shared nahi.
11. **Idempotency key aur external reference mein farq?** Pehla InvoiceGuard request ko dedupe karta hai; doosra provider operation ko dedupe/status se correlate karta hai.
12. **Stable external reference ka fayda?** Status lookup aur provider-side dedup ko same logical invoice se jodta hai.
13. **Why no automatic retry on POST?** Timeout ke baad acceptance unknown; blind retry duplicate side effect kar sakta hai.
14. **429 ka Retry-After kya hai?** Server ke retry delay ka hint; ise preserve/respect karna hota hai.
15. **Why not retry 503 automatically here?** Ye demo deliberately policy/queue nahi banata; acceptance semantics aur recovery Phase 5 ka design hai.
16. **Correlation ID kya karta hai?** Request, provider call, response aur logs ko ek trace mein jodta hai.
17. **Correlation ID secret hai?** Nahi, ise auth credential ke roop mein use nahi karte.
18. **SSRF risk kya hai?** Attacker controlled URL se server ko internal/metadata endpoints par request karwana.
19. **Loopback allowlist ka role?** Mock configuration ko local process tak simit karna; payload se destination nahi chunna.
20. **Why disable redirects?** Mock ke configured destination ko redirect ke through badalne se rokne ke liye.
21. **Why separate mock SQLite?** Provider-side durable state ko InvoiceGuard ke PostgreSQL transaction se independent dikhane ke liye.
22. **Why no real Marmin request yet?** MVP data model required UAE/Peppol fields nahi rakhta, aur account/credentials provision nahi hue.
23. **JWT aur HMAC ka role?** Client Secret se backend fresh HMAC banata; token endpoint short-lived JWT deta; baad ke calls Bearer token lete.
24. **SOLID ke SRP ka example?** Route request parse kare, service orchestration, repository persistence, adapter HTTP details.
25. **Next safe evolution kya hai?** Compliant invoice model aur real provider contract mapping review, phir durable job/outbox/reconciliation design—directly request handler retries add karna nahi.

Understanding checkpoint abhi pending hai. Is lesson ka quiz alag-alag ek sawaal karke hoga; koi mastery claim nahi ki gayi.
