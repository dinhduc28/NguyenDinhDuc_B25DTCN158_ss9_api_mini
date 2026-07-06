from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI()

tasks_db = [
    {
        "id": 1, 
        "title": "Thiet ke database Shop AI", 
        "description": "Xay dung bang va toi uu index", 
        "assignee": "QuyDev", 
        "priority": 1, 
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2, 
        "title": "Code bo API Authen", 
        "description": "Trien khai filter verify JWT token", 
        "assignee": "FixerQ", 
        "priority": 2, 
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(..., min_length=1)

def create_unified_response(status_code, message, data, error, path):
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    
    envelope = {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": timestamp_str,
        "path": path
    }
    return JSONResponse(status_code=status_code, content=envelope)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return create_unified_response(
        422,
        "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        None,
        "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        request.url.path
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_detail = str(exc.detail)
    msg = "Có lỗi xảy ra!"
    if ": " in error_detail:
        parts = error_detail.split(": ")
        msg = "Lỗi: " + parts[1]
        
    return create_unified_response(
        exc.status_code,
        msg,
        None,
        error_detail,
        request.url.path
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return create_unified_response(
        500,
        "Lỗi hệ thống nghiêm trọng, vui lòng liên hệ quản trị viên!",
        None,
        "ERR-SYS-500: Internal Server Error unhandled exception occur.",
        request.url.path
    )

def calculate_team_metrics():
    total_tasks = len(tasks_db)
    if total_tasks == 0:
        return (0, 0, 0.0)
    
    completed_tasks = 0
    for task in tasks_db:
        if task["status"] == "done":
            completed_tasks = completed_tasks + 1
            
    rate = (completed_tasks / total_tasks) * 100
    completion_rate_percentage = round(rate, 1)
    
    return (total_tasks, completed_tasks, completion_rate_percentage)

@app.get("/tasks")
async def get_all_tasks(request: Request, status: Optional[str] = None):
    if status is not None:
        filtered_tasks = []
        for task in tasks_db:
            if task["status"] == status:
                filtered_tasks.append(task)
        return create_unified_response(200, "Lấy danh sách công việc thành công!", filtered_tasks, None, request.url.path)
    
    return create_unified_response(200, "Lấy danh sách công việc thành công!", tasks_db, None, request.url.path)

@app.post("/tasks")
async def create_task(request: Request, task_in: TaskCreateSchema):
    title_exists = False
    for task in tasks_db:
        if task["title"].strip().lower() == task_in.title.strip().lower():
            title_exists = True
            break
            
    if title_exists == True:
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
        )

    max_id = 0
    for task in tasks_db:
        if task["id"] > max_id:
            max_id = task["id"]
    new_id = max_id + 1

    now = datetime.now()
    created_at_str = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": created_at_str
    }
    tasks_db.append(new_task)

    return create_unified_response(201, "Khởi tạo công việc mới thành công!", new_task, None, request.url.path)

@app.put("/tasks/{task_id}")
async def update_task_status(request: Request, task_id: int, status_in: TaskStatusUpdateSchema):
    target_task = None
    for task in tasks_db:
        if task["id"] == task_id:
            target_task = task
            break

    if target_task is None:
        raise HTTPException(
            status_code=404,
            detail="ERR-TASK-03: Task not found: Target resource identification does not exist."
        )

    if target_task["status"] == "done":
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-04: Process roll-back block: Completed tasks cannot transition back."
        )

    target_task["status"] = status_in.status

    return create_unified_response(200, "Cập nhật tiến độ công việc thành công!", target_task, None, request.url.path)

@app.get("/tasks/analytics/dashboard")
async def get_dashboard_analytics(request: Request):
    metrics = calculate_team_metrics()
    
    analytics_data = {
        "total_tasks": metrics[0],
        "completed_tasks": metrics[1],
        "completion_rate_percentage": metrics[2]
    }

    return create_unified_response(200, "Lấy số liệu thống kê hiệu suất nhóm thành công!", analytics_data, None, request.url.path)