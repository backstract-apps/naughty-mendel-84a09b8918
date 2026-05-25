from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Users(BaseModel):
    id: uuid.UUID
    full_name: Optional[str]=None
    email: str
    password_hash: str
    role: Optional[str]=None
    created_at: Optional[datetime.time]=None


class ReadUsers(BaseModel):
    id: uuid.UUID
    full_name: Optional[str]=None
    email: str
    password_hash: str
    role: Optional[str]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True




class PostEnrollments(BaseModel):
    student_id: Optional[Any]=None
    course_id: Optional[Any]=None
    enrolled_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PutEnrollmentsId(BaseModel):
    id: Any = Field(...)
    student_id: Optional[Any]=None
    course_id: Optional[Any]=None
    enrolled_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PostCourses(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str]=None
    teacher_id: Optional[Any]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PutCoursesId(BaseModel):
    id: Any = Field(...)
    title: str = Field(..., max_length=200)
    description: Optional[str]=None
    teacher_id: Optional[Any]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PostAssignments(BaseModel):
    course_id: Optional[Any]=None
    title: str = Field(..., max_length=200)
    description: Optional[str]=None
    due_date: Optional[Any]=None
    total_marks: Optional[Union[int, float]]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PutAssignmentsId(BaseModel):
    id: Any = Field(...)
    course_id: Optional[Any]=None
    title: str = Field(..., max_length=200)
    description: Optional[str]=None
    due_date: Optional[Any]=None
    total_marks: Optional[Union[int, float]]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PostGrades(BaseModel):
    submission_id: Optional[Any]=None
    marks: Optional[Union[int, float]]=None
    feedback: Optional[str]=None
    graded_by: Optional[Any]=None
    graded_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PutGradesId(BaseModel):
    id: Any = Field(...)
    submission_id: Optional[Any]=None
    marks: Optional[Union[int, float]]=None
    feedback: Optional[str]=None
    graded_by: Optional[Any]=None
    graded_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    full_name: Optional[str]=None
    email: str = Field(..., max_length=150)
    password_hash: str = Field(..., max_length=100)
    role: Optional[str]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: Any = Field(...)
    full_name: Optional[str]=None
    email: str = Field(..., max_length=150)
    password_hash: str = Field(..., max_length=100)
    role: Optional[str]=None
    created_at: Optional[Any]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password_hash: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostSubmissions(BaseModel):
    assignment_id: Optional[Any]=None
    student_id: Optional[Any]=None
    submitted_code: Optional[str]=None
    file_url: Optional[str]=None
    submitted_at: Optional[Any]=None
    status: Optional[str]=None

    class Config:
        from_attributes = True



class PutSubmissionsId(BaseModel):
    id: Any = Field(...)
    assignment_id: Optional[Any]=None
    student_id: Optional[Any]=None
    submitted_code: Optional[str]=None
    file_url: Optional[str]=None
    submitted_at: Optional[Any]=None
    status: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    id: str = Field(..., max_length=100)
    full_name: str = Field(..., max_length=100)
    role: str = Field(..., max_length=100)
    email: str = Field(..., max_length=100)
    password_hash: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetEnrollmentsIdQueryParams(BaseModel):
    """Query parameter validation for get_enrollments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEnrollmentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_enrollments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCoursesIdQueryParams(BaseModel):
    """Query parameter validation for get_courses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCoursesIdQueryParams(BaseModel):
    """Query parameter validation for delete_courses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAssignmentsIdQueryParams(BaseModel):
    """Query parameter validation for get_assignments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAssignmentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_assignments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGradesIdQueryParams(BaseModel):
    """Query parameter validation for get_grades_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGradesIdQueryParams(BaseModel):
    """Query parameter validation for delete_grades_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSubmissionsIdQueryParams(BaseModel):
    """Query parameter validation for get_submissions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSubmissionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_submissions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
