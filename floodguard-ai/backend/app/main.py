import os, json, uuid
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func

from .database import Base, engine, get_db
from .models import Locality, Prediction, CitizenReport, Alert
from .schemas import PredictionInput, VerifyInput
from .ml_service import FloodModel
from .road_service import RoadService

Base.metadata.create_all(bind=engine)
app = FastAPI(title="FLOODGUARD AI", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

model = FloodModel()
roads = RoadService()

SAMPLE_LOCALITIES = [
    ("Kurla",19.0728,72.8789,4.2,.8,42,68,82,66,145,78,8,14),
    ("Sion",19.0470,72.8670,5.1,1.1,48,61,74,58,132,69,7,12),
    ("Chembur",19.0522,72.9005,8.7,1.8,64,42,48,39,96,48,5,8),
    ("Andheri",19.1136,72.8697,7.4,1.5,55,54,65,52,118,58,6,10),
    ("Hindmata",18.9987,72.8365,3.8,.6,38,74,88,72,152,84,9,16),
    ("Dadar",19.0178,72.8478,6.2,1.3,58,48,57,46,108,52,5,9),
    ("Matunga",19.0178,72.8449,9.5,2.1,72,35,39,31,82,36,3,5),
    ("Powai",19.1176,72.9060,18.2,4.2,86,18,18,14,48,18,2,3),
    ("Ghatkopar",19.0863,72.9080,7.8,1.7,61,45,52,43,101,45,4,7),
    ("Santacruz",19.0819,72.8417,12.6,3.1,78,28,28,22,64,28,3,4),
]

def seed_database(db: Session):
    if db.query(Locality).count() == 0:
        for row in SAMPLE_LOCALITIES:
            name,lat,lng,elev,slope,capacity,blockage,rain,rain3,rain24,water,history,reports=row
            demo_score=min(100, rain*.38 + blockage*.32 + water*.24 + max(0,20-elev)*.8)
            demo_category=risk_category(demo_score)
            db.add(Locality(name=name,lat=lat,lng=lng,elevation_m=elev,slope=slope,
                drainage_capacity=capacity,drainage_blockage=blockage,rainfall_mm=rain,
                rainfall_3hr_mm=rain3,rainfall_24hr_mm=rain24,water_level_cm=water,
                historical_flood_frequency=history,previous_waterlogging_reports=reports,
                verified_incidents=0,current_risk_score=round(demo_score,1),current_risk_category=demo_category))
        db.commit()

@app.on_event("startup")
def startup():
    db = next(get_db())
    seed_database(db)

def risk_category(score: float):
    if score >= 75: return "Critical"
    if score >= 50: return "High"
    if score >= 25: return "Moderate"
    return "Low"

def alert_message(category):
    return {
        "Low": "Low flood risk. Continue monitoring local weather conditions.",
        "Moderate": "Moderate waterlogging risk. Stay alert and avoid unnecessary travel through vulnerable areas.",
        "High": "High waterlogging risk detected. Avoid low-lying roads and follow local advisories.",
        "Critical": "Critical waterlogging risk indicated. Follow official emergency instructions and avoid affected areas.",
    }[category]

def complete_prediction(db: Session, payload: PredictionInput):
    loc = db.query(Locality).filter(Locality.name == payload.locality).first()
    if not loc:
        raise HTTPException(404, "Locality not found")
    values = payload.dict()
    for key in ("elevation_m","slope","drainage_capacity","drainage_blockage","historical_flood_frequency","previous_waterlogging_reports"):
        if values[key] is None:
            values[key] = getattr(loc, key)
    values["previous_waterlogging_reports"] = values["previous_waterlogging_reports"] + loc.verified_incidents + loc.learning_adjustment
    score, category, factors = model.predict(values)
    pred = Prediction(locality=loc.name, risk_score=score, risk_category=category,
        rainfall_mm=payload.rainfall_mm, drainage_blockage=values["drainage_blockage"],
        water_level_cm=payload.water_level_cm, contributing_factors=json.dumps(factors))
    db.add(pred)
    loc.current_risk_score = score
    loc.current_risk_category = category
    loc.rainfall_mm = payload.rainfall_mm
    loc.rainfall_3hr_mm = payload.rainfall_3hr_mm
    loc.rainfall_24hr_mm = payload.rainfall_24hr_mm
    loc.drainage_blockage = values["drainage_blockage"]
    loc.water_level_cm = payload.water_level_cm
    db.commit()
    latest = db.query(Alert).filter(Alert.locality == loc.name).order_by(Alert.id.desc()).first()
    if not latest or latest.category != category:
        db.add(Alert(locality=loc.name, category=category, risk_score=score, message=alert_message(category)))
        db.commit()
    return {"locality":loc.name,"risk_score":round(score,1),"risk_category":category,
        "contributing_factors":factors,"timestamp":datetime.utcnow().isoformat()+"Z",
        "precautionary_action":alert_message(category)}

@app.get("/api/health")
def health():
    return {"status":"ok","service":"FLOODGUARD AI","data_mode":"demonstration"}

@app.get("/api/localities")
def localities(db: Session=Depends(get_db)):
    return [{"id":l.id,"name":l.name,"lat":l.lat,"lng":l.lng,"elevation_m":l.elevation_m,
        "slope":l.slope,"drainage_capacity":l.drainage_capacity,"drainage_blockage":l.drainage_blockage,
        "rainfall_mm":l.rainfall_mm,"rainfall_3hr_mm":l.rainfall_3hr_mm,"rainfall_24hr_mm":l.rainfall_24hr_mm,
        "water_level_cm":l.water_level_cm,"historical_flood_frequency":l.historical_flood_frequency,
        "previous_waterlogging_reports":l.previous_waterlogging_reports,
        "verified_incidents":l.verified_incidents,"risk_score":l.current_risk_score,
        "risk_category":l.current_risk_category} for l in db.query(Locality).all()]

@app.get("/api/dashboard")
def dashboard(db: Session=Depends(get_db)):
    locs=db.query(Locality).all()
    counts={r:sum(1 for l in locs if (l.current_risk_category or "Low").lower()==r.lower()) for r in ["Low","Moderate","High","Critical"]}
    reports=db.query(CitizenReport).count()
    pending=db.query(CitizenReport).filter(CitizenReport.status=="Pending").count()
    alerts=db.query(Alert).count()
    highest=max(locs,key=lambda l:l.current_risk_score) if locs else None
    return {"monitored_localities":len(locs),"risk_counts":counts,"active_alerts":alerts,
        "total_reports":reports,"pending_verification":pending,
        "highest_risk":{"name":highest.name,"risk_score":highest.current_risk_score,"risk_category":highest.current_risk_category} if highest else None,
        "recent_reports":[{"id":r.report_id,"locality":r.locality,"severity":r.severity,"status":r.status,"description":r.description,"reported_at":r.reported_at.isoformat() if r.reported_at else None} for r in db.query(CitizenReport).order_by(CitizenReport.id.desc()).limit(5)],
        "recent_alerts":[{"locality":a.locality,"category":a.category,"risk_score":a.risk_score,"message":a.message,"timestamp":a.created_at.isoformat()} for a in db.query(Alert).order_by(Alert.id.desc()).limit(5)]}

@app.post("/api/predict")
def predict(payload: PredictionInput, db: Session=Depends(get_db)):
    return complete_prediction(db,payload)

@app.get("/api/predictions")
def predictions(db: Session=Depends(get_db)):
    return [{"id":p.id,"locality":p.locality,"risk_score":p.risk_score,"risk_category":p.risk_category,
        "contributing_factors":json.loads(p.contributing_factors),"timestamp":p.created_at.isoformat()} for p in db.query(Prediction).order_by(Prediction.id.desc()).limit(20)]

@app.post("/api/reports")
async def create_report(citizen_name: str=Form(""),locality: str=Form(...),description: str=Form(...),
    severity: str=Form(...),reported_at: str=Form(...),photo: UploadFile=File(None),db: Session=Depends(get_db)):
    if not db.query(Locality).filter(Locality.name==locality).first(): raise HTTPException(404,"Locality not found")
    photo_path=None
    if photo:
        ext=os.path.splitext(photo.filename or "")[1]
        filename=f"{uuid.uuid4().hex}{ext}"
        path=os.path.join(UPLOAD_DIR,filename)
        with open(path,"wb") as f: f.write(await photo.read())
        photo_path=f"/uploads/{filename}"
    try: report_time=datetime.fromisoformat(reported_at.replace("Z","+00:00"))
    except ValueError: raise HTTPException(422,"Invalid date and time")
    report_id=f"FG-{uuid.uuid4().hex[:8].upper()}"
    r=CitizenReport(report_id=report_id,citizen_name=citizen_name or "Anonymous",locality=locality,
        description=description,severity=severity,reported_at=report_time,photo_path=photo_path)
    db.add(r); db.commit(); db.refresh(r)
    return {"id":r.report_id,"status":r.status,"locality":r.locality,"message":"Report submitted successfully"}

@app.get("/api/reports")
def reports(db: Session=Depends(get_db)):
    return [{"id":r.report_id,"citizen_name":r.citizen_name,"locality":r.locality,"description":r.description,
        "severity":r.severity,"reported_at":r.reported_at.isoformat() if r.reported_at else None,
        "photo_path":r.photo_path,"status":r.status,"verification_notes":r.verification_notes} for r in db.query(CitizenReport).order_by(CitizenReport.id.desc())]

@app.put("/api/reports/{report_id}/verify")
def verify_report(report_id:str,payload:VerifyInput,db:Session=Depends(get_db)):
    r=db.query(CitizenReport).filter(CitizenReport.report_id==report_id).first()
    if not r: raise HTTPException(404,"Report not found")
    r.status="Verified"; r.verification_notes=payload.notes
    loc=db.query(Locality).filter(Locality.name==r.locality).first()
    if loc:
        loc.verified_incidents=(loc.verified_incidents or 0)+1
        loc.previous_waterlogging_reports=(loc.previous_waterlogging_reports or 0)+1
    db.commit()
    return {"id":r.report_id,"status":"Verified","locality":r.locality,"message":"Report verified and locality history updated"}

@app.put("/api/reports/{report_id}/reject")
def reject_report(report_id:str,payload:VerifyInput,db:Session=Depends(get_db)):
    r=db.query(CitizenReport).filter(CitizenReport.report_id==report_id).first()
    if not r: raise HTTPException(404,"Report not found")
    r.status="Rejected"; r.verification_notes=payload.notes
    db.commit()
    return {"id":r.report_id,"status":"Rejected","message":"Report rejected"}

@app.get("/api/alerts")
def alerts(db:Session=Depends(get_db)):
    return [{"id":a.id,"locality":a.locality,"category":a.category,"risk_score":a.risk_score,
        "message":a.message,"timestamp":a.created_at.isoformat()} for a in db.query(Alert).order_by(Alert.id.desc()).limit(50)]

@app.post("/api/simulation")
def simulation(payload:PredictionInput,db:Session=Depends(get_db)):
    return complete_prediction(db,payload)

@app.get("/api/locality-history/{locality}")
def locality_history(locality:str,db:Session=Depends(get_db)):
    loc=db.query(Locality).filter(Locality.name==locality).first()
    if not loc: raise HTTPException(404,"Locality not found")
    reports=db.query(CitizenReport).filter(CitizenReport.locality==locality).all()
    verified=sum(1 for r in reports if r.status=="Verified")
    return {"locality":loc.name,"verified_incidents":loc.verified_incidents,"historical_flood_frequency":loc.historical_flood_frequency,
        "learning_adjustment":loc.learning_adjustment,"previous_reports":loc.previous_waterlogging_reports,
        "trend":[{"label":"Historical","value":loc.historical_flood_frequency},{"label":"Submitted","value":len(reports)},
        {"label":"Verified","value":verified},{"label":"Profile adjustment","value":round(loc.learning_adjustment,1)}]}

@app.post("/api/locality-learning/update")
def update_learning(payload:dict,db:Session=Depends(get_db)):
    locality=payload.get("locality")
    loc=db.query(Locality).filter(Locality.name==locality).first()
    if not loc: raise HTTPException(404,"Locality not found")
    adjustment=min(loc.verified_incidents*1.5,15)
    loc.learning_adjustment=adjustment
    loc.previous_waterlogging_reports=(loc.previous_waterlogging_reports or 0)+loc.verified_incidents
    db.commit()
    return {"locality":loc.name,"verified_incidents":loc.verified_incidents,"learning_adjustment":round(adjustment,1),
        "message":"Transparent locality profile adjustment applied. Model retraining was not performed."}

@app.get("/api/impact-chain/{road_id}")
def impact_chain(road_id:str,destination:str="Mumbai Central"):
    return roads.impact(road_id,destination)
