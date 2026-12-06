from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import anomaly, auth, buildings, excel, invoices, meters, role_check, users, kpi

app = FastAPI(title="Enerjiİz API", version="0.1.0")
from app.database import engine, Base
Base.metadata.create_all(bind=engine)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(role_check.router)
app.include_router(buildings.router)
app.include_router(meters.router)
app.include_router(excel.router)
app.include_router(invoices.router)
app.include_router(anomaly.router)
app.include_router(kpi.router)
@app.get("/")
def root():
    return {"message": "Enerjiİz API çalışıyor"}
