import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from firebase_db import todos_collection
from schemas import TodoCreate, TodoResponse, TodoStatus, TodoUpdate

VALID_STATUSES: set[str] = {"pending", "inprogress", "completed"}


def _get_allowed_origins() -> list[str]:
    raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:4200")
    return [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]


app = FastAPI(title="Todo Practice API (Firestore)", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def resolve_status(data: dict) -> TodoStatus:
    raw_status = data.get("status")
    if raw_status in VALID_STATUSES:
        return raw_status
    return "completed" if data.get("completed", False) else "pending"


def serialize_doc(doc) -> dict:
    data = doc.to_dict() or {}
    todo_status = resolve_status(data)
    return {
        "id": doc.id,
        "title": data.get("title", ""),
        "description": data.get("description", ""),
        "priority": data.get("priority", "medium"),
        "status": todo_status,
        "completed": todo_status == "completed",
        "createdAt": data.get("createdAt"),
        "updatedAt": data.get("updatedAt"),
    }


@app.get("/")
def health_check():
    return {"status": "ok", "docs": "/docs"}


@app.get("/todos", response_model=list[TodoResponse])
def get_todos(
    todo_status: Optional[TodoStatus] = Query(default=None, alias="status"),
    completed: Optional[bool] = None,
):
    docs = [serialize_doc(doc) for doc in todos_collection.stream()]

    if todo_status is not None:
        docs = [item for item in docs if item["status"] == todo_status]
    if completed is not None:
        docs = [item for item in docs if item["completed"] == completed]

    docs.sort(key=lambda item: item["createdAt"], reverse=True)
    return docs


@app.post("/todos", response_model=TodoResponse, status_code=status.HTTP_201_CREATED)
def create_todo(payload: TodoCreate):
    now = utc_now()
    doc_ref = todos_collection.document()  # Auto-generates a unique Firestore ID

    todo_data = {
        "title": payload.title,
        "description": payload.description,
        "priority": payload.priority,
        "status": payload.status,
        "completed": payload.status == "completed",
        "createdAt": now,
        "updatedAt": now,
    }
    doc_ref.set(todo_data)

    return {"id": doc_ref.id, **todo_data}


@app.patch("/todos/{todo_id}", response_model=TodoResponse)
@app.put("/todos/{todo_id}", response_model=TodoResponse)
def edit_todo(todo_id: str, payload: TodoUpdate):
    doc_ref = todos_collection.document(todo_id)
    snapshot = doc_ref.get()

    if not snapshot.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with id '{todo_id}' not found",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return serialize_doc(snapshot)

    if "status" in updates:
        updates["completed"] = updates["status"] == "completed"
    elif "completed" in updates:
        updates["status"] = "completed" if updates["completed"] else "pending"

    updates["updatedAt"] = utc_now()
    doc_ref.update(updates)

    updated_snapshot = doc_ref.get()
    return serialize_doc(updated_snapshot)


@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: str):
    doc_ref = todos_collection.document(todo_id)
    snapshot = doc_ref.get()

    if not snapshot.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with id '{todo_id}' not found",
        )

    doc_ref.delete()
