from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, WebSocket
from sqlalchemy.orm import Session
import json, asyncio, os, csv, io
from database import engine, Base, get_db
from models import DocRec
import schemas
from worker import r_client
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.post("/upload/", response_model=schemas.DocResp)
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    raw = await file.read()
    
    new_doc = DocRec(filename=file.filename, content_type=file.content_type, size=len(raw), status="Queued")
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)
    
    os.makedirs("uploads", exist_ok=True)
    with open(f"uploads/{new_doc.id}_{file.filename}", "wb") as f:
        f.write(raw)
            
    from worker import process_document
    process_document.delay(new_doc.id)
    return new_doc

@app.get("/documents/", response_model=list[schemas.DocResp])
def get_all_docs(search: str = None, status: str = None, db: Session = Depends(get_db)):
    q = db.query(DocRec)
    if search:
        q = q.filter(DocRec.filename.ilike(f"%{search}%") | DocRec.title.ilike(f"%{search}%"))
    if status and status != "All":
        q = q.filter(DocRec.status == status)
    return q.order_by(DocRec.created_at.desc()).all()

@app.get("/documents/{did}", response_model=schemas.DocResp)
def get_single_doc(did: int, db: Session = Depends(get_db)):
    d = db.query(DocRec).filter(DocRec.id == did).first()
    if not d: raise HTTPException(404, "nope")
    return d

@app.put("/documents/{did}", response_model=schemas.DocResp)
def edit_doc(did: int, updates: schemas.DocUpdate, db: Session = Depends(get_db)):
    d = db.query(DocRec).filter(DocRec.id == did).first()
    if not d: raise HTTPException(404, "nope")
    for k, v in updates.dict(exclude_unset=True).items():
        setattr(d, k, v)
    db.commit()
    db.refresh(d)
    return d

@app.post("/documents/{did}/retry")
def try_again(did: int, db: Session = Depends(get_db)):
    d = db.query(DocRec).filter(DocRec.id == did).first()
    if not d: raise HTTPException(404, "not found")
    if d.status != "Failed": raise HTTPException(400, "only failed ones")
        
    d.status = "Queued"
    db.commit()
    from worker import process_document
    process_document.delay(did)
    return {"status": "Retrying"}

@app.websocket("/ws/progress/{did}")
async def ws_updates(websocket: WebSocket, did: int):
    await websocket.accept()
    ps = r_client.pubsub()
    ps.subscribe(f"progress_{did}")
    
    try:
        while True:
            msg = ps.get_message(ignore_subscribe_messages=True)
            if msg:
                dt = json.loads(msg['data'].decode('utf-8'))
                await websocket.send_json(dt)
                if dt.get('status') in ['Completed', 'Failed']: break
            await asyncio.sleep(0.5)
    except: pass
    finally:
        ps.unsubscribe()
        await websocket.close()

@app.get("/export/csv")
def dump_csv(db: Session = Depends(get_db)):
    docs = db.query(DocRec).order_by(DocRec.created_at.desc()).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["ID", "File", "Status", "Title", "Cat", "Size"])
    for x in docs:
        w.writerow([x.id, x.filename, x.status, x.title or "", x.category or "", x.size])
    out.seek(0)
    return StreamingResponse(iter([out.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment;filename=export.csv"})

@app.get("/export/json")
def dump_json(db: Session = Depends(get_db)):
    docs = db.query(DocRec).order_by(DocRec.created_at.desc()).all()
    return [schemas.DocResp.from_attributes(x).model_dump() for x in docs]
