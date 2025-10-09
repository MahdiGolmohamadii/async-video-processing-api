import io
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Body, Form, BackgroundTasks
from fastapi.responses import StreamingResponse
from boto3.s3.transfer import S3UploadFailedError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app import UtilsS3
from app import database, models, schemas, tasks
s3_bucket_name = 'async-video-processing-proj'


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with database.db_engine.begin() as connection:
        await connection.run_sync(database.Base.metadata.create_all)
    yield

app = FastAPI(lifespan=lifespan)


@app.get('/root')
async def get_root():
    return{'oh': 'we live!'}

@app.post('/upload')
async def uplaod_video(
            file: UploadFile,
            background_task: BackgroundTasks,
            db_session: Annotated[AsyncSession, Depends(database.get_db_session)], 
            actions: str = Form()):
    try:
        #S3 UPLOAD
        s3_key = UtilsS3.upload_file(file=file.file, bucket_name=s3_bucket_name, object_key=str(file.filename), folder="Uploaded")
        #ADD VIDEO
        new_video = models.Videos(original_name=file.filename, s3_path=s3_key)
        db_session.add(new_video)
        await db_session.commit()
        await db_session.refresh(new_video)
        #ADD JOBS
        new_job_db = models.Jobs(video_id=new_video.id, processed_path="", status=schemas.JobStatus.InProgress)
        db_session.add(new_job_db)
        await db_session.commit()
        await db_session.refresh(new_job_db)
        # ADD BACKGROUND TASK
        # await tasks.process_video(new_job_db.id, s3_key,s3_bucket_name, actions, db_session)
        # background_task.add_task(tasks.process_video, new_job_db.id, s3_key, s3_bucket_name, actions, db_session)
        tasks.process_video.delay(new_job_db.id, s3_key, s3_bucket_name, actions)

    except S3UploadFailedError as err:
        return HTTPException(status_code=500, detail=f"Could not upload file: {err}")
    except IntegrityError as e:
        return HTTPException(status_code=500, detail=f"something went wrong in DB: {e}")

    return{"Job id: ": new_job_db.id}

@app.get("/satatus/{job_id}")
async def get_job_status(job_id: int, db_session: Annotated[AsyncSession, Depends(database.get_db_session)]):
    job = await db_session.get(models.Jobs, job_id)
    job_in_db = schemas.JobInDb.model_validate(job)

    return{f"job {job_id} status is:": job_in_db.status}


@app.get("/videos/{job_id}")
async def retun_video(
            job_id: int, 
            db_session: Annotated[AsyncSession, Depends(database.get_db_session)], 
            download:bool = False):
    job = await db_session.get(models.Jobs, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Not Such a Job In DB")
    if job.status != schemas.JobStatus.Ready:
        raise HTTPException(status_code=404, detail="Job is not done yet!")
    vid_path = job.processed_path
    vid_file = UtilsS3.get_file_from_s3_uri(vid_path)

    if vid_path.endswith(".mp4"):
        media_type = "video/mp4"
    elif vid_path.endswith(".mkv"):
        media_type = "video/x-matroska"
    else:
        media_type = "application/octet-stream"

    headers = {}
    filename = vid_path.split("/")[-1]
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    else:
        headers["Content-Disposition"] = f'inline; filename="{filename}"'


    return StreamingResponse(
        io.BytesIO(vid_file.read()),
        media_type=media_type,
        headers=headers
    )