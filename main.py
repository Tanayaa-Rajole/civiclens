from collections import Counter, defaultdict
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Submission
from .schemas import SubmissionCreate
from .ai import local_analysis, gemini_analysis, calculate_priority

Base.metadata.create_all(bind=engine)
app = FastAPI(title="CivicLens AI API", version="1.0.0", description="AI-assisted civic development prioritization platform.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

DEMO = [
("Streetlights are not working around the bus stop and the road becomes unsafe after 8 PM.","Safety","Kothrud",18.5074,73.8077,5,5),
("There are large potholes on the main road near the school. Two-wheelers are slipping.","Roads","Baner",18.5590,73.7868,5,4),
("Water supply is irregular for the last two weeks and several homes have no water in the morning.","Water","Hadapsar",18.5089,73.9260,5,5),
("Garbage has not been collected regularly near the market. The waste is piling up.","Sanitation","Shivajinagar",18.5308,73.8475,4,4),
("The bus frequency is too low during college hours and students wait for almost an hour.","Public Transport","Aundh",18.5592,73.8070,4,4),
("The public clinic needs an additional doctor and basic medicines are frequently unavailable.","Healthcare","Yerawada",18.5520,73.8990,4,5),
("The park has become unusable because of broken lights and poor maintenance.","Environment","Viman Nagar",18.5679,73.9143,3,3),
("The school needs a safer pedestrian crossing outside the main gate.","Education","Wakad",18.5990,73.7636,4,5),
("A leaking drainage line is creating stagnant water beside residential buildings.","Water","Katraj",18.4529,73.8652,5,5),
("Traffic congestion is severe near the market during evening peak hours.","Roads","Camp",18.5123,73.8791,4,4),
]

def serialize(s):
    return {"id":s.id,"text":s.text,"category":s.category,"language":s.language,"location_name":s.location_name,"latitude":s.latitude,"longitude":s.longitude,"urgency":s.urgency,"impact":s.impact,"priority_score":s.priority_score,"keywords":[x for x in s.keywords.split(",") if x],"ai_summary":s.ai_summary,"created_at":s.created_at.isoformat()}

@app.get("/api/health")
def health(): return {"status":"ok","service":"CivicLens AI"}

@app.get("/api/submissions")
def submissions(db: Session = Depends(get_db)):
    return [serialize(x) for x in db.query(Submission).order_by(Submission.created_at.desc()).all()]

@app.post("/api/submissions")
def create_submission(payload: SubmissionCreate, db: Session = Depends(get_db)):
    ai = gemini_analysis(payload.text) or local_analysis(payload.text, payload.urgency, payload.impact)
    category, urgency, impact = ai.get("category", payload.category), int(ai.get("urgency", payload.urgency)), int(ai.get("impact", payload.impact))
    keywords, summary = ai.get("keywords", []), ai.get("summary", "")
    existing = db.query(Submission).filter(Submission.category == category).count()
    row = Submission(text=payload.text,category=category,language=payload.language,location_name=payload.location_name,latitude=payload.latitude,longitude=payload.longitude,urgency=urgency,impact=impact,priority_score=calculate_priority(urgency,impact,existing+1),keywords=",".join(keywords),ai_summary=summary)
    db.add(row); db.commit(); db.refresh(row)
    return serialize(row)

@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    rows=db.query(Submission).all(); categories=Counter(x.category for x in rows); avg=db.query(func.avg(Submission.priority_score)).scalar() or 0
    return {"total_submissions":len(rows),"unique_categories":len(categories),"urgent_requests":sum(x.urgency>=4 for x in rows),"avg_priority":round(float(avg),1),"top_category":categories.most_common(1)[0][0] if categories else "—"}

@app.get("/api/issues")
def issues(db: Session = Depends(get_db)):
    grouped=defaultdict(lambda:{"count":0,"priority":0,"locations":Counter()})
    for x in db.query(Submission).all():
        g=grouped[x.category]; g["count"]+=1; g["priority"]+=x.priority_score; g["locations"][x.location_name]+=1
    return sorted([{"category":c,"count":g["count"],"avg_priority":round(g["priority"]/g["count"],1),"top_location":g["locations"].most_common(1)[0][0]} for c,g in grouped.items()], key=lambda x:x["avg_priority"], reverse=True)

@app.get("/api/priorities")
def priorities(db: Session = Depends(get_db)):
    return [serialize(x) for x in db.query(Submission).order_by(Submission.priority_score.desc()).limit(12).all()]

@app.get("/api/heatmap")
def heatmap(db: Session = Depends(get_db)):
    return [{"lat":x.latitude,"lng":x.longitude,"weight":round(max(x.priority_score,1)/100,2),"category":x.category,"location":x.location_name} for x in db.query(Submission).all()]

@app.get("/api/budget")
def budget(db: Session = Depends(get_db)):
    totals=Counter()
    for x in db.query(Submission).all(): totals[x.category]+=x.priority_score
    total=sum(totals.values()) or 1; pool=10000000
    return sorted([{"category":c,"priority_score":round(s,1),"share":round(s/total*100,1),"suggested_budget":round(pool*(s/total)/100000)*100000} for c,s in totals.items()], key=lambda x:x["suggested_budget"], reverse=True)

@app.post("/api/seed")
def seed(db: Session = Depends(get_db)):
    if db.query(Submission).count(): return {"message":"Demo data already exists","count":db.query(Submission).count()}
    for text,category,location,lat,lng,urgency,impact in DEMO:
        ai=local_analysis(text,urgency,impact); db.add(Submission(text=text,category=category,language="English",location_name=location,latitude=lat,longitude=lng,urgency=urgency,impact=impact,priority_score=calculate_priority(urgency,impact),keywords=",".join(ai["keywords"]),ai_summary=ai["summary"]))
    db.commit(); return {"message":"Demo data loaded","count":len(DEMO)}

@app.delete("/api/reset")
def reset(db: Session = Depends(get_db)):
    db.query(Submission).delete(); db.commit(); return {"message":"All submissions deleted"}
