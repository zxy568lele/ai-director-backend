"""
数据导入导出路由
"""
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Optional
import json
from pathlib import Path

from storage import export_project_data, import_project_data

router = APIRouter()


class ImportRequest(BaseModel):
    data: dict
    merge: bool = False


@router.get("/export/{project_id}")
async def export_project(project_id: str):
    """导出项目数据为 JSON"""
    data = export_project_data(project_id)
    
    if not data:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    return JSONResponse(
        content=data,
        headers={
            "Content-Disposition": f"attachment; filename=project_{project_id}.json"
        }
    )


@router.post("/import")
async def import_project(request: ImportRequest):
    """导入项目数据"""
    try:
        new_id = import_project_data(request.data, request.merge)
        return {"success": True, "project_id": new_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传文件（图片、JSON等）"""
    # 检查文件类型
    allowed_types = [
        "image/jpeg", "image/png", "image/gif", "image/webp",
        "application/json",
    ]
    
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file.content_type}"
        )
    
    # 保存文件
    from services.image_analyzer import get_image_upload_dir
    import uuid
    
    upload_dir = get_image_upload_dir()
    ext = Path(file.filename).suffix if file.filename else ".bin"
    file_name = f"{uuid.uuid4().hex}{ext}"
    file_path = upload_dir / file_name
    
    content = await file.read()
    file_path.write_bytes(content)
    
    return {
        "success": True,
        "file_name": file_name,
        "file_path": str(file_path),
        "original_name": file.filename,
        "size": len(content),
        "content_type": file.content_type,
    }


@router.post("/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    """上传图片并分析风格"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传图片文件")
    
    content = await file.read()
    
    from services.image_analyzer import upload_and_analyze_image
    
    result = await upload_and_analyze_image(
        file_content=content,
        original_name=file.filename or "image.jpg",
        image_type="style_reference",
    )
    
    return result
