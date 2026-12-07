
import shutil
import uuid
import traceback
import base64
import mimetypes

from file_classifier import classify_repository
from repository import should_ignore

from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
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

from ingestion import ingest_repository, read_status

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


# Parse and index a project's files for chat (runs in the background)
def start_ingestion(project_id: str, local_path: str):

    try:
        ingest_repository(project_id, local_dir=local_path)
    except Exception:
        traceback.print_exc()  # the error is also saved in the project's status


# Import repository using GitHub URL
@router.post("/github", status_code=201)
def import_github(
    data: GitHubRequest,
    background_tasks: BackgroundTasks,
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

        # Parse + embed the repo for chat, after the response is sent
        background_tasks.add_task(start_ingestion, project.id, project.local_path)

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

    except Exception as error:

    # Print the actual error in the terminal
        print("Repository import error:", str(error))
        traceback.print_exc()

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
    background_tasks: BackgroundTasks,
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

        # Parse + embed the repo for chat, after the response is sent
        background_tasks.add_task(start_ingestion, project.id, project.local_path)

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




# Get a project belonging to the logged-in user
def get_owned_project(project_id, current_user, db):

    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project


# Return classified repository files
@router.get("/{project_id}/files")
def get_project_files(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project = get_owned_project(
        project_id,
        current_user,
        db
    )

    try:

        result = classify_repository(
            Path(project.local_path)
        )

        return {
            "project_id": project.id,
            "project_name": project.name,
            **result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# Return a safe preview of a selected file
@router.get("/{project_id}/preview")
def preview_file(
    project_id: str,
    path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project = get_owned_project(
        project_id,
        current_user,
        db
    )

    root = Path(project.local_path).resolve()

    relative_path = Path(path)

    # Reject unsafe file paths
    if (
        relative_path.is_absolute()
        or relative_path.drive
        or ".." in relative_path.parts
        or ":" in path
        or should_ignore(relative_path)
    ):

        raise HTTPException(
            status_code=403,
            detail="File access denied"
        )

    file_path = root / relative_path

    # Reject symbolic links in the requested path
    current_path = root

    for part in relative_path.parts:

        current_path = current_path / part

        if current_path.is_symlink():

            raise HTTPException(
                status_code=403,
                detail="File access denied"
            )

    file_path = file_path.resolve()

    # Prevent access outside the repository
    if not file_path.is_relative_to(root):

        raise HTTPException(
            status_code=403,
            detail="File access denied"
        )

    if not file_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    extension = file_path.suffix.lower()

    # Preview common raster images
    image_extensions = {
        ".png", ".jpg", ".jpeg",
        ".gif", ".webp", ".bmp"
    }

    if extension in image_extensions:

        # Limit image preview size to 5 MB
        if file_path.stat().st_size > 5 * 1024 * 1024:

            return {
                "type": "unsupported",
                "message": "Image is too large to preview"
            }

        mime_type = (
            mimetypes.guess_type(file_path.name)[0]
            or "application/octet-stream"
        )

        encoded_image = base64.b64encode(
            file_path.read_bytes()
        ).decode("ascii")

        return {
            "type": "image",
            "name": file_path.name,
            "content": encoded_image,
            "mime_type": mime_type
        }

    # Binary document previews are not supported
    if extension in {
        ".pdf", ".doc", ".docx",
        ".db", ".sqlite", ".sqlite3", ".ico"
    }:

        return {
            "type": "unsupported",
            "message": "File is available for processing, but preview is not supported"
        }

    # Read at most 200 KB for text previews
    preview_limit = 200 * 1024

    with file_path.open("rb") as file:

        raw_content = file.read(preview_limit + 1)

    truncated = len(raw_content) > preview_limit

    raw_content = raw_content[:preview_limit]

    # Avoid displaying binary content as text
    if b"\x00" in raw_content:

        return {
            "type": "unsupported",
            "message": "Binary file preview is not supported"
        }

    try:

        content = raw_content.decode("utf-8")

    except UnicodeDecodeError:

        if truncated:
            content = raw_content.decode(
                "utf-8",
                errors="replace"
            )
        else:
            return {
                "type": "unsupported",
                "message": "Unsupported text encoding"
            }

    return {
        "type": "text",
        "name": file_path.name,
        "path": relative_path.as_posix(),
        "content": content,
        "truncated": truncated
    }


# Ingestion status: not_found / running / ready / failed
@router.get("/{project_id}/status")
def get_project_status(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project = get_owned_project(project_id, current_user, db)

    return {"project_id": project.id, **read_status(project.id)}


# (Re)index a project, e.g. one imported before ingestion was connected
@router.post("/{project_id}/ingest", status_code=202)
def reingest_project(
    project_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    project = get_owned_project(project_id, current_user, db)

    if read_status(project.id).get("state") == "running":
        raise HTTPException(status_code=409, detail="Ingestion is already running")

    background_tasks.add_task(start_ingestion, project.id, project.local_path)

    return {"project_id": project.id, "state": "queued"}
