from fastapi import FastAPI

from app.routers import anomaly, auth, buildings, excel, invoices, meters, role_check, users, kpi

app = FastAPI(title="Enerjiİz API", version="0.1.0")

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
