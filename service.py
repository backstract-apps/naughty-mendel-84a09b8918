from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_enrollments(
    request: Request,
    db: Session,
):

    query = db.query(models.Enrollments)

    enrollments_all = query.all()
    enrollments_all = (
        [new_data.to_dict() for new_data in enrollments_all]
        if enrollments_all
        else enrollments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_all": enrollments_all},
    }
    return res


async def get_enrollments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))

    enrollments_one = query.first()

    enrollments_one = (
        (
            enrollments_one.to_dict()
            if hasattr(enrollments_one, "to_dict")
            else vars(enrollments_one)
        )
        if enrollments_one
        else enrollments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_one": enrollments_one},
    }
    return res


async def post_enrollments(
    request: Request,
    db: Session,
    raw_data: schemas.PostEnrollments,
):
    student_id: uuid.UUID = raw_data.student_id
    course_id: uuid.UUID = raw_data.course_id
    enrolled_at: datetime.datetime = raw_data.enrolled_at

    record_to_be_added = {
        "course_id": course_id,
        "student_id": student_id,
        "enrolled_at": enrolled_at,
    }
    new_enrollments = models.Enrollments(**record_to_be_added)
    db.add(new_enrollments)
    db.commit()
    db.refresh(new_enrollments)
    enrollments_inserted_record = new_enrollments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_inserted_record": enrollments_inserted_record},
    }
    return res


async def put_enrollments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEnrollmentsId,
):
    id: uuid.UUID = raw_data.id
    student_id: uuid.UUID = raw_data.student_id
    course_id: uuid.UUID = raw_data.course_id
    enrolled_at: datetime.datetime = raw_data.enrolled_at

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))
    enrollments_edited_record = query.first()

    if enrollments_edited_record:
        for key, value in {
            "id": id,
            "course_id": course_id,
            "student_id": student_id,
            "enrolled_at": enrolled_at,
        }.items():
            setattr(enrollments_edited_record, key, value)

        db.commit()

        db.refresh(enrollments_edited_record)

        enrollments_edited_record = (
            enrollments_edited_record.to_dict()
            if hasattr(enrollments_edited_record, "to_dict")
            else vars(enrollments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_edited_record": enrollments_edited_record},
    }
    return res


async def delete_enrollments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Enrollments)
    query = query.filter(and_(models.Enrollments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        enrollments_deleted = record_to_delete.to_dict()
    else:
        enrollments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"enrollments_deleted": enrollments_deleted},
    }
    return res


async def get_courses(
    request: Request,
    db: Session,
):

    query = db.query(models.Courses)

    courses_all = query.all()
    courses_all = (
        [new_data.to_dict() for new_data in courses_all] if courses_all else courses_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_all": courses_all},
    }
    return res


async def get_courses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))

    courses_one = query.first()

    courses_one = (
        (
            courses_one.to_dict()
            if hasattr(courses_one, "to_dict")
            else vars(courses_one)
        )
        if courses_one
        else courses_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_one": courses_one},
    }
    return res


async def post_courses(
    request: Request,
    db: Session,
    raw_data: schemas.PostCourses,
):
    title: str = raw_data.title
    description: str = raw_data.description
    teacher_id: uuid.UUID = raw_data.teacher_id
    created_at: datetime.datetime = raw_data.created_at

    record_to_be_added = {
        "title": title,
        "created_at": created_at,
        "teacher_id": teacher_id,
        "description": description,
    }
    new_courses = models.Courses(**record_to_be_added)
    db.add(new_courses)
    db.commit()
    db.refresh(new_courses)
    courses_inserted_record = new_courses.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_inserted_record": courses_inserted_record},
    }
    return res


async def put_courses_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCoursesId,
):
    id: uuid.UUID = raw_data.id
    title: str = raw_data.title
    description: str = raw_data.description
    teacher_id: uuid.UUID = raw_data.teacher_id
    created_at: datetime.datetime = raw_data.created_at

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))
    courses_edited_record = query.first()

    if courses_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "created_at": created_at,
            "teacher_id": teacher_id,
            "description": description,
        }.items():
            setattr(courses_edited_record, key, value)

        db.commit()

        db.refresh(courses_edited_record)

        courses_edited_record = (
            courses_edited_record.to_dict()
            if hasattr(courses_edited_record, "to_dict")
            else vars(courses_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_edited_record": courses_edited_record},
    }
    return res


async def delete_courses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Courses)
    query = query.filter(and_(models.Courses.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        courses_deleted = record_to_delete.to_dict()
    else:
        courses_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"courses_deleted": courses_deleted},
    }
    return res


async def get_assignments(
    request: Request,
    db: Session,
):

    query = db.query(models.Assignments)

    assignments_all = query.all()
    assignments_all = (
        [new_data.to_dict() for new_data in assignments_all]
        if assignments_all
        else assignments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"assignments_all": assignments_all},
    }
    return res


async def get_assignments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Assignments)
    query = query.filter(and_(models.Assignments.id == id))

    assignments_one = query.first()

    assignments_one = (
        (
            assignments_one.to_dict()
            if hasattr(assignments_one, "to_dict")
            else vars(assignments_one)
        )
        if assignments_one
        else assignments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"assignments_one": assignments_one},
    }
    return res


async def post_assignments(
    request: Request,
    db: Session,
    raw_data: schemas.PostAssignments,
):
    course_id: uuid.UUID = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date: datetime.datetime = raw_data.due_date
    total_marks: Union[int, float] = raw_data.total_marks
    created_at: datetime.datetime = raw_data.created_at

    record_to_be_added = {
        "title": title,
        "due_date": due_date,
        "course_id": course_id,
        "created_at": created_at,
        "description": description,
        "total_marks": total_marks,
    }
    new_assignments = models.Assignments(**record_to_be_added)
    db.add(new_assignments)
    db.commit()
    db.refresh(new_assignments)
    assignments_inserted_record = new_assignments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"assignments_inserted_record": assignments_inserted_record},
    }
    return res


async def put_assignments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAssignmentsId,
):
    id: uuid.UUID = raw_data.id
    course_id: uuid.UUID = raw_data.course_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date: datetime.datetime = raw_data.due_date
    total_marks: Union[int, float] = raw_data.total_marks
    created_at: datetime.datetime = raw_data.created_at

    query = db.query(models.Assignments)
    query = query.filter(and_(models.Assignments.id == id))
    assignments_edited_record = query.first()

    if assignments_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "due_date": due_date,
            "course_id": course_id,
            "created_at": created_at,
            "description": description,
            "total_marks": total_marks,
        }.items():
            setattr(assignments_edited_record, key, value)

        db.commit()

        db.refresh(assignments_edited_record)

        assignments_edited_record = (
            assignments_edited_record.to_dict()
            if hasattr(assignments_edited_record, "to_dict")
            else vars(assignments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"assignments_edited_record": assignments_edited_record},
    }
    return res


async def delete_assignments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Assignments)
    query = query.filter(and_(models.Assignments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        assignments_deleted = record_to_delete.to_dict()
    else:
        assignments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"assignments_deleted": assignments_deleted},
    }
    return res


async def get_grades(
    request: Request,
    db: Session,
):

    query = db.query(models.Grades)

    grades_all = query.all()
    grades_all = (
        [new_data.to_dict() for new_data in grades_all] if grades_all else grades_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"grades_all": grades_all},
    }
    return res


async def get_grades_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Grades)
    query = query.filter(and_(models.Grades.id == id))

    grades_one = query.first()

    grades_one = (
        (grades_one.to_dict() if hasattr(grades_one, "to_dict") else vars(grades_one))
        if grades_one
        else grades_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"grades_one": grades_one},
    }
    return res


async def post_grades(
    request: Request,
    db: Session,
    raw_data: schemas.PostGrades,
):
    submission_id: uuid.UUID = raw_data.submission_id
    marks: Union[int, float] = raw_data.marks
    feedback: str = raw_data.feedback
    graded_by: uuid.UUID = raw_data.graded_by
    graded_at: datetime.datetime = raw_data.graded_at

    record_to_be_added = {
        "marks": marks,
        "feedback": feedback,
        "graded_at": graded_at,
        "graded_by": graded_by,
        "submission_id": submission_id,
    }
    new_grades = models.Grades(**record_to_be_added)
    db.add(new_grades)
    db.commit()
    db.refresh(new_grades)
    grades_inserted_record = new_grades.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"grades_inserted_record": grades_inserted_record},
    }
    return res


async def put_grades_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGradesId,
):
    id: uuid.UUID = raw_data.id
    submission_id: uuid.UUID = raw_data.submission_id
    marks: Union[int, float] = raw_data.marks
    feedback: str = raw_data.feedback
    graded_by: uuid.UUID = raw_data.graded_by
    graded_at: datetime.datetime = raw_data.graded_at

    query = db.query(models.Grades)
    query = query.filter(and_(models.Grades.id == id))
    grades_edited_record = query.first()

    if grades_edited_record:
        for key, value in {
            "id": id,
            "marks": marks,
            "feedback": feedback,
            "graded_at": graded_at,
            "graded_by": graded_by,
            "submission_id": submission_id,
        }.items():
            setattr(grades_edited_record, key, value)

        db.commit()

        db.refresh(grades_edited_record)

        grades_edited_record = (
            grades_edited_record.to_dict()
            if hasattr(grades_edited_record, "to_dict")
            else vars(grades_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"grades_edited_record": grades_edited_record},
    }
    return res


async def delete_grades_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Grades)
    query = query.filter(and_(models.Grades.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        grades_deleted = record_to_delete.to_dict()
    else:
        grades_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"grades_deleted": grades_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    full_name: str = raw_data.full_name
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    role: str = raw_data.role
    created_at: datetime.datetime = raw_data.created_at

    record_to_be_added = {
        "role": role,
        "email": email,
        "full_name": full_name,
        "created_at": created_at,
        "password_hash": password_hash,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: uuid.UUID = raw_data.id
    full_name: str = raw_data.full_name
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    role: str = raw_data.role
    created_at: datetime.datetime = raw_data.created_at

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "email": email,
            "full_name": full_name,
            "created_at": created_at,
            "password_hash": password_hash,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password_hash"]
        password_valid = md5_crypt.verify(password_hash, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 10080),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_submissions(
    request: Request,
    db: Session,
):

    query = db.query(models.Submissions)

    submissions_all = query.all()
    submissions_all = (
        [new_data.to_dict() for new_data in submissions_all]
        if submissions_all
        else submissions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"submissions_all": submissions_all},
    }
    return res


async def get_submissions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Submissions)
    query = query.filter(and_(models.Submissions.id == id))

    submissions_one = query.first()

    submissions_one = (
        (
            submissions_one.to_dict()
            if hasattr(submissions_one, "to_dict")
            else vars(submissions_one)
        )
        if submissions_one
        else submissions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"submissions_one": submissions_one},
    }
    return res


async def post_submissions(
    request: Request,
    db: Session,
    raw_data: schemas.PostSubmissions,
):
    assignment_id: uuid.UUID = raw_data.assignment_id
    student_id: uuid.UUID = raw_data.student_id
    submitted_code: str = raw_data.submitted_code
    file_url: str = raw_data.file_url
    submitted_at: datetime.datetime = raw_data.submitted_at
    status: str = raw_data.status

    record_to_be_added = {
        "status": status,
        "file_url": file_url,
        "student_id": student_id,
        "submitted_at": submitted_at,
        "assignment_id": assignment_id,
        "submitted_code": submitted_code,
    }
    new_submissions = models.Submissions(**record_to_be_added)
    db.add(new_submissions)
    db.commit()
    db.refresh(new_submissions)
    submissions_inserted_record = new_submissions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"submissions_inserted_record": submissions_inserted_record},
    }
    return res


async def put_submissions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSubmissionsId,
):
    id: uuid.UUID = raw_data.id
    assignment_id: uuid.UUID = raw_data.assignment_id
    student_id: uuid.UUID = raw_data.student_id
    submitted_code: str = raw_data.submitted_code
    file_url: str = raw_data.file_url
    submitted_at: datetime.datetime = raw_data.submitted_at
    status: str = raw_data.status

    query = db.query(models.Submissions)
    query = query.filter(and_(models.Submissions.id == id))
    submissions_edited_record = query.first()

    if submissions_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "file_url": file_url,
            "student_id": student_id,
            "submitted_at": submitted_at,
            "assignment_id": assignment_id,
            "submitted_code": submitted_code,
        }.items():
            setattr(submissions_edited_record, key, value)

        db.commit()

        db.refresh(submissions_edited_record)

        submissions_edited_record = (
            submissions_edited_record.to_dict()
            if hasattr(submissions_edited_record, "to_dict")
            else vars(submissions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"submissions_edited_record": submissions_edited_record},
    }
    return res


async def delete_submissions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Submissions)
    query = query.filter(and_(models.Submissions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        submissions_deleted = record_to_delete.to_dict()
    else:
        submissions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"submissions_deleted": submissions_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    id: str = raw_data.id
    full_name: str = raw_data.full_name
    role: str = raw_data.role
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password_hash)

    record_to_be_added = {
        "id": id,
        "role": role,
        "email": email,
        "full_name": full_name,
        "password_hash": encrypt_pass,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
