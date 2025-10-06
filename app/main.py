from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Body
from boto3.s3.transfer import S3UploadFailedError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.UtilsS3 import upload_file
from app import database, models, schemas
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
async def uplaod_video(file: UploadFile, original_name: str, db_session: Annotated[AsyncSession, Depends(database.get_db_session)]):
    try:
        s3_key = upload_file(file=file.file, bucket_name=s3_bucket_name, object_key=str(file.filename), folder="Uploaded")
        new_video = models.Videos(original_name=original_name, s3_path=s3_key)
        db_session.add(new_video)
        await db_session.commit()
        await db_session.refresh(new_video)
    except S3UploadFailedError as err:
        return HTTPException(status_code=500, detail=f"Could not upload file: {err}")
    except IntegrityError as e:
        return HTTPException(status_code=500, detail=f"something went wrong in DB: {e}")

    return{"file_name": file.filename,
           "content_type": file.content_type}

