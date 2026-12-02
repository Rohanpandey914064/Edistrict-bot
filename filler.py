import asyncio
import json
import os
from pathlib import Path
from playwright.async_api import async_playwright
from schema import IncomeData

CONFIG_PATH = Path("config/income_certificate.json")


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


class Job:
    def __init__(self, jid: str, data: IncomeData, docs: dict):
        self.id, self.data, self.docs = jid, data, docs
        self.status, self.msg = "REVIEW", "Data check karo"
        self.otp_q: asyncio.Queue = asyncio.Queue()

    def set(self, status: str, msg: str = ""):
        self.status, self.msg = status, msg


async def _select_option(loc, value: str):
    """Try exact label, exact value, then case-insensitive label match."""
    try:
        await loc.select_option(label=value)
        return
    except Exception:
        pass
    try:
        await loc.select_option(value=value)
        return
    except Exception:
        pass
    options = await loc.locator("option").all()
    target = value.strip().lower()
    for opt in options:
        text = (await opt.inner_text()).strip().lower()
        if text == target or target in text:
            val = await opt.get_attribute("value")
            if val is not None:
                await loc.select_option(value=val)
                return
    raise ValueError(f"Dropdown option '{value}' nahi mila")


async def put(page, f: dict, value: str):
    if not value:
        return
    t = f.get("type", "text")
    if t == "radio":  # selector me {v} placeholder
        loc = page.locator(f["selector"].format(v=value))
        await loc.wait_for(state="visible", timeout=10_000)
        await loc.check()
    elif t == "checkbox":
        loc = page.locator(f["selector"])
        await loc.wait_for(state="visible", timeout=10_000)
        if str(value).strip().lower() in ("1", "true", "yes", "ha", "haan"):
            await loc.check()
    elif t == "select":
        loc = page.locator(f["selector"])
        await loc.wait_for(state="visible", timeout=10_000)
        await _select_option(loc, value)
    else:
        loc = page.locator(f["selector"])
        await loc.wait_for(state="visible", timeout=10_000)
        await loc.fill(value)

    if f.get("wait_ms"):
        await page.wait_for_timeout(int(f["wait_ms"]))


async def run_job(job: Job):
    cfg = load_config()
    L, F = cfg["login"], cfg["form"]
    try:
        if "YOUR-STATE-EDISTRICT-PORTAL" in L["url"] or "YOUR-STATE-EDISTRICT-PORTAL" in F["url"]:
            raise ValueError(
                "config/income_certificate.json me abhi placeholder URL hai. "
                "Apne state ke e-District portal ka asli URL aur selectors dalo."
            )

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # operator ko dikhna chahiye (captcha)
            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(L["url"], wait_until="domcontentloaded")
            user = os.getenv("EDISTRICT_USER", "")
            passwd = os.getenv("EDISTRICT_PASS", "")
            if user and L.get("username"):
                await page.fill(L["username"], user)
            if passwd and L.get("password"):
                await page.fill(L["password"], passwd)

            if L.get("otp"):
                job.set("CAPTCHA", "Browser me captcha dalo aur login/Send OTP dabao")
                await page.wait_for_selector(L["otp"], timeout=300_000)

                job.set("OTP", "OTP ka wait... app me OTP dalo")
                otp = await asyncio.wait_for(job.otp_q.get(), timeout=300)
                await page.fill(L["otp"], otp)
                if L.get("otp_submit"):
                    await page.click(L["otp_submit"])
            else:
                job.set("CAPTCHA", "Browser me captcha dalo aur Login dabao")

            await page.wait_for_selector(L["logged_in_marker"], timeout=300_000)

            job.set("FILLING", "Form bhar raha hu...")
            await page.goto(F["url"], wait_until="domcontentloaded")
            for sel in F.get("pre_clicks", []):
                await page.locator(sel).wait_for(state="visible", timeout=10_000)
                await page.click(sel)

            d = job.data.model_dump()
            for f in F["fields"]:
                await put(page, f, d.get(f["key"], ""))

            for u in F["uploads"]:
                doc_path = job.docs.get(u["doc"])
                if doc_path and Path(doc_path).exists():
                    await page.locator(u["selector"]).wait_for(state="attached", timeout=10_000)
                    await page.set_input_files(u["selector"], doc_path)

            job.set("READY", "Form bhar gaya. Browser me check karo, captcha dalo aur khud Submit karo.")
            await page.wait_for_event("close", timeout=0)
            job.set("DONE", "Browser band hua")
    except Exception as e:
        job.set("ERROR", str(e))
