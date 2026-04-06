from sqlalchemy import Column, Integer, String, Text, DateTime
import datetime
from database import Base

class DocRec(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    filename = Column(String)
    content_type = Column(String)
    size = Column(Integer)
    status = Column(String, default="Queued") 
    
    title = Column(String)
    category = Column(String)
    summary = Column(Text)
    keywords = Column(String)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
