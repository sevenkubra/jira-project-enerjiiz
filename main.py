from fastapi import FastAPI

from app.routers import auth, role_check, users

app = FastAPI(title="Enerjiİz API", version="0.1.0")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(role_check.router)


@app.get("/")
def root():
    return {"message": "Enerjiİz API çalışıyor"}
