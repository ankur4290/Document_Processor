import os
from sqlalchemy.orm import Session
from models import Document
from schemas import DocumentUpdate

def create_doc_record(db: Session, filename: str, content_type: str, size: int, content: bytes = None):
    doc = Document(filename=filename, content_type=content_type, size=size, status="Queued")
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    if content:
        os.makedirs("uploads", exist_ok=True)
        file_path = f"uploads/{doc.id}_{filename}"
        with open(file_path, "wb") as f:
            f.write(content)
            
    # Trigger celery task
    from worker import process_document
    process_document.delay(doc.id)
    
    return doc

def get_docs(db: Session, search: str = None, status: str = None):
    query = db.query(Document)
    if search:
        query = query.filter(Document.filename.ilike(f"%{search}%") | Document.title.ilike(f"%{search}%"))
    if status and status != "All":
        query = query.filter(Document.status == status)
    return query.order_by(Document.created_at.desc()).all()

def update_doc(db: Session, doc_id: int, updates: DocumentUpdate):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        return None
    
    for key, value in updates.dict(exclude_unset=True).items():
        setattr(doc, key, value)
    
    db.commit()
    db.refresh(doc)
    return doc
