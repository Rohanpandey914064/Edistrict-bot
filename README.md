# E-District Income Certificate Bot (MVP)

## Setup
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # aur .env me GEMINI_API_KEY, EDISTRICT_USER, EDISTRICT_PASS dalo
uvicorn main:app       # Windows pe --reload mat lagana (Playwright issue)

Browser me http://localhost:8000 kholo.

## Flow
1. Documents upload -> Gemini (`gemini-2.5-flash`) data nikalta hai
2. Review/edit screen
3. "Form bharo" -> Chromium khulta hai, login fields bharta hai
4. Operator browser me captcha dalta hai
5. OTP app ke box me dalo (ya phone se POST /jobs/{id}/otp)
6. Bot form bharta hai + documents upload karta hai
7. Operator check karke khud Submit karta hai

## Pehle ye karo
config/income_certificate.json me sab selectors/URLs apne state ke e-district portal
se F12 -> Inspect karke badlo. Bina iske fill nahi hoga.

## Auto-OTP from SMS
Operator ke Android pe MacroDroid/Tasker me rule: SMS aaye -> HTTP POST
http://<pc-ip>:8000/jobs/<id>/otp  body {"otp":"123456"}

## Next
- Image compress (portal size limit), 2) Aadhaar encrypt + auto-delete, 3) acknowledgment no. save, 4) baaki certificates (naya config file)
