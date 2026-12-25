import os
import io
import re
import uuid
import json
import hmac
import hashlib
import secrets
import logging
from pathlib import Path
from urllib.parse import urlencode
from fastapi.responses import RedirectResponse, HTMLResponse
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from typing import Optional
import httpx

import jwt
from fastapi import (
    FastAPI, HTTPException, Depends, UploadFile, File,
    Request, Header
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import (
    String, Boolean, DateTime, Text, Integer, JSON,
    ForeignKey, UniqueConstraint, select, func
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.orm import sessionmaker
from neo4j import AsyncGraphDatabase
from pypdf import PdfReader
from docx import Document as DocxDocument

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("enterprise-knowledge-graph")

# YOUR ACTUAL RENDER BACKEND URL
BACKEND_PUBLIC_URL = "https://enterprise-ke-3.onrender.com"


# SUPABASE CONFIGURATION

# Supabase project API configuration
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "").strip()
SUPABASE_JWKS_URL = os.getenv("SUPABASE_JWKS_URL", "").strip()

# Supabase PostgreSQL database connection
SUPABASE_DB_URL = os.getenv("SUPABASE_DB_URL", "").strip()

# Validate required environment variables
if not SUPABASE_DB_URL:
    raise ValueError("Missing SUPABASE_DB_URL environment variable!")

if not SUPABASE_SECRET_KEY:
    raise ValueError("Missing SUPABASE_SECRET_KEY environment variable!")

# Configure PostgreSQL URL for SQLAlchemy and asyncpg
if SUPABASE_DB_URL.startswith("postgresql://"):
    SUPABASE_DB_URL = SUPABASE_DB_URL.replace(
        "postgresql://",
        "postgresql+asyncpg://",
        1
    )

# Create the database engine
engine = create_async_engine(
    SUPABASE_DB_URL,
    connect_args={"ssl": "require"},
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
)

# Create the production database session factory
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

print("SUPABASE CONFIGURATION & DATABASE ENGINE CONFIGURED SUCCESSFULLY")


# NEO4J
NEO4J_URI = os.getenv("NEO4J_URI", "").strip()
NEO4J_USERNAME = os.getenv(
    "NEO4J_USERNAME",
    os.getenv("NEO4J_USER", "neo4j")
)
NEO4J_PASSWORD = os.getenv(
    "NEO4J_PASSWORD",
    os.getenv("NEO4J_PASS", "")
)
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

if not NEO4J_URI or not NEO4J_PASSWORD:
    raise RuntimeError("NEO4J_URI or NEO4J_PASSWORD is missing.")

# SECURITY
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "").strip()
if len(JWT_SECRET_KEY) < 32:
    raise RuntimeError(
        "Set JWT_SECRET_KEY to a secure value of at least 32 characters."
    )

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

MAX_UPLOAD_BYTES = int(
    os.getenv("MAX_UPLOAD_BYTES", "26214400")
)

# FRONTEND CORS: configure your actual frontend domain in Render.
FRONTEND_URL = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
CORS_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ORIGINS", FRONTEND_URL
    ).split(",")
    if origin.strip()
]
# ============================================================
# GOOGLE OAUTH — CONFIGURATION
# ============================================================

CLIENT_ID= os.getenv("CLIENT_ID", "").strip()
CLIENT_SECRET= os.getenv("CLIENT_SECRET", "").strip()

GOOGLE_CALLBACK_URL = (
    f"{BACKEND_PUBLIC_URL}/api/v1/auth/google/callback"
)

GOOGLE_AUTHORIZATION_URL = (
    "https://accounts.google.com/o/oauth2/v2/auth"
)

GOOGLE_TOKEN_URL = (
    "https://oauth2.googleapis.com/token"
)

GOOGLE_USERINFO_URL = (
    "https://openidconnect.googleapis.com/v1/userinfo"
)

GOOGLE_SCOPES = [
    "openid",
    "email",
    "profile",
]


engine = create_async_engine(
    SUPABASE_DB_URL,
    connect_args={"ssl": "require"},
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
)


AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

neo4j_driver = AsyncGraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    max_connection_pool_size=50,
    connection_timeout=20,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as db:
        yield db


def utc_now():
    return datetime.now(timezone.utc)


security = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Non-blocking individual connection handlers
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        logger.info("Supabase PostgreSQL connected.")
    except Exception as e:
        logger.error(f"PostgreSQL startup warning: {e}")

    try:
        await neo4j_driver.verify_connectivity()
        logger.info("Neo4j connected.")
    except Exception as e:
        logger.error(f"Neo4j startup warning: {e}")

    logger.info("Backend URL: %s", BACKEND_PUBLIC_URL)

    yield

    # Shutdown cleanup
    try:
        await neo4j_driver.close()
        await engine.dispose()
    except Exception:
        pass
        

app = FastAPI(
    title="Enterprise Knowledge Graph API",
    description="Enterprise document retrieval and knowledge graph backend.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Tenant-ID"],
)


@app.get("/")
async def root():
    return {
        "application": "Enterprise Knowledge Graph",
        "backend_url": BACKEND_PUBLIC_URL,
        "status": "online",
        "documentation": f"{BACKEND_PUBLIC_URL}/docs",
    }
@app.get("/privacy", response_class=HTMLResponse)
async def privacy_policy():
     return "<html><body style='font-family:sans-serif;max-width:720px;margin:40px auto;line-height:1.6'><h1>Enterprise GraphRAG Privacy Policy</h1><p>Enterprise GraphRAG processes organizational documents, Google Drive files, and user account information solely to provide tenant-isolated search, knowledge graph indexing, and AI assistance. Data is isolated per workspace and is never shared across organizations.</p><p>Contact: jokerwili7@gmail.com</p></body></html>"


@app.get("/terms", response_class=HTMLResponse)
async def terms_of_service():
     return "<html><body style='font-family:sans-serif;max-width:720px;margin:40px auto;line-height:1.6'><h1>Enterprise GraphRAG Terms of Service</h1><p>By accessing Enterprise GraphRAG, you agree to upload and connect only authorized organizational content and use the platform in accordance with applicable data governance policies.</p><p>Contact: jokerwili7@gmail.com</p></body></html>"
    


@app.get("/health")
async def health():
    return {
        "status": "online",
        "backend_url": BACKEND_PUBLIC_URL,
        "timestamp": utc_now().isoformat(),
    }


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    plan: Mapped[str] = mapped_column(String(50), default="free")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    users = relationship("User", back_populates="organization")
    documents = relationship("Document", back_populates="organization")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), default="")
    role: Mapped[str] = mapped_column(String(30), default="member")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    organization = relationship("Organization", back_populates="users")

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "email",
            name="uq_user_tenant_email"
        ),
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    uploaded_by: Mapped[str] = mapped_column(
        ForeignKey("users.id")
    )
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(150), default="")
    source: Mapped[str] = mapped_column(String(100), default="upload")
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    text_hash: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    organization = relationship("Organization", back_populates="documents")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(150), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), default="")
    resource_id: Mapped[str] = mapped_column(String(100), default="")
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    ip_address: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    plan: Mapped[str] = mapped_column(String(50), default="free")
    status: Mapped[str] = mapped_column(String(30), default="trial")
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
    ends_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_reference: Mapped[str] = mapped_column(
        String(200), default=""
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must have at least 12 characters.")

    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )
    return salt.hex() + ":" + digest.hex()


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hash = stored_hash.split("$", 1)

        actual_hash = hashlib.scrypt(
            password.encode(),
            salt=bytes.fromhex(salt_hex),
            n=2**14,
            r=8,
            p=1,
        ).hex()

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, TypeError):
        return False


def create_access_token(
    user_id: str,
    tenant_id: str,
    role: str,
) -> str:
    now = utc_now()

    return jwt.encode(
        {
            "sub": user_id,
            "tenant_id": tenant_id,
            "role": role,
            "iat": now,
            "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    if not credentials:
        raise HTTPException(401, "Authentication required.")

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")

        if not user_id or not tenant_id:
            raise HTTPException(401, "Invalid token.")

    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Session expired.")

    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token.")

    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active.is_(True),
        )
    )

    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(401, "User not found or inactive.")

    return user


async def require_admin(
    user: User = Depends(get_current_user),
):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required.")

    return user


class RegisterInput(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str

class ProfileUpdateInput(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=200,
    )
    


@app.post("/api/v1/auth/register")
async def register(
    payload: RegisterInput,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()

    existing = await db.execute(
        select(User).where(User.email == email)
    )

    if existing.scalar_one_or_none():
        raise HTTPException(409, "Email already registered.")

    organization = Organization(
        name=payload.organization_name.strip()
    )

    db.add(organization)
    await db.flush()

    user = User(
        tenant_id=organization.id,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="admin",
    )

    db.add(user)

    db.add(
        Subscription(
            tenant_id=organization.id,
            plan="free",
            status="trial",
            ends_at=utc_now() + timedelta(days=14),
        )
    )

    await db.commit()
    await db.refresh(user)

    return {
        "access_token": create_access_token(
            user.id, user.tenant_id, user.role
        ),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "tenant_id": user.tenant_id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@app.post("/api/v1/auth/login")
async def login(
    payload: LoginInput,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(
            User.email == payload.email.lower().strip()
        )
    )

    user = result.scalar_one_or_none()

    if not user or not verify_password(
        payload.password, user.password_hash
    ):
        raise HTTPException(401, "Invalid email or password.")

    if not user.is_active:
        raise HTTPException(403, "Account inactive.")

    return {
        "access_token": create_access_token(
            user.id, user.tenant_id, user.role
        ),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "tenant_id": user.tenant_id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@app.get("/api/v1/auth/me")
async def current_user_profile(
    user: User = Depends(get_current_user),
):
    return {
        "id": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        }

@app.patch("/api/v1/auth/me")
async def update_current_user_profile(
    payload: ProfileUpdateInput,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    full_name = payload.full_name.strip()

    if len(full_name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Full name must contain at least 2 characters.",
        )

    user.full_name = full_name

    await db.commit()
    await db.refresh(user)

    return {
        "message": "Profile updated successfully.",
        "user": {
            "id": user.id,
            "tenant_id": user.tenant_id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }
    
    # ============================================================
# GOOGLE OAUTH — STATE SECURITY
# ============================================================


GOOGLE_STATE_COOKIE = "google_oauth_state"


def generate_oauth_state() -> str:
    return secrets.token_urlsafe(32)


def set_oauth_state_cookie(
    response: RedirectResponse,
    state: str,
) -> None:
    response.set_cookie(
        key=GOOGLE_STATE_COOKIE,
        value=state,
        max_age=600,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/api/v1/auth/google",
    )

# ============================================================
# GOOGLE OAUTH — SIGN-IN START
# ============================================================

@app.get("/api/v1/auth/google/start")
async def google_login_start():

    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Google sign-in is not configured.",
        )

    state = generate_oauth_state()

    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": GOOGLE_CALLBACK_URL,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }

    google_url = (
        GOOGLE_AUTHORIZATION_URL
        + "?"
        + urlencode(params)
    )
    logger.info("Google OAuth CLIENT_ID onfigured: %s", bool(CLIENT_ID))
    logger.info("Google OAuth parameter keys: %s", list(params.keys()))

    response = RedirectResponse(
        url=google_url,
        status_code=302,
    )

    set_oauth_state_cookie(response, state)
    return response
    # ============================================================
# GOOGLE OAUTH — CALLBACK
# ============================================================

@app.get("/api/v1/auth/google/callback")
async def google_login_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    db: AsyncSession = Depends(get_db),
):
  if error:
    raise HTTPException(
        status_code=400,
        detail="Google sign-in was cancelled or denied.",
    )

  if not code:
    raise HTTPException(
        status_code=400,
        detail="Missing authorization code.",
    )

  async with httpx.AsyncClient(timeout=30.0) as client:
    token_response = await client.post(
        GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "CLIENT_ID": CLIENT_ID,
            "CLIENT_SECRET": CLIENT_SECRET,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    )

    if token_response.status_code != 200:
      raise HTTPException(
          status_code=400,
          detail="Google token exchange failed.",
      )

    access_token = token_response.json().get("access_token")
    if not access_token:
      raise HTTPException(
          status_code=400,
          detail="Google access token missing.",
      )

    profile_response = await client.get(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    if profile_response.status_code != 200:
      raise HTTPException(
          status_code=400,
          detail="Google profile retrieval failed.",
      )

    google_profile = profile_response.json()

  google_id = google_profile.get("sub")
  email = google_profile.get("email", "").strip().lower()
  email_verified = google_profile.get("email_verified", False)
  email_prefix, _, domain = email.partition("@")
  full_name = (google_profile.get("name") or email_prefix).strip()

  if not google_id or not email or not email_verified:
    raise HTTPException(
        status_code=400,
        detail="Google identity verification failed.",
    )

  # 1. Check if user already exists
  result = await db.execute(select(User).where(User.email == email))
  user = result.scalar_one_or_none()

  if not user:
    personal_domains = {
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "yahoo.com",
    }
    organization = None
    role = "admin"

    # 2. If work email, check if an organization for that domain already exists
    if domain not in personal_domains:
      colleague_res = await db.execute(
          select(User).where(User.email.ilike(f"%@{domain}")).limit(1)
      )
      colleague = colleague_res.scalar_one_or_none()
      if colleague:
        org_res = await db.execute(
            select(Organization).where(Organization.id == colleague.tenant_id)
        )
        organization = org_res.scalar_one_or_none()
        role = "member"

    # 3. Otherwise create a new organization workspace
    if not organization:
      company_label, _, _ = domain.partition(".")
      org_name = (
          f"{full_name}'s Workspace"
          if domain in personal_domains
          else company_label.capitalize()
      )
      organization = Organization(name=org_name)
      db.add(organization)
      await db.flush()

      db.add(
          Subscription(
              tenant_id=organization.id,
              plan="free",
              status="trial",
              ends_at=utc_now() + timedelta(days=14),
          )
      )

    user = User(
        tenant_id=organization.id,
        email=email,
        password_hash=hash_password(secrets.token_urlsafe(32)),
        full_name=full_name,
        role=role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

  if not user.is_active:
    raise HTTPException(status_code=403, detail="Account inactive.")

  # 4. Create JWT and redirect back to Streamlit with token
  jwt_token = create_access_token(user.id, user.tenant_id, user.role)
  frontend_base = FRONTEND_URL or "https://kpndrt.streamlit.app"
  redirect_target = f"{frontend_base}?{urlencode({'token': jwt_token})}"

  response = RedirectResponse(url=redirect_target, status_code=302)
  response.delete_cookie(
      key=GOOGLE_STATE_COOKIE,
      path="/api/v1/auth/google",
  )
  return response
class GoogleExchangeRequest(BaseModel):
    code: str
    redirect_uri: str


@app.post("/api/v1/auth/google/exchange")
async def google_auth_exchange(
    payload: GoogleExchangeRequest,
    db: AsyncSession = Depends(get_db),
):
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Google sign-in is not configured.",
        )

    code = (payload.code or "").strip()
    redirect_uri = (payload.redirect_uri or "").strip()

    if not code:
        raise HTTPException(
            status_code=400,
            detail="Missing authorization code.",
        )

    if not redirect_uri:
        raise HTTPException(
            status_code=400,
            detail="Missing redirect_uri.",
        )

    async with httpx.AsyncClient(timeout=30.0) as client:
        token_response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )

        if token_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="Google token exchange failed.",
            )

        access_token = token_response.json().get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=400,
                detail="Google access token missing.",
            )

        profile_response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )

        if profile_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="Google profile retrieval failed.",
            )

    google_profile = profile_response.json()
    email = (google_profile.get("email") or "").strip().lower()
    full_name = (
        google_profile.get("name")
        or email.split("@")[0]
        or "User"
    ).strip()

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Google account did not return an email.",
        )

# Match the User lookup/creation and token helper lines already used in google_login_callback
    try:
       result = await db.execute(select(User).where(User.email == email))
       user = result.scalar_one_or_none()
       if not user:
            org = Organization(name=f"{full_name}'s Workspace")
            db.add(org)
            await db.flush()
            user = User(
                tenant_id=org.id,
                email=email,
                password_hash="!google-oauth-only",
                full_name=full_name,
            )
            user = User(
            tenant_id=org.id,
            email=email,
            password_hash="!google-oauth-only",
            full_name=full_name,
            role="admin",
                    )
           
            db.add(user)
            await db.commit()
            await db.refresh(user)
       else:
          if user.role != "admin":
            adm = await db.execute(select(User.id).where(User.tenant_id == user.tenant_id, User.role == "admin"))
            if not adm.scalar_one_or_none():
                user.role = "admin"
                await db.commit()
                await db.refresh(user)
                
    except Exception as exc:
            await db.rollback()
            raise HTTPException(
            status_code=500,
                        detail=f"Google login DB/token error: {type(exc).__name__}: {exc}",
            
        )
    app_token = create_access_token(str(user.id), str(user.tenant_id), str(user.role))
    
          
    return {
        "access_token": app_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": getattr(user, "full_name", full_name),
            "tenant_id": getattr(user, "tenant_id", ""),
        },
    }





    

async def write_audit(
    db: AsyncSession,
    tenant_id: str,
    user_id: Optional[str],
    action: str,
    resource_type: str,
    resource_id: str = "",
    details: Optional[dict] = None,
    ip_address: str = "",
):
    event = AuditEvent(
        tenant_id=tenant_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        ip_address=ip_address,
    )

    db.add(event)
    await db.commit()
    return event


class InviteInput(BaseModel):
    email: EmailStr
    role: str = "member"


@app.post("/api/v1/team/invitations")
async def create_invitation(
    payload: InviteInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    email = payload.email.lower().strip()

    if payload.role not in {"member", "viewer"}:
        raise HTTPException(400, "Invalid role.")

    existing = await db.execute(
        select(User).where(
            User.tenant_id == user.tenant_id,
            User.email == email,
        )
    )

    if existing.scalar_one_or_none():
        raise HTTPException(409, "User already exists.")

    raw_token = secrets.token_urlsafe(32)

    from datetime import timedelta

    invitation = Invitation(
        tenant_id=user.tenant_id,
        email=email,
        role=payload.role,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=utc_now() + timedelta(days=7),
    )

    db.add(invitation)
    await db.commit()

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "team.invitation_created",
        "invitation",
        invitation.id,
        {"email": email, "role": payload.role},
        request.client.host if request.client else "",
    )

    return {
        "invitation_id": invitation.id,
        "invitation_token": raw_token,
        "email": email,
        "expires_at": invitation.expires_at,
        "email_delivery": "not_configured",
    }


class AcceptInviteInput(BaseModel):
    token: str
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=128)


@app.post("/api/v1/team/invitations/accept")
async def accept_invitation(
    payload: AcceptInviteInput,
    db: AsyncSession = Depends(get_db),
):
    token_hash = hashlib.sha256(
        payload.token.encode()
    ).hexdigest()

    result = await db.execute(
        select(Invitation).where(
            Invitation.token_hash == token_hash
        )
    )

    invitation = result.scalar_one_or_none()

    if not invitation:
        raise HTTPException(404, "Invitation not found.")

    expiry = invitation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if invitation.accepted_at or expiry < utc_now():
        raise HTTPException(400, "Invitation expired or already used.")

    existing = await db.execute(
        select(User).where(
            User.tenant_id == invitation.tenant_id,
            User.email == invitation.email,
        )
    )

    if existing.scalar_one_or_none():
        raise HTTPException(409, "User already exists.")

    new_user = User(
        tenant_id=invitation.tenant_id,
        email=invitation.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=invitation.role,
    )

    invitation.accepted_at = utc_now()

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return {
        "message": "Invitation accepted.",
        "user_id": new_user.id,
    }


@app.get("/api/v1/team")
async def list_team(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    result = await db.execute(
        select(User)
        .where(User.tenant_id == user.tenant_id)
        .order_by(User.created_at.desc())
    )

    return [
        {
            "id": member.id,
            "email": member.email,
            "full_name": member.full_name,
            "role": member.role,
            "is_active": member.is_active,
            "created_at": member.created_at,
        }
        for member in result.scalars().all()
    ]


@app.get("/api/v1/audit")
async def get_audit_logs(
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    limit = max(1, min(limit, 500))

    result = await db.execute(
        select(AuditEvent)
        .where(AuditEvent.tenant_id == user.tenant_id)
        .order_by(AuditEvent.created_at.desc())
        .limit(limit)
    )

    return [
        {
            "id": event.id,
            "user_id": event.user_id,
            "action": event.action,
            "resource_type": event.resource_type,
            "resource_id": event.resource_id,
            "details": event.details,
            "created_at": event.created_at,
        }
        for event in result.scalars().all()
                   ]


def extract_document_text(filename: str, content: bytes) -> str:
    
    extension = Path(filename).suffix.lower()
    

    if extension == ".txt":
        return content.decode("utf-8", errors="replace")

    if extension == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    if extension == ".docx":
        document = DocxDocument(io.BytesIO(content))
        return "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        )

    if extension == ".csv":
        return content.decode("utf-8", errors="replace")

    raise HTTPException(
        415,
        "Supported formats: PDF, DOCX, TXT and CSV.",
    )


def split_text(
    text_value: str,
    chunk_size: int = 1200,
    overlap: int = 150,
):
    text_value = re.sub(r"\s+", " ", text_value).strip()

    if not text_value:
        return []

    chunks = []
    start = 0

    while start < len(text_value):
        end = min(start + chunk_size, len(text_value))
        chunks.append(text_value[start:end])

        if end >= len(text_value):
            break

        start = end - overlap

    return chunks
    
async def extract_graph_entities(text: str) -> list[dict]:
    api_key = os.getenv("NVIDIA_API_KEY", "").strip()
    model = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b").strip()
    if not api_key or not text.strip():
        return []
    prompt = (
        "Extract up to 6 key business entities from this document. "
        "Return ONLY a JSON array of objects with keys 'name' and 'type' "
        "(type must be one of: Organization, Person, Policy, Topic, Regulation). "
        f"Text:\n{text[:3500]}"
    )
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://integrate.api.nvidia.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 300},
            )
        if resp.status_code != 200:
            return []
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        items = json.loads(match.group(0) if match else raw)
        seen, out = set(), []
        for item in items:
            name = str(item.get("name", "")).strip()
            etype = str(item.get("type", "Topic")).strip()
            if name and name.lower() not in seen:
                seen.add(name.lower())
                out.append({"name": name[:60], "type": etype})
        return out[:6]
    except Exception:
        return []
        
async def index_document_in_graph(
    document_id: str,
    tenant_id: str,
    filename: str,
    chunks: list[str],
):
    async with neo4j_driver.session(
        database=NEO4J_DATABASE
    ) as session:

        await session.run(
            """
            MERGE (d:Document {
                id: $document_id,
                tenant_id: $tenant_id
            })
            SET d.filename = $filename,
                d.created_at = datetime()
            """,
            document_id=document_id,
            tenant_id=tenant_id,
            filename=filename,
        )

        for index, chunk in enumerate(chunks):
            await session.run(
                """
                MATCH (d:Document {
                    id: $document_id,
                    tenant_id: $tenant_id
                })
                MERGE (c:DocumentChunk {
                    id: $chunk_id,
                    tenant_id: $tenant_id
                })
                SET c.text = $chunk_text,
                    c.chunk_index = $chunk_index
                MERGE (d)-[:HAS_CHUNK]->(c)
                """,
                document_id=document_id,
                tenant_id=tenant_id,
                chunk_id=f"{document_id}:{index}",
                chunk_text=chunk,
                chunk_index=index,
            )
            
        entities = await extract_graph_entities("\n".join(chunks[:3]))
        for ent in entities:
            await session.run(
                """
                MATCH (d:Document {id: $document_id, tenant_id: $tenant_id})
                MERGE (e:Entity {name: $name, tenant_id: $tenant_id})
                SET e.type = $etype
                MERGE (d)-[:MENTIONS]->(e)
                """,
                document_id=document_id,
                tenant_id=tenant_id,
                name=ent["name"],
                etype=ent["type"],
            )
            


@app.post("/api/v1/documents/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    content = await file.read(MAX_UPLOAD_BYTES + 1)

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File exceeds upload size limit.")

    filename = Path(file.filename or "document.txt").name
    extracted_text = extract_document_text(filename, content)

    if not extracted_text.strip():
        raise HTTPException(422, "No readable text extracted.")

    document_id = str(uuid.uuid4())
    text_hash = hashlib.sha256(
        extracted_text.encode()
    ).hexdigest()

    chunks = split_text(extracted_text)

    document = Document(
        id=document_id,
        tenant_id=user.tenant_id,
        uploaded_by=user.id,
        filename=filename,
        content_type=file.content_type or "",
        source="upload",
        extracted_text=extracted_text,
        text_hash=text_hash,
    )

    db.add(document)
    await db.commit()

    try:
        await index_document_in_graph(
            document_id,
            user.tenant_id,
            filename,
            chunks,
        )

    except Exception:
        logger.exception("Neo4j indexing failed.")

        await db.delete(document)
        await db.commit()

        raise HTTPException(
            503,
            "Graph indexing failed. Please retry.",
        )

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "document.uploaded",
        "document",
        document_id,
        {
            "filename": filename,
            "chunks": len(chunks),
        },
        request.client.host if request.client else "",
    )

    return {
        "document_id": document_id,
        "filename": filename,
        "characters_extracted": len(extracted_text),
        "chunks_indexed": len(chunks),
        "status": "indexed",
    }


@app.get("/api/v1/documents")
async def list_documents(
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    limit = max(1, min(limit, 500))

    result = await db.execute(
        select(Document)
        .where(Document.tenant_id == user.tenant_id)
        .order_by(Document.created_at.desc())
        .limit(limit)
    )

    return [
        {
            "id": document.id,
            "filename": document.filename,
            "source": document.source,
            "created_at": document.created_at,
        }
        for document in result.scalars().all()
    ]


@app.get("/api/v1/documents/{document_id}")
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.tenant_id == user.tenant_id,
        )
    )

    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(404, "Document not found.")

    return {
        "id": document.id,
        "filename": document.filename,
        "source": document.source,
        "text": document.extracted_text,
        "created_at": document.created_at,
        }
    
class RenameDocumentInput(BaseModel):
   filename: str = Field(min_length=1, max_length=255)


@app.delete("/api/v1/documents/{document_id}")
async def delete_document(
    document_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.tenant_id == user.tenant_id,
        )
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(404, "Document not found.")

    async with neo4j_driver.session(database=NEO4J_DATABASE) as session:
        await session.run(
            """
            MATCH (d:Document {id: $document_id, tenant_id: $tenant_id})
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:DocumentChunk {tenant_id: $tenant_id})
            DETACH DELETE c, d
            WITH $tenant_id AS tid
            MATCH (e:Entity {tenant_id: tid})
            WHERE NOT (e)<-[:MENTIONS]-()
            DELETE e
            """,
            document_id=document_id,
            tenant_id=user.tenant_id,
        )

    await db.delete(document)
    await write_audit(
        db, user.tenant_id, user.id, "document.deleted", "document",
        document_id, {"filename": document.filename},
        request.client.host if request.client else "",
    )
    await db.commit()
    return {"status": "deleted", "id": document_id}


@app.post("/api/v1/documents/{document_id}/rename")
async def rename_document(
    document_id: str,
    payload: RenameDocumentInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.tenant_id == user.tenant_id,
        )
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(404, "Document not found.")

    new_name = Path(payload.filename.strip()).name or document.filename
    document.filename = new_name

    async with neo4j_driver.session(database=NEO4J_DATABASE) as session:
        await session.run(
            """
            MATCH (d:Document {id: $document_id, tenant_id: $tenant_id})
            SET d.filename = $filename
            """,
            document_id=document_id,
            tenant_id=user.tenant_id,
            filename=new_name,
        )

    await write_audit(
        db, user.tenant_id, user.id, "document.renamed", "document",
        document_id, {"filename": new_name},
        request.client.host if request.client else "",
    )
    await db.commit()
    return {"id": document.id, "filename": new_name}


@app.post("/api/v1/documents/{document_id}/reindex")
async def reindex_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.tenant_id == user.tenant_id,
        )
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(404, "Document not found.")

    chunks = split_text(document.extracted_text or "")
    await index_document_in_graph(document.id, user.tenant_id, document.filename, chunks)
    return {"status": "reindexed", "id": document.id, "chunks": len(chunks)}
    


class SearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    limit: int = Field(default=20, ge=1, le=100)


@app.post("/api/v1/search")
async def search_documents(
    payload: SearchInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    terms = [
        term.strip()
        for term in payload.query.split()
        if term.strip()
    ]

    conditions = [
        Document.extracted_text.ilike(f"%{term}%")
        for term in terms
    ]

    result = await db.execute(
        select(Document)
        .where(
            Document.tenant_id == user.tenant_id,
            *conditions,
        )
        .order_by(Document.created_at.desc())
        .limit(payload.limit)
    )

    documents = result.scalars().all()

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "search.executed",
        "document",
        details={
            "query": payload.query,
            "result_count": len(documents),
        },
        ip_address=request.client.host if request.client else "",
    )

    return {
        "query": payload.query,
        "count": len(documents),
        "search_type": "keyword",
        "results": [
            {
                "document_id": document.id,
                "filename": document.filename,
                "snippet": document.extracted_text[:500],
                "source": document.source,
            }
            for document in documents
        ],
    }


@app.get("/api/v1/graph/documents")
async def get_graph_documents(
    user: User = Depends(get_current_user),
):
    async with neo4j_driver.session(
        database=NEO4J_DATABASE
    ) as session:

        result = await session.run(
            """
            MATCH (d:Document {tenant_id: $tenant_id})
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:DocumentChunk {tenant_id: $tenant_id})
            OPTIONAL MATCH (d)-[:MENTIONS]->(e:Entity {tenant_id: $tenant_id})
            RETURN d.id AS id,
                   d.filename AS filename,
                   count(DISTINCT c) AS chunk_count,
                   [x IN collect(DISTINCT {name: e.name, type: e.type}) WHERE x.name IS NOT NULL] AS entities
            ORDER BY filename
            """,
            tenant_id=user.tenant_id,
                )
        

        records = await result.data()

    return {"nodes": records}


@app.get("/api/v1/graph/explore/{document_id}")
async def explore_document_graph(
    document_id: str,
    user: User = Depends(get_current_user),
):
    async with neo4j_driver.session(
        database=NEO4J_DATABASE
    ) as session:

        result = await session.run(
            """
            MATCH (d:Document {
                id: $document_id,
                tenant_id: $tenant_id
            })
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:DocumentChunk {
                tenant_id: $tenant_id
            })
            RETURN d.id AS document_id,
                   d.filename AS filename,
                   collect({
                       id: c.id,
                       text: c.text,
                       chunk_index: c.chunk_index
                   }) AS chunks
            """,
            document_id=document_id,
            tenant_id=user.tenant_id,
        )

        record = await result.single()

    if not record:
        raise HTTPException(404, "Document not found in this workspace.")

    return {
        "document_id": record["document_id"],
        "filename": record["filename"],
        "chunks": [
            chunk for chunk in record["chunks"]
            if chunk.get("id")
        ],
        }

ENTERPRISE_PLANS = {
    "growth": {
        "name": "Enterprise GraphRAG Growth",
        "monthly_price": 2000,
        "annual_price": 21600,
        "implementation_fee": 3500,
        "included_users": 25,
        "included_documents": 25000,
    },
    "business": {
        "name": "Enterprise GraphRAG Business",
        "monthly_price": 5000,
        "annual_price": 54000,
        "implementation_fee": 10000,
        "included_users": 100,
        "included_documents": 100000,
    },
    "enterprise": {
        "name": "Enterprise GraphRAG Enterprise",
        "monthly_price": 10000,
        "annual_price": 108000,
        "implementation_fee": 25000,
        "included_users": 250,
        "included_documents": 500000,
    },
}


@app.get("/api/v1/pricing")
async def get_pricing():
    return {
        "currency": "USD",
        "plans": ENTERPRISE_PLANS,
    }


class SubscriptionRequest(BaseModel):
    plan: str
    billing_period: str = "monthly"


@app.post("/api/v1/subscriptions/request")
async def request_subscription(
    payload: SubscriptionRequest,
    user: User = Depends(require_admin),
):
    plan_name = payload.plan.lower()

    if plan_name not in ENTERPRISE_PLANS:
        raise HTTPException(400, "Unknown plan.")

    if payload.billing_period not in {"monthly", "annual"}:
        raise HTTPException(400, "Invalid billing period.")

    plan = ENTERPRISE_PLANS[plan_name]

    amount = plan[
        "monthly_price"
        if payload.billing_period == "monthly"
        else "annual_price"
    ]

    return {
        "tenant_id": user.tenant_id,
        "plan": plan_name,
        "billing_period": payload.billing_period,
        "amount": amount,
        "currency": "USD",
        "implementation_fee": plan["implementation_fee"],
        "status": "quotation_requested",
    }


@app.get("/api/v1/subscriptions/current")
async def get_current_subscription(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Subscription)
        .where(Subscription.tenant_id == user.tenant_id)
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )

    subscription = result.scalar_one_or_none()

    if not subscription:
        return {"subscription": None}

    return {
        "id": subscription.id,
        "plan": subscription.plan,
        "status": subscription.status,
        "starts_at": subscription.starts_at,
        "ends_at": subscription.ends_at,
        }


class PaymentRequest(BaseModel):
    plan: str
    billing_period: str = "monthly"
    include_implementation: bool = False


@app.post("/api/v1/payments/request")
async def create_payment_request(
    payload: PaymentRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    plan_name = payload.plan.lower()

    if plan_name not in ENTERPRISE_PLANS:
        raise HTTPException(400, "Unknown plan.")

    if payload.billing_period not in {"monthly", "annual"}:
        raise HTTPException(400, "Invalid billing period.")

    plan = ENTERPRISE_PLANS[plan_name]

    amount = plan[
        "monthly_price"
        if payload.billing_period == "monthly"
        else "annual_price"
    ]

    if payload.include_implementation:
        amount += plan["implementation_fee"]

    payment = Payment(
        tenant_id=user.tenant_id,
        provider="manual",
        provider_reference=str(uuid.uuid4()),
        amount=amount,
        currency="USD",
        status="pending",
    )

    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "payment.requested",
        "payment",
        payment.id,
        {
            "plan": plan_name,
            "billing_period": payload.billing_period,
            "amount": amount,
        },
    )

    return {
        "payment_id": payment.id,
        "reference": payment.provider_reference,
        "amount": amount,
        "currency": "USD",
        "status": "pending",
    }


@app.get("/api/v1/payments")
async def list_payments(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    result = await db.execute(
        select(Payment)
        .where(Payment.tenant_id == user.tenant_id)
        .order_by(Payment.created_at.desc())
    )

    return [
        {
            "id": payment.id,
            "provider": payment.provider,
            "reference": payment.provider_reference,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": payment.status,
            "created_at": payment.created_at,
        }
        for payment in result.scalars().all()
    ]


@app.post("/api/v1/admin/payments/{payment_id}/verify")
async def verify_payment_manually(
    payment_id: str,
    verified_amount: int,
    verification_note: str,
    x_platform_admin_key: str = Header(default=""),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
):
    platform_key = os.getenv("PLATFORM_ADMIN_KEY", "")

    if not platform_key or not hmac.compare_digest(
        x_platform_admin_key, platform_key
    ):
        raise HTTPException(403, "Platform administrator verification required.")

    result = await db.execute(
        select(Payment).where(
            Payment.id == payment_id,
            Payment.tenant_id == user.tenant_id,
        )
    )

    payment = result.scalar_one_or_none()

    if not payment:
        raise HTTPException(404, "Payment not found.")

    if payment.status != "pending":
        raise HTTPException(409, "Payment is not pending.")

    if payment.amount != verified_amount:
        raise HTTPException(400, "Amount does not match payment request.")

    payment.status = "confirmed"

    await db.commit()

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "payment.manually_verified",
        "payment",
        payment.id,
        {"verification_note": verification_note},
    )

    return {
        "payment_id": payment.id,
        "status": "confirmed",
        "message": "Payment record updated.",
    }


SUPPORTED_CONNECTORS = {
    "google_drive": "Google Drive",
    "sharepoint": "Microsoft SharePoint",
    "onedrive": "Microsoft OneDrive",
    "slack": "Slack",
    "notion": "Notion",
    "confluence": "Confluence",
    "salesforce": "Salesforce",
    "hubspot": "HubSpot",
    "custom": "Custom connector",
}


class ConnectorDocumentInput(BaseModel):
    connector: str
    external_id: str
    filename: str
    content: str


@app.get("/api/v1/connectors")
async def get_connectors(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document.source)
        .where(Document.tenant_id == user.tenant_id)
        .distinct()
    )

    active_sources = set(result.scalars().all())

    return {
        "connectors": [
            {
                "id": connector_id,
                "name": connector_name,
                "status": (
                    "data_received"
                    if connector_id in active_sources
                    else "not_connected"
                ),
            }
            for connector_id, connector_name in SUPPORTED_CONNECTORS.items()
        ]
    }


@app.post("/api/v1/connectors/ingest")
async def ingest_connector_document(
    payload: ConnectorDocumentInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    connector_id = payload.connector.lower().strip()

    if connector_id not in SUPPORTED_CONNECTORS:
        raise HTTPException(400, "Unsupported connector.")

    content_hash = hashlib.sha256(
        payload.content.encode()
    ).hexdigest()

    duplicate_result = await db.execute(
        select(Document).where(
            Document.tenant_id == user.tenant_id,
            Document.source == connector_id,
            Document.text_hash == content_hash,
        ).limit(1)
    )

    duplicate = duplicate_result.scalar_one_or_none()

    if duplicate:
        return {
            "status": "already_ingested",
            "document_id": duplicate.id,
        }

    document_id = str(uuid.uuid4())
    filename = Path(payload.filename).name
    chunks = split_text(payload.content)

    document = Document(
        id=document_id,
        tenant_id=user.tenant_id,
        uploaded_by=user.id,
        filename=filename,
        content_type="text/plain",
        source=connector_id,
        extracted_text=payload.content,
        text_hash=content_hash,
    )

    db.add(document)
    await db.commit()

    try:
        await index_document_in_graph(
            document_id,
            user.tenant_id,
            filename,
            chunks,
        )

    except Exception:
        logger.exception("Connector graph indexing failed.")
        await db.delete(document)
        await db.commit()
        raise HTTPException(503, "Connector indexing failed.")

    await write_audit(
        db,
        user.tenant_id,
        user.id,
        "connector.document_ingested",
        "document",
        document_id,
        {
            "connector": connector_id,
            "external_id": payload.external_id,
            "filename": filename,
            "chunks": len(chunks),
        },
        request.client.host if request.client else "",
    )

    return {
        "status": "ingested",
        "document_id": document_id,
        "connector": connector_id,
        "filename": filename,
        "chunks_indexed": len(chunks),
            }
class WebsiteIngestInput(BaseModel):
    url: str = Field(min_length=8, max_length=1000)


class GoogleDriveSyncInput(BaseModel):
    code: str = Field(min_length=4)
    redirect_uri: str = Field(min_length=8)


@app.post("/api/v1/connectors/website/ingest")
async def ingest_website_url(
    payload: WebsiteIngestInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    url = payload.url.strip()
    if not url.startswith(("http://", "https://")) or any(
        b in url.lower() for b in ("localhost", "127.0.0.1", "169.254.", "10.", "192.168.")
    ):
        raise HTTPException(400, "Enter a valid public http:// or https:// URL.")

    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "EnterpriseGraphRAG/1.0"})
        if resp.status_code != 200:
            raise HTTPException(400, f"Website returned status {resp.status_code}.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, f"Could not fetch URL: {exc}")

    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", resp.text)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) < 40:
        raise HTTPException(400, "No readable text found on that webpage.")

    content_hash = hashlib.sha256(text.encode()).hexdigest()
    doc_id = str(uuid.uuid4())
    chunks = split_text(text)
    doc = Document(
        id=doc_id,
        tenant_id=user.tenant_id,
        uploaded_by=user.id,
        filename=url[:180],
        content_type="text/html",
        source="website",
        extracted_text=text[:150000],
        text_hash=content_hash,
    )
    db.add(doc)
    await db.commit()
    await index_document_in_graph(doc_id, user.tenant_id, url[:180], chunks)
    await write_audit(
        db, user.tenant_id, user.id, "connector.website_ingested", "document",
        doc_id, {"url": url, "chunks": len(chunks)},
        request.client.host if request.client else "",
    )
    return {"status": "ingested", "document_id": doc_id, "url": url, "chunks_indexed": len(chunks)}


@app.get("/api/v1/connectors/google-drive/auth-url")
async def google_drive_auth_url(
    redirect_uri: str,
    user: User = Depends(get_current_user),
):
    if not CLIENT_ID:
        raise HTTPException(503, "Google CLIENT_ID not configured.")
    params = urlencode({
        "client_id": CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/drive.readonly",
        "access_type": "offline",
        "prompt": "consent",
        "state": "gdrive_connect",
    })
    return {"auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{params}"}


@app.post("/api/v1/connectors/google-drive/sync")
async def google_drive_sync(
    payload: GoogleDriveSyncInput,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(503, "Google OAuth credentials not configured.")

    async with httpx.AsyncClient(timeout=25.0) as client:
        tok_resp = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": payload.code,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "redirect_uri": payload.redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if tok_resp.status_code != 200:
            raise HTTPException(400, f"Google Drive auth failed: {tok_resp.text}")
        access_token = tok_resp.json().get("access_token")
        if not access_token:
            raise HTTPException(400, "Missing Google Drive access token.")

        headers = {"Authorization": f"Bearer {access_token}"}
        list_resp = await client.get(
            "https://www.googleapis.com/drive/v3/files",
            headers=headers,
            params={
                "pageSize": 10,
                "q": "trashed = false and (mimeType='application/vnd.google-apps.document' or mimeType='application/pdf' or mimeType='text/plain' or mimeType='application/vnd.openxmlformats-officedocument.wordprocessingml.document')",
                "fields": "files(id,name,mimeType)",
            },
        )
        if list_resp.status_code != 200:
            raise HTTPException(400, f"Drive list failed: {list_resp.text}")
        files = list_resp.json().get("files", [])

        imported = []
        for f in files:
            fid, fname, mtype = f["id"], f["name"], f["mimeType"]
            try:
                if mtype == "application/vnd.google-apps.document":
                    dl = await client.get(f"https://www.googleapis.com/drive/v3/files/{fid}/export?mimeType=text/plain", headers=headers)
                    text = dl.text if dl.status_code == 200 else ""
                else:
                    dl = await client.get(f"https://www.googleapis.com/drive/v3/files/{fid}?alt=media", headers=headers)
                    if dl.status_code != 200:
                        continue
                    ext_name = fname if Path(fname).suffix else f"{fname}.pdf" if "pdf" in mtype else f"{fname}.txt"
                    text = extract_document_text(ext_name, dl.content)
                if not text or not text.strip():
                    continue
                content_hash = hashlib.sha256(text.encode()).hexdigest()
                doc_id = str(uuid.uuid4())
                chunks = split_text(text)
                doc = Document(
                    id=doc_id,
                    tenant_id=user.tenant_id,
                    uploaded_by=user.id,
                    filename=fname[:180],
                    content_type=mtype,
                    source="google_drive",
                    extracted_text=text[:150000],
                    text_hash=content_hash,
                )
                db.add(doc)
                await db.commit()
                await index_document_in_graph(doc_id, user.tenant_id, fname[:180], chunks)
                imported.append(fname)
            except Exception:
                continue

    await write_audit(
        db, user.tenant_id, user.id, "connector.google_drive_synced", "connector",
        "google_drive", {"imported_count": len(imported)},
        request.client.host if request.client else "",
    )
    return {"status": "synced", "imported_count": len(imported), "files": imported}
    


@app.get("/api/v1/dashboard")
async def dashboard(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document_count = await db.scalar(
        select(func.count(Document.id)).where(
            Document.tenant_id == user.tenant_id
        )
    )

    user_count = await db.scalar(
        select(func.count(User.id)).where(
            User.tenant_id == user.tenant_id
        )
    )

    audit_count = await db.scalar(
        select(func.count(AuditEvent.id)).where(
            AuditEvent.tenant_id == user.tenant_id
        )
    )

    return {
        "backend_url": BACKEND_PUBLIC_URL,
        "tenant_id": user.tenant_id,
        "metrics": {
            "documents": document_count or 0,
            "users": user_count or 0,
            "audit_events": audit_count or 0,
        },
        "generated_at": utc_now(),
    }


@app.get("/api/v1/usage")
async def usage(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    documents = await db.scalar(
        select(func.count(Document.id)).where(
            Document.tenant_id == user.tenant_id
        )
    )

    members = await db.scalar(
        select(func.count(User.id)).where(
            User.tenant_id == user.tenant_id
        )
    )

    result = await db.execute(
        select(Subscription)
        .where(Subscription.tenant_id == user.tenant_id)
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )

    subscription = result.scalar_one_or_none()
    plan_name = subscription.plan if subscription else "free"
    plan = ENTERPRISE_PLANS.get(plan_name)

    return {
        "plan": plan_name,
        "usage": {
            "documents": documents or 0,
            "members": members or 0,
        },
        "limits": (
            {
                "documents": plan["included_documents"],
                "members": plan["included_users"],
            }
            if plan else None
        ),
    }


@app.get("/api/v1/mcp/tools")
async def mcp_tools(
    user: User = Depends(get_current_user),
):
    return {
        "server_name": "EnterpriseKnowledgeHub",
        "backend_url": BACKEND_PUBLIC_URL,
        "tools": [
            {
                "name": "search_enterprise_documents",
                "method": "POST",
                "endpoint": "/api/v1/search",
            },
            {
                "name": "list_enterprise_documents",
                "method": "GET",
                "endpoint": "/api/v1/documents",
            },
            {
                "name": "explore_knowledge_graph",
                "method": "GET",
                "endpoint": "/api/v1/graph/explore/{document_id}",
            },
        ],
        "note": "This endpoint describes available tools; it is not itself a running MCP protocol server.",
    }


@app.get("/api/v1/system/status")
async def system_status(
    user: User = Depends(require_admin),
):
    status = {
        "api": "online",
        "postgresql": "offline",
        "neo4j": "offline",
    }

    try:
        async with engine.connect() as connection:
            await connection.execute(select(1))
        status["postgresql"] = "online"
    except Exception:
        logger.exception("PostgreSQL health check failed.")

    try:
        await neo4j_driver.verify_connectivity()
        status["neo4j"] = "online"
    except Exception:
        logger.exception("Neo4j health check failed.")

    healthy = (
        status["postgresql"] == "online"
        and status["neo4j"] == "online"
    )

    return {
        "backend_url": BACKEND_PUBLIC_URL,
        "overall_status": "healthy" if healthy else "degraded",
        "services": status,
        "checked_at": utc_now(),
    }


@app.get("/api/v1/health")
async def detailed_health():
    status = {
        "api": "online",
        "postgresql": "offline",
        "neo4j": "offline",
    }

    try:
        async with engine.connect() as connection:
            await connection.execute(select(1))
        status["postgresql"] = "online"
    except Exception:
        logger.exception("PostgreSQL health check failed.")

    try:
        await neo4j_driver.verify_connectivity()
        status["neo4j"] = "online"
    except Exception:
        logger.exception("Neo4j health check failed.")

    healthy = (
        status["postgresql"] == "online"
        and status["neo4j"] == "online"
    )

    return {
        "backend_url": BACKEND_PUBLIC_URL,
        "status": "healthy" if healthy else "degraded",
        "services": status,
    }
    # ============================================================
# DEDICATED ENTERPRISE AI CHAT (NVIDIA NIM)
# ============================================================

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct").strip()
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").strip().rstrip("/")


class ChatMessageItem(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessageItem] = Field(default_factory=list)
    max_sources: int = Field(default=6, ge=1, le=15)


@app.get("/api/v1/chat/providers")
async def list_chat_providers(user: User = Depends(get_current_user)):
    return {
        "configured": bool(NVIDIA_API_KEY),
        "providers": (
            [{"id": "nvidia", "name": "NVIDIA NIM", "model": NVIDIA_MODEL}]
            if NVIDIA_API_KEY else []
        ),
    }


@app.post("/api/v1/chat")
async def enterprise_ai_chat(
    payload: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not NVIDIA_API_KEY:
        raise HTTPException(503, "Missing NVIDIA_API_KEY in Render Environment.")

    terms = [t.lower() for t in re.findall(r"[a-zA-Z0-9_]{3,}", payload.message)]
    candidates = []

    try:
        async with neo4j_driver.session(database=NEO4J_DATABASE) as session:
            result = await session.run(
                """
                MATCH (d:Document {tenant_id: $tenant_id})-[:HAS_CHUNK]->(c:DocumentChunk {tenant_id: $tenant_id})
                RETURN d.id AS document_id, d.filename AS filename, c.chunk_index AS chunk_index, c.text AS text
                LIMIT 200
                """,
                tenant_id=user.tenant_id,
            )
            for rec in await result.data():
                text = (rec.get("text") or "").strip()
                if not text:
                    continue
                lowered = f"{rec.get('filename', '')} {text}".lower()
                score = sum(3 + min(lowered.count(t), 5) for t in terms if t in lowered)
                candidates.append({
                    "document_id": rec.get("document_id", ""),
                    "filename": rec.get("filename", "Document"),
                    "chunk_index": rec.get("chunk_index", 0),
                    "snippet": text[:1200],
                    "score": score,
                })
    except Exception:
        logger.exception("Neo4j retrieval failed, falling back to PostgreSQL.")

    if not candidates:
        res = await db.execute(
            select(Document).where(Document.tenant_id == user.tenant_id).order_by(Document.created_at.desc()).limit(50)
        )
        for doc in res.scalars().all():
            for idx, chunk in enumerate(split_text(doc.extracted_text or "")[:5]):
                lowered = f"{doc.filename} {chunk}".lower()
                score = sum(3 + min(lowered.count(t), 5) for t in terms if t in lowered)
                candidates.append({
                    "document_id": doc.id,
                    "filename": doc.filename,
                    "chunk_index": idx,
                    "snippet": chunk[:1200],
                    "score": score,
                })

    candidates.sort(key=lambda x: x["score"], reverse=True)
    sources = [c for c in candidates if c["score"] > 0][:payload.max_sources] or candidates[:payload.max_sources]

    context_text = (
        "\n\n---\n\n".join(f"[{s['filename']} | chunk {s['chunk_index']}]\n{s['snippet']}" for s in sources)
        if sources else "No documents uploaded in this workspace yet."
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are an enterprise knowledge assistant. Answer clearly using the organization's "
                "document excerpts below and cite filenames. If the answer is not in the documents, say so clearly.\n\n"
                f"DOCUMENT CONTEXT:\n{context_text}"
            ),
        },
        *[{"role": m.role, "content": m.content} for m in payload.history[-10:]],
        {"role": "user", "content": payload.message},
    ]

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{NVIDIA_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {NVIDIA_API_KEY}", "Content-Type": "application/json"},
            json={"model": NVIDIA_MODEL, "messages": messages, "temperature": 0.2, "max_tokens": 1500},
        )

    if resp.status_code != 200:
        raise HTTPException(502, f"NVIDIA AI error ({resp.status_code}): {resp.text[:300]}")

    answer = resp.json()["choices"][0]["message"]["content"].strip()

    await write_audit(
        db, user.tenant_id, user.id, "assistant.chat", "chat",
        details={"model": NVIDIA_MODEL, "sources_used": len(sources)},
        ip_address=request.client.host if request.client else "",
    )

    return {
        "answer": answer,
        "provider": "NVIDIA NIM",
        "model": NVIDIA_MODEL,
        "sources": [{k: v for k, v in s.items() if k != "score"} for s in sources],
    }
    


# UVICORN APPLICATION STARTUP
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "Main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "10000")),
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
