from typing import Annotated
from fastapi import FastAPI, File, UploadFile, HTTPException
from boto3.s3.transfer import S3UploadFailedError

from app.UtilsS3 import upload_file

s3_bucket_name = 'async-video-processing-proj'


app = FastAPI()


@app.get('/root')
async def get_root():
    return{'oh': 'we live!'}

@app.post('/upload')
async def uplaod_video(file: UploadFile):
    try:
        upload_file(file=file.file, bucket_name=s3_bucket_name, object_key=str(file.filename))
    except S3UploadFailedError as err:
        return HTTPException(status_code=500, detail=f"Could not upload file: {err}")

    return{"file_name": file.filename,
           "content_type": file.content_type}

