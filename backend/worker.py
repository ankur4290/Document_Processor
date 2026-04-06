import time
import json
import redis
import os
import re
from collections import Counter
from celery import Celery
from database import SessionLocal
from models import DocRec
from PyPDF2 import PdfReader

celery_app = Celery(
    "worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1"
)

r_client = redis.Redis(host='localhost', port=6379, db=2)

@celery_app.task(bind=True, max_retries=3)
def process_document(self, doc_id: int):
    session = SessionLocal()
    try:
        curr_doc = session.query(DocRec).filter(DocRec.id == doc_id).first()
        if not curr_doc: return "not found"

        fpath = f"uploads/{curr_doc.id}_{curr_doc.filename}"
        if not os.path.exists(fpath):
            curr_doc.status = "Failed"
            curr_doc.summary = "error: file not written to disk"
            session.commit()
            r_client.publish(f"progress_{doc_id}", json.dumps({"status": "Failed", "progress": 0}))
            return "no file"

        curr_doc.status = "Processing"
        session.commit()
        r_client.publish(f"progress_{doc_id}", json.dumps({"status": "Processing", "progress": 10}))
        
        doc_text = ""
        try:
            if curr_doc.filename.lower().endswith('.pdf'):
                pdf = PdfReader(fpath)
                for pg in pdf.pages:
                    txt = pg.extract_text()
                    if txt: doc_text += txt + "\n"
            else:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    doc_text = f.read()
        except Exception as e:
            doc_text = f"err reading: {e}"
            
        r_client.publish(f"progress_{doc_id}", json.dumps({"status": "Processing", "progress": 60}))
        
        txt_low = doc_text.lower()
        
        # grab some keywords
        big_words = re.findall(r'\b[A-Z][a-zA-Z\.\-]{2,}\b', doc_text)
        short_acros = re.findall(r'\b[A-Z]{2,}\b', doc_text)
        
        ignore = {
            "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", 
            "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", 
            "by", "cannot", "could", "did", "do", "does", "doing", "down", "during", "each", "few", "for", 
            "from", "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", 
            "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "me", 
            "more", "most", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", 
            "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "she", "should", 
            "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves", "then", 
            "there", "these", "they", "this", "those", "through", "to", "too", "under", "until", "up", 
            "very", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why", 
            "with", "would", "you", "your", "yours", "yourself", "yourselves", "using", "github", 
            "linkedin", "email", "mobile", "com", "www", "https", "http", "ankur", "yadav", "jan", "nov",
            "dec", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct"
        }
        
        found_kw = [w.lower() for w in big_words + short_acros]
        good_kws = [w for w in found_kw if w not in ignore and len(w) > 2]
        
        plain_words = re.findall(r'\b[a-z]{4,}\b', txt_low)
        clean_plain = [w for w in plain_words if w not in ignore]
        
        word_counts = Counter(clean_plain)
        kw_counts = Counter(good_kws)
        
        bests = [k[0].title() for k in kw_counts.most_common(6)]
        if len(bests) < 3:
            bests += [k[0].title() for k in word_counts.most_common(5)]
            
        final_kws = list(dict.fromkeys(bests))[:8]

        # try to build a summary
        cleaned = doc_text.replace('\n', ' ').replace('•', '.')
        sents = re.split(r'(?<=[.!?])\s+', cleaned)
        sents = [s.strip() for s in sents if len(s.strip()) > 30] 
        
        scores = {}
        for num, s in enumerate(sents):
            pts = 0
            wds = re.findall(r'\b[a-z]{4,}\b', s.lower())
            for w in wds:
                pts += word_counts.get(w, 0)
            scores[num] = pts / (len(wds) + 1)
            
        best_nums = sorted(scores, key=scores.get, reverse=True)[:3]
        best_nums.sort() 
        
        final_sum = " ".join([sents[x] for x in best_nums])
        if not final_sum.strip(): # fallback
             raw_words = [w for w in doc_text.split() if w.strip()]
             final_sum = " ".join(raw_words[:50]) + "..." if len(raw_words) > 50 else doc_text

        # figure out category
        cat = "General Document"
        if "invoice" in txt_low or "total" in txt_low or "tax" in txt_low:
            cat = "Financial / Invoice"
        elif "resume" in txt_low or "experience" in txt_low or "education" in txt_low or "internship" in txt_low:
            cat = "Resume / CV"
        elif "report" in txt_low or "analysis" in txt_low:
            cat = "Report"
            
        curr_doc.title = curr_doc.filename
        curr_doc.category = cat
        curr_doc.summary = final_sum if final_sum.strip() else "Couldn't extract text properly"
        curr_doc.keywords = ", ".join(final_kws)
        curr_doc.status = "Completed"
        
        session.commit()
        r_client.publish(f"progress_{doc_id}", json.dumps({"status": "Completed", "progress": 100}))
        
    except Exception as e:
        curr_doc = session.query(DocRec).filter(DocRec.id == doc_id).first()
        if curr_doc:
            curr_doc.status = "Failed"
            session.commit()
        r_client.publish(f"progress_{doc_id}", json.dumps({"status": "Failed", "progress": 0}))
        raise self.retry(exc=e, countdown=5)
    finally:
        session.close()
