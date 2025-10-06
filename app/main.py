from typing import Annotated
from fastapi import FastAPI, File, UploadFile

from app.databases import upload_file

s3_bucket_name = 'async-video-processing-proj'


app = FastAPI()


@app.get('/root')
async def get_root():
    return{'oh': 'we live!'}

@app.post('/upload')
async def uplaod_video(file: UploadFile):
    await upload_file(file=file.file, bucket_name=s3_bucket_name, object_key=str(file.filename))


    return{"file_name": file.filename,
           "content_type": file.content_type}