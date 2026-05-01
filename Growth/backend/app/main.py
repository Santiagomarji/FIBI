from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, SessionLocal, Base
from app.models import *  # noqa: F401,F403 - registers all models
from app.seed import seed_database
from app.routers import accounts, categories, transactions, expenses, invoices, reports, csv_import, tax, drive, growth, recurring


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(title="SmallBiz Finance", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(expenses.router)
app.include_router(invoices.router)
app.include_router(reports.router)
app.include_router(csv_import.router)
app.include_router(tax.router)
app.include_router(drive.router)
app.include_router(growth.router)
app.include_router(recurring.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
