"""文件模块路由:上传、列表、下载、删除(全部需要认证)。"""
import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models
from ..config import settings
from ..database import get_db
from ..deps import get_current_user_id

router = APIRouter(prefix="/api/files", tags=["文件模块"])


@router.post("/upload", status_code=201, summary="上传文件")
async def upload(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    filename = file.filename or ""
    if not filename:
        raise HTTPException(status_code=400, detail={"code": "EMPTY_FILENAME", "message": "文件名不能为空"})
    if len(filename) > 255:
        raise HTTPException(status_code=400, detail={"code": "FILENAME_TOO_LONG", "message": "文件名不能超过 255 个字符"})

    content = await file.read(settings.MAX_FILE_SIZE + 1)
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail={
            "code": "FILE_TOO_LARGE",
            "message": f"文件超过大小限制 {settings.MAX_FILE_SIZE // (1024 * 1024)}MB",
        })
    if len(content) == 0:
        raise HTTPException(status_code=400, detail={"code": "EMPTY_FILE", "message": "文件内容为空,不允许上传空文件"})

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    # 落盘使用随机名,避免原始文件名带来的路径穿越/重名问题
    storage_name = f"{uuid.uuid4().hex}{os.path.splitext(filename)[-1]}"
    storage_path = os.path.join(settings.UPLOAD_DIR, storage_name)
    with open(storage_path, "wb") as f:
        f.write(content)

    meta = models.FileMeta(user_id=user_id, filename=filename, size=len(content), storage_path=storage_path)
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return {"code": 0, "message": "上传成功", "data": {"file_id": meta.id, "filename": meta.filename, "size": meta.size}}


@router.get("/list", summary="文件列表")
def list_files(user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    rows = db.query(models.FileMeta).filter(models.FileMeta.user_id == user_id).all()
    return {"code": 0, "message": "ok", "data": [
        {"file_id": r.id, "filename": r.filename, "size": r.size, "created_at": str(r.created_at)} for r in rows
    ]}


@router.get("/download/{file_id}", summary="下载文件")
def download(file_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    row = db.query(models.FileMeta).filter(models.FileMeta.id == file_id).first()
    if not row:
        raise HTTPException(status_code=404, detail={"code": "FILE_NOT_FOUND", "message": "文件不存在"})
    if row.user_id != user_id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "无权访问该文件"})
    if not os.path.exists(row.storage_path):
        raise HTTPException(status_code=500, detail={"code": "FILE_LOST", "message": "文件在磁盘上丢失"})
    return FileResponse(row.storage_path, filename=row.filename)


@router.delete("/{file_id}", summary="删除文件")
def delete(file_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    row = db.query(models.FileMeta).filter(models.FileMeta.id == file_id).first()
    if not row:
        raise HTTPException(status_code=404, detail={"code": "FILE_NOT_FOUND", "message": "文件不存在"})
    if row.user_id != user_id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "无权删除该文件"})
    if os.path.exists(row.storage_path):
        os.remove(row.storage_path)   # 磁盘文件与库记录同步清理
    db.delete(row)
    db.commit()
    return {"code": 0, "message": "删除成功", "data": {"file_id": file_id}}
