import os
import json
import io
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db

router = APIRouter(prefix="/api/drive", tags=["drive"])

DATA_DIR = "data"
TOKEN_PATH = os.path.join(DATA_DIR, "google_token.json")
CREDS_PATH = os.path.join(DATA_DIR, "google_credentials.json")
SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _get_creds():
    if not os.path.exists(TOKEN_PATH):
        return None
    try:
        from google.oauth2.credentials import Credentials
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        if creds and creds.valid:
            return creds
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            creds.refresh(Request())
            with open(TOKEN_PATH, "w") as f:
                f.write(creds.to_json())
            return creds
    except Exception:
        pass
    return None


def _get_service():
    creds = _get_creds()
    if not creds:
        raise HTTPException(401, "Not authenticated with Google Drive. Complete OAuth flow first.")
    from googleapiclient.discovery import build
    return build("drive", "v3", credentials=creds)


@router.get("/status")
def drive_status():
    creds = _get_creds()
    return {"connected": creds is not None, "credentials_file_exists": os.path.exists(CREDS_PATH)}


@router.get("/auth-url")
def get_auth_url():
    if not os.path.exists(CREDS_PATH):
        raise HTTPException(400, "Place your Google OAuth credentials JSON at data/google_credentials.json first")
    try:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_secrets_file(CREDS_PATH, scopes=SCOPES, redirect_uri="urn:ietf:wg:oauth:2.0:oob")
        auth_url, _ = flow.authorization_url(prompt="consent")
        return {"auth_url": auth_url}
    except Exception as e:
        raise HTTPException(500, f"Failed to generate auth URL: {e}")


class AuthCallback(BaseModel):
    code: str


@router.post("/callback")
def auth_callback(data: AuthCallback):
    if not os.path.exists(CREDS_PATH):
        raise HTTPException(400, "Credentials file not found")
    try:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_secrets_file(CREDS_PATH, scopes=SCOPES, redirect_uri="urn:ietf:wg:oauth:2.0:oob")
        flow.fetch_token(code=data.code)
        creds = flow.credentials
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())
        return {"success": True}
    except Exception as e:
        raise HTTPException(400, f"Auth failed: {e}")


@router.get("/files")
def list_files(folder_id: str = "root", db: Session = Depends(get_db)):
    service = _get_service()
    query = f"'{folder_id}' in parents and trashed = false"
    results = service.files().list(q=query, pageSize=50, fields="files(id, name, mimeType, size, modifiedTime)").execute()
    files = results.get("files", [])
    return [{"id": f["id"], "name": f["name"], "type": f["mimeType"], "size": f.get("size"), "modified": f.get("modifiedTime")} for f in files]


@router.post("/import/{file_id}")
def import_from_drive(file_id: str, db: Session = Depends(get_db)):
    service = _get_service()
    meta = service.files().get(fileId=file_id, fields="name, mimeType").execute()
    name = meta["name"]
    content = service.files().get_media(fileId=file_id).execute()
    # Save temporarily and return for the CSV import flow
    tmp_path = os.path.join(DATA_DIR, f"drive_import_{name}")
    with open(tmp_path, "wb") as f:
        f.write(content)
    return {"filename": name, "temp_path": tmp_path, "size": len(content)}


@router.post("/backup")
def backup_to_drive(db: Session = Depends(get_db)):
    service = _get_service()
    db_path = os.path.join(DATA_DIR, "finance.db")
    if not os.path.exists(db_path):
        raise HTTPException(400, "No database to backup")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"finance_backup_{timestamp}.db"
    from googleapiclient.http import MediaFileUpload
    media = MediaFileUpload(db_path, mimetype="application/x-sqlite3")
    file_meta = {"name": backup_name}
    uploaded = service.files().create(body=file_meta, media_body=media, fields="id, name").execute()
    return {"file_id": uploaded["id"], "name": uploaded["name"], "timestamp": timestamp}



# === Drive Feed: Watch a folder and auto-import new files ===

from app.models import DriveFeedConfig, DriveFeedLog


class FeedSetup(BaseModel):
    folder_id: str
    folder_name: str = ""
    auto_import: bool = False
    default_type: str = "expense"


@router.post("/feed/setup")
def setup_feed(data: FeedSetup, db: Session = Depends(get_db)):
    existing = db.query(DriveFeedConfig).filter(DriveFeedConfig.folder_id == data.folder_id, DriveFeedConfig.is_active).first()
    if existing:
        return {"id": existing.id, "message": "Feed already exists"}
    feed = DriveFeedConfig(**data.model_dump())
    db.add(feed)
    db.commit()
    db.refresh(feed)
    return {"id": feed.id, "folder_id": feed.folder_id, "folder_name": feed.folder_name}


@router.get("/feed/list")
def list_feeds(db: Session = Depends(get_db)):
    feeds = db.query(DriveFeedConfig).filter(DriveFeedConfig.is_active).all()
    return [{"id": f.id, "folder_id": f.folder_id, "folder_name": f.folder_name, "auto_import": f.auto_import, "default_type": f.default_type} for f in feeds]


@router.delete("/feed/{feed_id}", status_code=204)
def remove_feed(feed_id: int, db: Session = Depends(get_db)):
    feed = db.get(DriveFeedConfig, feed_id)
    if not feed:
        raise HTTPException(404, "Feed not found")
    feed.is_active = False
    db.commit()


@router.post("/feed/{feed_id}/scan")
def scan_feed(feed_id: int, db: Session = Depends(get_db)):
    """Scan a watched Drive folder for new CSV/XLSX files not yet processed"""
    feed = db.get(DriveFeedConfig, feed_id)
    if not feed:
        raise HTTPException(404, "Feed not found")
    service = _get_service()
    query = f"'{feed.folder_id}' in parents and trashed = false and (mimeType='text/csv' or mimeType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' or mimeType='application/vnd.ms-excel' or name contains '.csv' or name contains '.xlsx')"
    results = service.files().list(q=query, pageSize=100, fields="files(id, name, mimeType, modifiedTime)").execute()
    files = results.get("files", [])
    already = {log.file_id for log in db.query(DriveFeedLog).filter(DriveFeedLog.feed_id == feed_id).all()}
    new_files = [f for f in files if f["id"] not in already]
    return {"feed_id": feed_id, "total_in_folder": len(files), "new_files": len(new_files),
            "files": [{"id": f["id"], "name": f["name"], "modified": f.get("modifiedTime")} for f in new_files]}


@router.post("/feed/{feed_id}/import-all")
def import_all_new(feed_id: int, db: Session = Depends(get_db)):
    """Download and import all new files from a watched folder"""
    feed = db.get(DriveFeedConfig, feed_id)
    if not feed:
        raise HTTPException(404, "Feed not found")
    scan = scan_feed(feed_id, db)
    service = _get_service()
    results = []
    for f in scan["files"]:
        try:
            content = service.files().get_media(fileId=f["id"]).execute()
            tmp = os.path.join(DATA_DIR, f"feed_{f['name']}")
            with open(tmp, "wb") as fh:
                fh.write(content)
            log = DriveFeedLog(feed_id=feed_id, file_id=f["id"], file_name=f["name"], status="imported")
            db.add(log)
            results.append({"file": f["name"], "status": "downloaded", "path": tmp})
        except Exception as e:
            log = DriveFeedLog(feed_id=feed_id, file_id=f["id"], file_name=f["name"], status="error", error_message=str(e)[:500])
            db.add(log)
            results.append({"file": f["name"], "status": "error", "error": str(e)[:200]})
    db.commit()
    return {"feed_id": feed_id, "processed": len(results), "results": results}


@router.get("/feed/{feed_id}/history")
def feed_history(feed_id: int, db: Session = Depends(get_db)):
    logs = db.query(DriveFeedLog).filter(DriveFeedLog.feed_id == feed_id).order_by(DriveFeedLog.processed_at.desc()).all()
    return [{"id": l.id, "file_id": l.file_id, "file_name": l.file_name, "status": l.status, "error": l.error_message, "processed_at": l.processed_at.isoformat() if l.processed_at else None} for l in logs]
