import { useEffect, useState } from 'react'
import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
import { BarChart, Bar, PieChart, Pie, Cell, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts'

const API='http://localhost:8000'
const nav=[
 ['Dashboard','/','◫'],['Flood Prediction','/prediction','⌁'],['Live Risk Map','/map','◎'],
 ['Citizen Reports','/reports','＋'],['Report Verification','/verification','✓'],['What-If Simulation','/simulation','◉'],
 ['Impact Chain','/impact','↯'],['Alerts & Response','/alerts','◈'],['Locality Learning','/learning','◌'],['Settings','/settings','⚙']
]
const colors={Low:'#22c55e',Moderate:'#eab308',High:'#f97316',Critical:'#ef4444'}
async function api(path,options={}){const r=await fetch(API+path,options);if(!r.ok){let d='Request failed';try{d=(await r.json()).detail||d}catch{}throw new Error(d)}return r.json()}
function useLocalities(){const [v,setV]=useState([]),[e,setE]=useState('');useEffect(()=>{api('/api/localities').then(setV).catch(x=>setE(x.message))},[]);return[v,e]}
function Card({title,children,className='',action}){return <section className={`card ${className}`}><div className="card-head"><h2>{title}</h2>{action}</div>{children}</section>}
function ErrorBox({error}){return error?<div className="error">⚠ {error}</div>:null}
function Loading(){return <div className="loading"><span></span> Loading application data...</div>}

export default function App(){
 const [compact,setCompact]=useState(false),loc=useLocation()
 const title=nav.find(n=>n[1]==loc.pathname)?.[0]||'FLOODGUARD AI'
 return <div className={`app ${compact?'compact':''}`}>
  <aside><div className="brand"><div className="brand-mark">FG</div>{!compact&&<div><b>FLOODGUARD</b><small>AI RESPONSE</small></div>}</div>
   <nav>{nav.map(([label,path,icon])=><NavLink key={path} to={path} title={label}><span>{icon}</span>{!compact&&label}</NavLink>)}</nav>
   <button className="collapse" onClick={()=>setCompact(!compact)}>{compact?'›':'‹'}</button>
  </aside>
  <main><header><div><p>SMART CITY / MUMBAI</p><h1>{title}</h1></div><div className="live"><i></i> DEMO LIVE</div></header>
   <Routes>
    <Route path="/" element={<Dashboard/>}/><Route path="/prediction" element={<Prediction/>}/><Route path="/map" element={<RiskMap/>}/>
    <Route path="/reports" element={<CitizenReports/>}/><Route path="/verification" element={<Verification/>}/><Route path="/simulation" element={<Simulation/>}/>
    <Route path="/impact" element={<Impact/>}/><Route path="/alerts" element={<Alerts/>}/><Route path="/learning" element={<Learning/>}/><Route path="/settings" element={<Settings/>}/>
   </Routes>
  </main>
 </div>
}

function Dashboard(){
 const [d,setD]=useState(null),[locs,setLocs]=useState([]),[error,setError]=useState('')
 useEffect(()=>{api('/api/dashboard').then(setD).catch(x=>setError(x.message));api('/api/localities').then(setLocs).catch(()=>{})},[])
 if(error)return <ErrorBox error={error}/>;if(!d)return <Loading/>
 const pie=Object.entries(d.risk_counts).map(([name,value])=>({name,value}))
 const metrics=[['Monitored',d.monitored_localities,'cyan'],['Low',d.risk_counts.Low,'green'],['Moderate',d.risk_counts.Moderate,'yellow'],['High',d.risk_counts.High,'orange'],['Critical',d.risk_counts.Critical,'red'],['Active alerts',d.active_alerts,'pink'],['Citizen reports',d.total_reports,'cyan'],['Pending',d.pending_verification,'yellow']]
 return <>
  <div className="metric-grid">{metrics.map(([l,v,c])=><div className="metric" key={l}><i className={c}></i><div><small>{l}</small><strong>{v}</strong></div></div>)}</div>
  <div className="dashboard-grid">
   <Card title="Flood risk distribution" className="pie-card"><div className="chart"><ResponsiveContainer><PieChart><Pie data={pie} dataKey="value" innerRadius={55} outerRadius={82} paddingAngle={3}>{pie.map(x=><Cell key={x.name} fill={colors[x.name]}/>)}</Pie><Tooltip/><Legend/></PieChart></ResponsiveContainer></div></Card>
   <Card title="Locality risk comparison" className="bar-card"><div className="chart"><ResponsiveContainer><BarChart data={locs}><CartesianGrid strokeDasharray="3 3" stroke="#202836"/><XAxis dataKey="name" tick={{fill:'#8d98a8',fontSize:10}}/><YAxis tick={{fill:'#8d98a8'}}/><Tooltip/><Bar dataKey="risk_score" radius={[5,5,0,0]}>{locs.map(l=><Cell key={l.name} fill={colors[l.risk_category]}/>)}</Bar></BarChart></ResponsiveContainer></div></Card>
   <Card title="Highest-risk locality" className="highlight-card"><div className="highest"><div><small>CURRENT SAMPLE STATUS</small><h3>{d.highest_risk?.name}</h3><span className="badge critical">{d.highest_risk?.risk_category}</span></div><div className="score-ring"><strong>{d.highest_risk?.risk_score}</strong><small>/100</small></div></div></Card>
   <Card title="Recent citizen reports"><Table headers={['ID','Locality','Severity','Status']} rows={d.recent_reports.map(r=>[r.id,r.locality,r.severity,r.status])}/></Card>
   <Card title="Recent alerts"><div className="alert-list">{d.recent_alerts.map((a,i)=><div className="alert-row" key={i}><b>{a.locality}</b><p>{a.message}</p><em className={a.category.toLowerCase()}>{a.category}</em></div>)}</div></Card>
  </div>
 </>
}
function Table({headers,rows}){return <div className="table-wrap"><table><thead><tr>{headers.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((c,j)=><td key={j}>{j==3?<span className={`badge ${String(c).toLowerCase()}`}>{c}</span>:c}</td>)}</tr>)}</tbody></table></div>}

function Prediction(){
 const [locs,error]=useLocalities(),[name,setName]=useState('Kurla'),[form,setForm]=useState(null),[result,setResult]=useState(null),[busy,setBusy]=useState(false)
 useEffect(()=>{const l=locs.find(x=>x.name==name);if(l)setForm({locality:l.name,rainfall_mm:l.rainfall_mm,rainfall_3hr_mm:l.rainfall_3hr_mm,rainfall_24hr_mm:l.rainfall_24hr_mm,elevation_m:l.elevation_m,slope:l.slope,drainage_capacity:l.drainage_capacity,drainage_blockage:l.drainage_blockage,water_level_cm:l.water_level_cm,historical_flood_frequency:l.historical_flood_frequency,previous_waterlogging_reports:l.previous_waterlogging_reports})},[name,locs])
 async function submit(e){e.preventDefault();setBusy(true);try{setResult(await api('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(form)}))}catch(x){setResult({error:x.message})}finally{setBusy(false)}}
 const keys=['rainfall_mm','rainfall_3hr_mm','rainfall_24hr_mm','elevation_m','slope','drainage_capacity','drainage_blockage','water_level_cm','historical_flood_frequency','previous_waterlogging_reports']
 return <div className="two-col"><Card title="Prediction inputs"><ErrorBox error={error}/>{form&&<form onSubmit={submit} className="form-grid"><label>Locality<select value={name} onChange={e=>setName(e.target.value)}>{locs.map(l=><option key={l.name}>{l.name}</option>)}</select></label>{keys.map(k=><label key={k}>{k.replaceAll('_',' ')}<input type="number" step="0.1" value={form[k]??''} onChange={e=>setForm({...form,[k]:Number(e.target.value)})}/></label>)}<button className="primary" disabled={busy}>{busy?'Running model...':'Run Random Forest prediction'}</button></form>}</Card><Card title="Prediction result">{result?.error?<ErrorBox error={result.error}/>:result?<div className="result"><div className="score-large" style={{color:colors[result.risk_category]}}>{result.risk_score}<small>{result.risk_category}</small></div><h3>{result.locality}</h3><p>{result.precautionary_action}</p><h4>Contributing factors</h4>{result.contributing_factors.map(f=><div className="factor" key={f.factor}><span>{f.factor}</span><b>{f.value}</b><em>{f.impact}</em></div>)}</div>:<div className="empty">Select a locality and run a prediction.</div>}</Card></div>
}

function RiskMap(){
 const [locs,error]=useLocalities(),[selected,setSelected]=useState('Kurla')
 return <Card title="Mumbai locality flood risk" action={<select className="inline-select" value={selected} onChange={e=>setSelected(e.target.value)}>{locs.map(l=><option key={l.name}>{l.name}</option>)}</select>}><ErrorBox error={error}/><div className="map-wrap"><MapContainer center={[19.076,72.877]} zoom={11} style={{height:'100%',width:'100%'}}><TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>{locs.map(l=><CircleMarker key={l.name} center={[l.lat,l.lng]} radius={l.name==selected?13:9} pathOptions={{color:colors[l.risk_category],fillColor:colors[l.risk_category],fillOpacity:.75}} eventHandlers={{click:()=>setSelected(l.name)}}><Popup><b>{l.name}</b><br/>Risk: {l.risk_category} ({l.risk_score}/100)<br/>Rainfall: {l.rainfall_mm} mm<br/>Drainage blockage: {l.drainage_blockage}%</Popup></CircleMarker>)}</MapContainer></div><div className="legend">{Object.entries(colors).map(([n,c])=><span key={n}><i style={{background:c}}></i>{n}</span>)}</div></Card>
}

function CitizenReports(){
 const [locs,error]=useLocalities(),[done,setDone]=useState(null),[busy,setBusy]=useState(false)
 async function submit(e){e.preventDefault();const fd=new FormData(e.target);setBusy(true);try{setDone(await api('/api/reports',{method:'POST',body:fd}))}catch(x){setDone({error:x.message})}finally{setBusy(false)}}
 return <div className="two-col"><Card title="Submit citizen report"><ErrorBox error={error}/><form className="form-grid" onSubmit={submit}><label>Citizen name (optional)<input name="citizen_name" placeholder="Anonymous"/></label><label>Locality<select name="locality">{locs.map(l=><option key={l.name}>{l.name}</option>)}</select></label><label>Description<textarea name="description" required placeholder="Describe waterlogging, road blockage or unsafe conditions"/></label><label>Severity<select name="severity"><option>Low</option><option>Moderate</option><option>High</option><option>Critical</option></select></label><label>Date and time<input name="reported_at" type="datetime-local" defaultValue={new Date().toISOString().slice(0,16)} required/></label><label>Photo (optional)<input name="photo" type="file" accept="image/*"/></label><button className="primary" disabled={busy}>{busy?'Submitting...':'Submit report'}</button></form></Card><Card title="Submission status">{done?.error?<ErrorBox error={done.error}/>:done?<div className="success"><b>Report submitted</b><p>Unique ID: {done.id}</p><p>Status: {done.status}</p></div>:<div className="empty">Submitted reports will appear here.</div>}</Card></div>
}

function Verification(){
 const [reports,setReports]=useState([]),[error,setError]=useState('')
 const load=()=>api('/api/reports').then(setReports).catch(x=>setError(x.message))
 useEffect(load,[])
 async function decide(r,status){const notes=prompt('Verification notes:',r.verification_notes||'');try{await api(`/api/reports/${r.id}/${status}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({notes:notes||''})});load()}catch(x){setError(x.message)}}
 return <Card title="Admin report verification" action={<button className="secondary" onClick={load}>Refresh</button>}><ErrorBox error={error}/><Table headers={['Report ID','Locality','Severity','Description','Status','Actions']} rows={reports.map(r=>[r.id,r.locality,r.severity,r.description,r.status,
  r.status=='Pending'?<span><button className="tiny verify" onClick={()=>decide(r,'verify')}>Verify</button> <button className="tiny reject" onClick={()=>decide(r,'reject')}>Reject</button></span>:r.status])}/></Card>
}

function Simulation(){
 const [locs,error]=useLocalities(),[name,setName]=useState('Kurla'),[form,setForm]=useState(null),[result,setResult]=useState(null),[original,setOriginal]=useState(null)
 useEffect(()=>{const l=locs.find(x=>x.name==name);if(l){const f={locality:l.name,rainfall_mm:l.rainfall_mm,rainfall_3hr_mm:l.rainfall_3hr_mm,rainfall_24hr_mm:l.rainfall_24hr_mm,elevation_m:l.elevation_m,slope:l.slope,drainage_capacity:l.drainage_capacity,drainage_blockage:l.drainage_blockage,water_level_cm:l.water_level_cm,historical_flood_frequency:l.historical_flood_frequency,previous_waterlogging_reports:l.previous_waterlogging_reports};setForm(f);setOriginal({name:f.rainfall_mm,value:l.risk_score||25})}},[name,locs])
 async function run(){const r=await api('/api/simulation',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(form)});setResult(r)}
 function reset(){const l=locs.find(x=>x.name==name);if(l)setForm({...form,rainfall_mm:l.rainfall_mm,rainfall_3hr_mm:l.rainfall_3hr_mm,rainfall_24hr_mm:l.rainfall_24hr_mm,drainage_capacity:l.drainage_capacity,drainage_blockage:l.drainage_blockage,water_level_cm:l.water_level_cm});setResult(null)}
 if(!form)return <Loading/>
 const keys=['rainfall_mm','rainfall_3hr_mm','rainfall_24hr_mm','drainage_capacity','drainage_blockage','water_level_cm']
 return <><div className="demo-warning">SIMULATION ONLY – NOT A REAL-TIME FLOOD FORECAST.</div><div className="two-col"><Card title="What-if controls"><label>Locality<select value={name} onChange={e=>setName(e.target.value)}>{locs.map(l=><option key={l.name}>{l.name}</option>)}</select></label>{keys.map(k=><label className="slider" key={k}>{k.replaceAll('_',' ')}<input type="range" min="0" max={k.includes('capacity')||k.includes('blockage')?100:k=='water_level_cm'?120:200} value={form[k]} onChange={e=>setForm({...form,[k]:Number(e.target.value)})}/><b>{form[k]}</b></label>)}<div className="button-row"><button className="primary" onClick={run}>Run simulation</button><button className="secondary" onClick={reset}>Reset simulation</button></div></Card><Card title="Before & after"><div className="chart"><ResponsiveContainer><BarChart data={[{name:'Original',score:original?.value||0},{name:'Simulated',score:result?.risk_score||0}]}><CartesianGrid strokeDasharray="3 3" stroke="#202836"/><XAxis dataKey="name" tick={{fill:'#9aa4b5'}}/><YAxis tick={{fill:'#9aa4b5'}}/><Tooltip/><Bar dataKey="score" fill="#dc2b96" radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div>{result&&<div className="sim-result"><div className="score-large" style={{color:colors[result.risk_category]}}>{result.risk_score}<small>{result.risk_category}</small></div><p>{result.precautionary_action}</p></div>}</Card></div></>
}

function Impact(){
 const [road,setRoad]=useState('Kurla'),[data,setData]=useState(null),[error,setError]=useState('')
 const roads=['Western Express Highway','Andheri East','Saki Naka','Ghatkopar','Chembur','Kurla','Sion','Dadar','Mumbai Central','Santacruz','Bandra','Matunga','Eastern Express Highway','LBS Marg']
 async function run(r=road){try{setData(await api(`/api/impact-chain/${encodeURIComponent(r)}?destination=Mumbai%20Central`));setError('')}catch(x){setError(x.message)}}
 useEffect(()=>run('Kurla'),[])
 return <><div className="controls"><label>Affected road<select value={road} onChange={e=>setRoad(e.target.value)}>{roads.map(r=><option key={r}>{r}</option>)}</select></label><button className="primary" onClick={()=>run()}>Calculate impact chain</button></div><ErrorBox error={error}/>{data&&<div className="two-col"><Card title="Impact chain"><div className="chain">{data.impact_chain.map((n,i)=><span key={n}>{i>0&&<b>→</b>}<em className={i==0?'source':''}>{n}</em></span>)}</div><h4>Possible alternative route</h4><div className="route">{data.alternative_route.join(' → ')||'No route calculated'}</div><p className="warning">{data.warning}</p></Card><Card title="Demonstration road network"><div className="network">{data.nodes.map(n=><span key={n.id} className={n.impacted?'impacted':''}>{n.label}</span>)}</div><small>Edges: {data.edges.length} · Connected roads: {data.connected_roads.length}</small></Card></div>}</>
}

function Alerts(){
 const [alerts,setAlerts]=useState([]),[error,setError]=useState('')
 const load=()=>api('/api/alerts').then(setAlerts).catch(x=>setError(x.message))
 useEffect(load,[])
 return <Card title="Prototype alerts & response" action={<button className="secondary" onClick={load}>Refresh</button>}><ErrorBox error={error}/><div className="alert-page">{alerts.map(a=><div className="alert-detail" key={a.id}><div className={`risk-icon ${a.category.toLowerCase()}`}>!</div><div><div className="alert-title"><b>{a.locality}</b><span className={`badge ${a.category.toLowerCase()}`}>{a.category}</span></div><p>{a.message}</p><small>Risk score {a.risk_score} · {new Date(a.timestamp).toLocaleString()}</small></div></div>)}</div></Card>
}

function Learning(){
 const [locs]=useLocalities(),[name,setName]=useState('Kurla'),[data,setData]=useState(null),[message,setMessage]=useState('')
 async function load(n=name){setData(await api(`/api/locality-history/${encodeURIComponent(n)}`))}
 useEffect(()=>{load()},[locs])
 async function update(){const r=await api('/api/locality-learning/update',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({locality:name})});setMessage(r.message);load()}
 useEffect(()=>{load(name)},[name])
 return <><div className="controls"><label>Locality<select value={name} onChange={e=>setName(e.target.value)}>{locs.map(l=><option key={l.name}>{l.name}</option>)}</select></label><button className="primary" onClick={update}>Update Locality Learning</button></div><div className="two-col">{data&&<><Card title="Locality profile"><div className="learning-stats"><div><small>Verified incidents</small><strong>{data.verified_incidents}</strong></div><div><small>Previous reports</small><strong>{data.previous_reports}</strong></div><div><small>Learning adjustment</small><strong>+{data.learning_adjustment}</strong></div></div><div className="chart"><ResponsiveContainer><LineChart data={data.trend}><CartesianGrid strokeDasharray="3 3" stroke="#202836"/><XAxis dataKey="label" tick={{fill:'#9aa4b5'}}/><YAxis tick={{fill:'#9aa4b5'}}/><Tooltip/><Line type="monotone" dataKey="value" stroke="#dc2b96" strokeWidth={3}/></LineChart></ResponsiveContainer></div></Card><Card title="Learning explanation"><p>Verified incidents increase a transparent, locality-level adjustment. This prototype does not retrain or claim to retrain the Random Forest model.</p><div className="success">{message||'No learning update has been triggered in this session.'}</div></Card></>}</div></>
}

function Settings(){
 const [saved,setSaved]=useState(false)
 return <div className="two-col"><Card title="Application settings"><form className="form-grid" onSubmit={e=>{e.preventDefault();setSaved(true)}}><label>Application name<input value="FLOODGUARD AI" readOnly/></label><label>Region<input value="Mumbai, India" readOnly/></label><label>Data mode<select><option>Demonstration / simulated data</option></select></label><label>Map provider<input value="OpenStreetMap" readOnly/></label><button className="primary">Save settings</button></form></Card><Card title="System status"><div className="status-list"><p><span>Backend API</span><b className="online">Available</b></p><p><span>SQLite database</span><b className="online">Persistent</b></p><p><span>ML model</span><b className="online">Demonstration</b></p><p><span>OpenStreetMap</span><b className="online">Online tile service</b></p></div>{saved&&<div className="success">Settings saved for this session.</div>}</Card></div>
}
