import re, tempfile, subprocess, os, asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.concurrency import run_in_threadpool

from app import UtilsS3, models, schemas, database
from app.celery_app import celery_app


async def change_job_status(job_id, status):
    async with database.async_sessionmaker() as db:
        job = await db.get(models.Jobs, job_id)
        setattr(job, 'status', status)
        db.add(job)
        await db.commit()
        await db.refresh(job)




def change_resolution(s3_file, width, height):

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_in:
        tmp_in.write(s3_file.read())
        tmp_in.flush()
        input_path = tmp_in.name

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_out:
        output_path = tmp_out.name

    command = [
        "ffmpeg", "-i", input_path,
        "-vf", f"scale={width}:{height}",
        "-c:a", "copy",
        "-y", output_path
    ]
    subprocess.run(command, check=True)

    return open(output_path, "rb")


def change_format(s3_file, new_format):
    with tempfile.NamedTemporaryFile(suffix=".tmp", delete=False) as tmp_in:
        tmp_in.write(s3_file.read())
        tmp_in.flush()
        input_path = tmp_in.name
    
    output_fd, output_file = tempfile.mkstemp(suffix=f".{new_format}")
    os.close(output_fd)
    command = [
        "ffmpeg",
        "-i", input_path,
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_file
    ]

    subprocess.run(command, check=True)
    return open(output_file, "rb")


@celery_app.task
def process_video(job_id: int, video_path: str, bucket_name: str, action: str):
    actions = action.split()

    for act in actions:
        if re.match("res*", act):
            resolutions = act.split(':')
            file_name = video_path.split('/')[-1].rsplit('.', 1)[0]
            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print(bucket_name, file_name)
                print("No FILE")
            processed_video = change_resolution(file,resolutions[1], resolutions[2])
            UtilsS3.upload_file(processed_video, bucket_name, f"{file_name}_{job_id}", "Processed")
            # asyncio.run(change_job_status(job_id, schemas.JobStatus.Ready))
        if re.match('format*', act):
            new_format = act.split(":")
            file_name = video_path.split('/')[-1]
            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print('FILE NOT FOUND')
            # process_video = await run_in_threadpool(change_format,file, new_format[1])
            process_video = change_format(file, new_format[1])
            # await run_in_threadpool(UtilsS3.upload_file, process_video, bucket_name, f"{job_id}_{file_name}.{new_format[1]}", "Processed")
            UtilsS3.upload_file(process_video, bucket_name, f"{job_id}_{file_name}.{new_format[1]}", "Processed")
            # asyncio.run(change_job_status(job_id, schemas.JobStatus.Ready))
            



