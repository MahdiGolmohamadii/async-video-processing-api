import re, tempfile, subprocess, os

from app import UtilsS3, models, schemas, database
from app.celery_app import celery_app

def update_job_db(job_id, status, processed_video_path):
    session = database.SyncSession()
    try:
        job = session.get(models.Jobs, job_id)
        if job:
            job.status = status
            job.processed_path = processed_video_path
            session.commit()
    finally:
        session.close()



def change_resolution(s3_file, orig_format, width, height):

    with tempfile.NamedTemporaryFile(suffix=f".{orig_format}", delete=False) as tmp_in:
        tmp_in.write(s3_file.read())
        tmp_in.flush()
        input_path = tmp_in.name

    with tempfile.NamedTemporaryFile(suffix=f".{orig_format}", delete=False) as tmp_out:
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
    out_file = open(output_file, "rb")
    out_file.seek(0)
    return out_file

def add_watermark(s3_file, orig_format, watermark_path, x=10, y=10, w=None, h=None):

    with tempfile.NamedTemporaryFile(suffix=f".{orig_format}", delete=False) as tmp_in:
        tmp_in.write(s3_file.read())
        tmp_in.flush()
        input_path = tmp_in.name

    with tempfile.NamedTemporaryFile(suffix=f".{orig_format}", delete=False) as tmp_out:
        output_path = tmp_out.name

    if w and h:
        filter_complex = f"[1:v]scale={w}:{h}[wm];[0:v][wm]overlay={x}:{y}"
    else:
        filter_complex = f"overlay={x}:{y}"

    command = [
        "ffmpeg", "-i", input_path, "-i", watermark_path,
        "-filter_complex", filter_complex,
        "-c:a", "copy", "-y", output_path
    ]
    subprocess.run(command, check=True)
    return open(output_path, "rb")


@celery_app.task
def process_video(job_id: int, video_path: str, bucket_name: str, action: str):
    actions = action.split()

    for act in actions:
        if re.match("res*", act):
            resolutions = act.split(':')
            file_name = video_path.split('/')[-1].rsplit('.', 1)[0]
            format_orig = video_path.split('/')[-1].rsplit('.', 1)[1]
            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print(bucket_name, file_name)
                print("No FILE")
            processed_video = change_resolution(file, format_orig, resolutions[1], resolutions[2])
            resualt_file_path = UtilsS3.upload_file(processed_video, bucket_name, f"{file_name}_{job_id}.{format_orig}", "Processed")
            update_job_db(job_id, schemas.JobStatus.Ready, resualt_file_path)

        if re.match('format*', act):
            new_format = act.split(":")
            # file_name = video_path.split('/')[-1]

            file_name = video_path.split('/')[-1].rsplit('.', 1)[0]
            format_orig = video_path.split('/')[-1].rsplit('.', 1)[1]
            print(file_name)
            print(format_orig)
            print(new_format)

            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print('FILE NOT FOUND')
            process_video = change_format(file, new_format[1])
            resualt_file_path = UtilsS3.upload_file(process_video, bucket_name, f"{file_name}_{job_id}.{new_format[1]}", "Processed")
            update_job_db(job_id, schemas.JobStatus.Ready, resualt_file_path)
        
        if re.match('watermark*', act):
            pos = act.split(":")

            file_name = video_path.split('/')[-1].rsplit('.', 1)[0]
            format_orig = video_path.split('/')[-1].rsplit('.', 1)[1]
            print(file_name)
            print(format_orig)

            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print('FILE NOT FOUND')
            
            process_video = add_watermark(file, format_orig, "/Users/mahdi/DEV/BackEnd/Async-Video_processing/Media/water_mark.png",w=50,h=50)
            resualt_file_path = UtilsS3.upload_file(process_video, bucket_name, f"{file_name}_{job_id}.{format_orig}", "Processed")
            update_job_db(job_id, schemas.JobStatus.Ready, resualt_file_path)