"""Health checks (Exercise 3.2.1). No actor headers needed. 

live  = the process is up (never touches the database). 

ready = the process can do real work (the database answers SELECT 1).""" 

from fastapi import APIRouter, Request 
from sqlalchemy import text

  

router = APIRouter(prefix="/health", tags=["Health"]) 

@router.get("/live") 
def live(): 
    return {"status": "ok"} 

  

  

# TODO Step 3: GET /ready 

@router.get("/ready")
def ready(request: Request):
    with request.app.state.db.transaction() as conn:
        conn.execute(text("SELECT 1")).scalar_one()
    return {"status": "ready",
            "checks":{
                "complaint_db": "ok"
            }
        }