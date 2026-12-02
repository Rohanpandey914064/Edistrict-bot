import asyncio, uuid
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from schema import IncomeData
from extractor import extract
from filler import Job, run_job

load_dotenv()

app = FastAPI(title="E-District Income Certificate Bot")
JOBS: dict[str, Job] = {}
UPLOADS = Path("uploads"); UPLOADS.mkdir(exist_ok=True)


def job(jid: str) -> Job:
    if jid not in JOBS:
        raise HTTPException(404, "Job nahi mila")
    return JOBS[jid]


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/jobs")
async def create_job(aadhaar: UploadFile = File(None), address_proof: UploadFile = File(None),
                     income_proof: UploadFile = File(None), photo: UploadFile = File(None)):
    jid = uuid.uuid4().hex[:8]
    folder = UPLOADS / jid; folder.mkdir()
    docs, to_read = {}, []
    for key, f in dict(aadhaar=aadhaar, address_proof=address_proof,
                       income_proof=income_proof, photo=photo).items():
        if f and f.filename:
            data = await f.read()
            path = folder / f"{key}{Path(f.filename).suffix}"
            path.write_bytes(data)
            docs[key] = str(path)
            if key != "photo":
                to_read.append((f.filename, data))
    if not to_read:
        raise HTTPException(400, "Kam se kam ek document upload karo")
    try:
        extracted = await asyncio.to_thread(extract, to_read)
    except Exception as e:
        raise HTTPException(500, f"Document extraction failed: {e}")
    JOBS[jid] = Job(jid, IncomeData(**extracted), docs)
    return {"job_id": jid, "data": JOBS[jid].data.model_dump()}


@app.put("/jobs/{jid}/data")
def update(jid: str, data: IncomeData):
    job(jid).data = data
    return {"ok": True}


@app.post("/jobs/{jid}/start")
async def start(jid: str, bg: BackgroundTasks):
    bg.add_task(run_job, job(jid))
    return {"ok": True}


class OTP(BaseModel):
    otp: str


@app.post("/jobs/{jid}/otp")  # app/MacroDroid/Tasker yahan OTP POST kar sakta hai
async def otp(jid: str, body: OTP):
    await job(jid).otp_q.put(body.otp.strip())
    return {"ok": True}


@app.get("/jobs/{jid}")
def status(jid: str):
    j = job(jid)
    return {"status": j.status, "msg": j.msg}
