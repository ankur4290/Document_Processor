import json
import redis
import os
import re
from collections import Counter
from celery import Celery
from database import SessionLocal
from models import DocRec
from PyPDF2 import PdfReader

celery_app = Celery("worker", broker="redis://localhost:6379/0", backend="redis://localhost:6379/1")
r_client = redis.Redis(host='localhost', port=6379, db=2)

@celery_app.task(bind=True, max_retries=3)
def process_doc(self, job_id: int):
    db = SessionLocal()
    try:
        doc = db.query(DocRec).filter(DocRec.id == job_id).first()
        if not doc: return "no_doc"

        doc.status = "processing"
        db.commit()
        r_client.publish(f"progress_{job_id}", json.dumps({"event": "job_started"}))

        fpath = f"uploads/{doc.id}_{doc.filename}"
        if not os.path.exists(fpath):
            doc.status = "failed"
            doc.summary = "error: file missing"
            db.commit()
            r_client.publish(f"progress_{job_id}", json.dumps({"event": "job_failed"}))
            return "err"
        
        text_data = ""
        try:
            if doc.filename.lower().endswith('.pdf'):
                pdf = PdfReader(fpath)
                for pg in pdf.pages:
                    txt = pg.extract_text()
                    if txt: text_data += txt + " "
            else:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    text_data = f.read()
        except: pass
            
        r_client.publish(f"progress_{job_id}", json.dumps({"event": "parsing_done"}))
        
        raw_low = text_data.lower()
        
        # quick keyword pull
        big_words = re.findall(r'\b[A-Z][a-zA-Z\.\-]{2,}\b', text_data)
        acros = re.findall(r'\b[A-Z]{2,}\b', text_data)
        
        ignore = {"a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by", "cannot", "could", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from", "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "me", "more", "most", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves", "then", "there", "these", "they", "this", "those", "through", "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why", "with", "would", "you", "your", "yours", "yourself", "yourselves", "using", "github", "linkedin", "email", "mobile", "com", "www", "https", "http", "jan", "nov", "dec", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct"}
        
        # filter out bad words
        found_kw = [w.lower() for w in big_words + acros if w.lower() not in ignore and len(w) > 2]
        plain_words = [w for w in re.findall(r'\b[a-z]{4,}\b', raw_low) if w not in ignore]
        
        kw_counts = Counter(found_kw)
        wd_counts = Counter(plain_words)
        
        bests = [k[0].title() for k in kw_counts.most_common(6)]
        if len(bests) < 3:
            bests += [k[0].title() for k in wd_counts.most_common(5)]
        final_kws = list(dict.fromkeys(bests))[:8]

        r_client.publish(f"progress_{job_id}", json.dumps({"event": "extraction_done"}))

        # basic summary sentence grabbing
        cleaned = text_data.replace('\n', ' ').replace('•', '.')
        sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', cleaned) if len(s.strip()) > 30] 
        
        scores = {}
        for idx, s in enumerate(sents):
            pts = 0
            wds = re.findall(r'\b[a-z]{4,}\b', s.lower())
            for w in wds: pts += wd_counts.get(w, 0)
            scores[idx] = pts / (len(wds) + 1)
            
        best_nums = sorted(scores, key=scores.get, reverse=True)[:3]
        best_nums.sort() 
        final_sum = " ".join([sents[x] for x in best_nums])
        if not final_sum.strip(): 
             raw_list = [w for w in text_data.split() if w.strip()]
             final_sum = " ".join(raw_list[:50]) + "..." if len(raw_list) > 50 else text_data

        cat = "General"
        if "invoice" in raw_low or "amount" in raw_low or "tax" in raw_low: cat = "Financial"
        elif "resume" in raw_low or "experience" in raw_low or "education" in raw_low: cat = "Resume"
        elif "report" in raw_low or "analysis" in raw_low: cat = "Report"
            
        doc.title = doc.filename
        doc.category = cat
        doc.summary = final_sum if final_sum.strip() else "failed to parse properly"
        doc.keywords = ", ".join(final_kws)
        doc.status = "completed"
        
        db.commit()
        r_client.publish(f"progress_{job_id}", json.dumps({"event": "job_completed"}))
        
    except Exception as e:
        doc = db.query(DocRec).filter(DocRec.id == job_id).first()
        if doc:
            doc.status = "failed"
            db.commit()
        r_client.publish(f"progress_{job_id}", json.dumps({"event": "job_failed"}))
    finally:
        db.close()
