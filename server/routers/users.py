"""用户模块路由:注册、登录。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api", tags=["用户模块"])


@router.post("/register", status_code=201, summary="注册")
def register(req: schemas.RegisterRequest, db: Session = Depends(get_db)):
    exists = db.query(models.User).filter(models.User.username == req.username).first()
    if exists:
        raise HTTPException(status_code=409, detail={"code": "USER_EXISTS", "message": "用户名已存在"})
    user = models.User(username=req.username, password_hash=hash_password(req.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"code": 0, "message": "注册成功", "data": {"user_id": user.id, "username": user.username}}


@router.post("/login", summary="登录")
def login(req: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        # 统一 401:不区分"用户不存在"与"密码错误",防止撞库探测
        raise HTTPException(status_code=401, detail={"code": "BAD_CREDENTIALS", "message": "用户名或密码错误"})
    return {
        "code": 0,
        "message": "登录成功",
        "data": {"token": create_token(user.id), "user_id": user.id},
    }
