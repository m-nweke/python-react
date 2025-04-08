from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from models.base import Base, engine
from routes import general, users, transactions

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("📦 Creating database tables (if not exists)...")
    Base.metadata.create_all(bind=engine)
    yield
    # Optionally: close DB connections or cleanup

app = FastAPI(lifespan=lifespan)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(general.router)
app.include_router(users.router)
app.include_router(transactions.router)