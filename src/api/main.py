"""The FastAPI app (Exercise 3.2.1). Run from the repository root: 

  

    uvicorn src.api.main:app --reload 

    curl -s localhost:8000/health/live 

  

create_app() takes optional db and service objects so tests can pass their own. 

""" 

from fastapi import FastAPI 
from fastapi.middleware.cors import CORSMiddleware

from src.api.errors import install_error_handlers 
from src.api.routers import health 
from src.api.routers import customers
from src.api.routers import complaints
from src.config import get_settings 
from src.data.database_manager import DatabaseManager 
from src.services.complaint_service import ComplaintService 
from src.api.routers import policy

def create_app(db=None, service=None): 
    settings = get_settings() 
    app = FastAPI(title=settings.app_name, version=settings.version) 
    app.state.db = db or DatabaseManager() 
    app.state.service = service or ComplaintService(app.state.db) 
    install_error_handlers(app)
    app.include_router(health.router) 
    app.include_router(customers.router)
    app.include_router(complaints.router)
    app.include_router(policy.router)
    return app 

  

  

app = create_app() 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
