import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';

export default function DocView() {
    const { id } = useParams();
    const nav = useNavigate();
    const [obj, setObj] = useState<any>(null);
    const [editing, setEditing] = useState(false);
    const [draft, setDraft] = useState<any>({});
    const [prog, setProg] = useState(0);

    const loadIt = async () => {
        try {
            const r = await fetch(`http://localhost:8000/documents/${id}`);
            const d = await r.json();
            setObj(d);
            setDraft({
                title: d.title || '',
                category: d.category || '',
                summary: d.summary || '',
                keywords: d.keywords || ''
            });
        } catch {
            nav('/');
        }
    };

    useEffect(() => {
        loadIt();
        
        let wsock: WebSocket;
        if (id) {
            wsock = new WebSocket(`ws://localhost:8000/ws/progress/${id}`);
            wsock.onmessage = (ev) => {
                const parsed = JSON.parse(ev.data);
                
                let p = 0;
                let s = 'processing';
                
                if (parsed.event === 'job_started') p = 10;
                else if (parsed.event === 'parsing_done') p = 50;
                else if (parsed.event === 'extraction_done') p = 80;
                else if (parsed.event === 'job_completed') { p = 100; s = 'completed'; }
                else if (parsed.event === 'job_failed') { p = 0; s = 'failed'; }
                
                setProg(p);
                setObj((old: any) => ({ ...old, status: s }));
                if (['completed', 'failed'].includes(s)) {
                    loadIt(); 
                }
            };
        }
        
        return () => { if (wsock) wsock.close(); };
    }, [id]);

    if (!obj) {
        return <div className="container" style={{paddingTop: 100, color: 'var(--text-muted)'}}>Loading data...</div>;
    }

    const saveChanges = async () => {
        try {
            await fetch(`http://localhost:8000/documents/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(draft)
            });
            setEditing(false);
            loadIt();
        } catch {
            alert('failed to save!');
        }
    };

    const tryAgain = async () => {
        try {
            await fetch(`http://localhost:8000/documents/${id}/retry`, { method: 'POST' });
            loadIt();
        } catch {
            alert('retry err');
        }
    };

    return (
        <div className="container animate-fade-in detail-card">
            <a href="#" className="back-link" onClick={e => { e.preventDefault(); nav('/'); }}>
                &larr; go back
            </a>
            
            <div className="glass-panel">
                <div className="app-header" style={{ marginBottom: 20 }}>
                    <div>
                        <h1 style={{ fontSize: '2rem', marginBottom: 5 }}>{obj.filename}</h1>
                        <span className={`badge ${obj.status?.toLowerCase()}`}>{obj.status}</span>
                    </div>
                     {obj.status === 'Failed' && (
                        <button className="btn btn-secondary" onClick={tryAgain}>Retry Action</button>
                    )}
                </div>
                
                {obj.status === 'Processing' && (
                    <div className="progress-container">
                        <div className="progress-bar" style={{ width: `${prog}%` }}></div>
                    </div>
                )}

                <div style={{ marginTop: 30 }}>
                    <h2 style={{ color: 'var(--text-muted)', fontSize: '1.2rem' }}>Data output</h2>
                    
                    {editing ? (
                        <div className="detail-grid animate-fade-in">
                            <div className="form-group">
                                <label>Title val</label>
                                <input className="input-field" value={draft.title} onChange={e => setDraft({...draft, title: e.target.value})} />
                            </div>
                            <div className="form-group">
                                <label>Cat code</label>
                                <input className="input-field" value={draft.category} onChange={e => setDraft({...draft, category: e.target.value})} />
                            </div>
                            <div className="form-group">
                                <label>Sum block</label>
                                <textarea className="input-field" value={draft.summary} onChange={e => setDraft({...draft, summary: e.target.value})} />
                            </div>
                            <div className="form-group">
                                <label>KWs tag</label>
                                <input className="input-field" value={draft.keywords} onChange={e => setDraft({...draft, keywords: e.target.value})} />
                            </div>
                            <div className="flex-row">
                                <button className="btn" onClick={saveChanges}>Submit edit</button>
                                <button className="btn btn-secondary" onClick={() => setEditing(false)}>Nevermind</button>
                            </div>
                        </div>
                    ) : (
                        <div className="detail-grid animate-fade-in">
                            <div className="detail-item">
                                <strong>File title</strong>
                                {obj.title || <span style={{color: '#666'}}>none</span>}
                            </div>
                            <div className="detail-item">
                                <strong>Document category</strong>
                                {obj.category || <span style={{color: '#666'}}>none</span>}
                            </div>
                            <div className="detail-item">
                                <strong>Parsed summary</strong>
                                {obj.summary || <span style={{color: '#666'}}>no sum</span>}
                            </div>
                            <div className="detail-item">
                                <strong>Found KWs</strong>
                                {obj.keywords || <span style={{color: '#666'}}>none</span>}
                            </div>
                            <div style={{ marginTop: 10 }}>
                                <button className="btn" onClick={() => setEditing(true)}>Tweak values</button>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
