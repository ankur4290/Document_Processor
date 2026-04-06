import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

export default function Dash() {
    const [items, setItems] = useState<any[]>([]);
    const [q, setQ] = useState('');
    const [statFill, setStatFill] = useState('All');
    const [isUp, setIsUp] = useState(false);

    const pullData = async () => {
        try {
            let u = 'http://localhost:8000/documents/';
            let p = new URLSearchParams();
            if (q) p.append('search', q);
            if (statFill && statFill !== 'All') p.append('status', statFill);
            if (p.toString()) u += `?${p.toString()}`;
            
            const r = await fetch(u);
            const d = await r.json();
            setItems(d);
        } catch (err) {
            console.error('fetch err', err);
        }
    };

    useEffect(() => {
        pullData();
        const t = setInterval(pullData, 3000);
        return () => clearInterval(t);
    }, [q, statFill]);

    const doUpload = async (ev: any) => {
        if (!ev.target.files?.length) return;
        setIsUp(true);
        try {
            let fd = new FormData();
            fd.append('file', ev.target.files[0]);
            await fetch('http://localhost:8000/upload/', { method: 'POST', body: fd });
            pullData();
        } catch (err) {
            alert('upload broke');
        } finally {
            setIsUp(false);
            ev.target.value = '';
        }
    };

    return (
        <div className="container animate-fade-in">
            <header className="app-header">
                <h1 className="app-title">Docs Processor</h1>
                <div style={{ display: 'flex', gap: '10px' }}>
                    <a href="http://localhost:8000/export/csv" download>
                        <button className="btn btn-secondary">Get CSV</button>
                    </a>
                </div>
            </header>

            <div className="glass-panel" style={{ marginBottom: 20 }}>
                <div className="toolbar">
                    <div>
                        <label>Upload New</label>
                        <input type="file" onChange={doUpload} disabled={isUp} />
                    </div>
                    <div className="search-box">
                         <label>Search string</label>
                        <input type="text" className="input-field" placeholder="search..." value={q} onChange={e => setQ(e.target.value)} />
                    </div>
                    <div>
                        <label>Filter state</label>
                        <select className="input-field" value={statFill} onChange={e => setStatFill(e.target.value)}>
                            <option value="All">Anything</option>
                            <option value="Queued">Queued</option>
                            <option value="Processing">Processing</option>
                            <option value="Completed">Done</option>
                            <option value="Failed">Failed</option>
                        </select>
                    </div>
                </div>
            </div>

            <div className="glass-panel">
                <div className="data-table-wrapper">
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Name</th>
                                <th>State</th>
                                <th>Uploaded</th>
                                <th></th>
                            </tr>
                        </thead>
                        <tbody>
                            {items.map(x => (
                                <tr key={x.id}>
                                    <td><span style={{ color: 'var(--text-muted)' }}>{x.id}</span></td>
                                    <td><strong>{x.filename}</strong></td>
                                    <td><span className={`badge ${x.status?.toLowerCase()}`}>{x.status}</span></td>
                                    <td><small>{new Date(x.created_at).toLocaleString()}</small></td>
                                    <td><Link to={`/doc/${x.id}`} className="btn btn-sm">View</Link></td>
                                </tr>
                            ))}
                            {items.length === 0 && (
                                <tr><td colSpan={5} style={{textAlign:'center', padding:40}}>Nothing here yet...</td></tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
