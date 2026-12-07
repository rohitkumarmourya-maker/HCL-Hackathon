
import shutil
import uuid

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from pydantic import BaseModel, Field

from sqlalchemy.orm import Session

from database import get_db

from models import User, Project

from auth import get_current_user

from repository import (
    REPOSITORIES_DIR,
    MAX_ZIP_SIZE,
    clone_repository,
    extract_zip,
    clean_repository,
    count_repository_files
)


router = APIRouter(
    prefix="/api/projects",
    tags=["Repositories"]
)


# GitHub import request format
class GitHubRequest(BaseModel):

    url: str = Field(
        min_length=10,
        max_length=500
    )


# Convert database project into API response
def project_response(project):

    return {
        "id": project.id,
        "name": project.name,
        "source_type": project.source_type,
        "source_url": project.source_url,
        "status": project.status,
        "total_files": project.total_files,
        "created_at": project.created_at
    }


# Import repository using GitHub URL
@router.post("/github", status_code=201)
def import_github(
    data: GitHubRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project_id = str(uuid.uuid4())

    project_folder = REPOSITORIES_DIR / project_id

    try:

        # Download repository
        repo_name = clone_repository(
            data.url,
            project_folder
        )

        # Remove unnecessary files
        clean_repository(project_folder)

        # Count useful files
        total_files = count_repository_files(
            project_folder
        )

        # Save project metadata in SQLite
        project = Project(
            id=project_id,
            user_id=current_user.id,
            name=repo_name,
            source_type="github",
            source_url=data.url,
            local_path=str(project_folder),
            status="extracted",
            total_files=total_files
        )

        db.add(project)

        db.commit()

        db.refresh(project)

        return project_response(project)

    except ValueError as error:

        db.rollback()

        shutil.rmtree(
            project_folder,
            ignore_errors=True
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        db.rollback()

        shutil.rmtree(
            project_folder,
            ignore_errors=True
        )

        raise HTTPException(
            status_code=500,
            detail="Repository import failed"
        )


# Import repository using ZIP upload
@router.post("/upload", status_code=201)
def upload_repository(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    filename = Path(
        (file.filename or "").replace("\\", "/")
    ).name

    if not filename.lower().endswith(".zip"):

        file.file.close()

        raise HTTPException(
            status_code=400,
            detail="Only ZIP files are supported"
        )

    project_id = str(uuid.uuid4())

    project_folder = REPOSITORIES_DIR / project_id

    zip_path = REPOSITORIES_DIR / f"{project_id}.zip"

    try:

        uploaded_size = 0

        # Save uploaded ZIP with size validation
        with zip_path.open("wb") as output:

            while True:

                chunk = file.file.read(1024 * 1024)

                if not chunk:
                    break

                uploaded_size += len(chunk)

                if uploaded_size > MAX_ZIP_SIZE:
                    raise ValueError(
                        "ZIP file exceeds the 50 MB limit"
                    )

                output.write(chunk)

        # Extract repository
        extract_zip(
            zip_path,
            project_folder
        )

        clean_repository(project_folder)

        total_files = count_repository_files(
            project_folder
        )

        # Save project metadata
        project = Project(
            id=project_id,
            user_id=current_user.id,
            name=Path(filename).stem[:255],
            source_type="zip",
            source_url=None,
            local_path=str(project_folder),
            status="extracted",
            total_files=total_files
        )

        db.add(project)

        db.commit()

        db.refresh(project)

        return project_response(project)

    except ValueError as error:

        db.rollback()

        shutil.rmtree(
            project_folder,
            ignore_errors=True
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        db.rollback()

        shutil.rmtree(
            project_folder,
            ignore_errors=True
        )

        raise HTTPException(
            status_code=500,
            detail="ZIP extraction failed"
        )

    finally:

        file.file.close()

        # Remove temporary ZIP after extraction
        zip_path.unlink(missing_ok=True)


# Return repositories belonging to the logged-in user
@router.get("")
def get_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    projects = db.query(Project).filter(
        Project.user_id == current_user.id
    ).order_by(
        Project.created_at.desc()
    ).all()

    return [
        project_response(project)
        for project in projects
    ]


# Return details of one repository
@router.get("/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project_response(project)
