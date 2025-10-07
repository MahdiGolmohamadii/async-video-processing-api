import re, tempfile, subprocess
from sqlalchemy.ext.asyncio import AsyncSession

from app import UtilsS3


def change_resolution(s3_file, width, height):
    # Write filelike to a temp file
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_in:
        tmp_in.write(s3_file.read())
        tmp_in.flush()
        input_path = tmp_in.name

    # Create another temp file for the output
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_out:
        output_path = tmp_out.name

    # Run ffmpeg command
    command = [
        "ffmpeg", "-i", input_path,
        "-vf", f"scale={width}:{height}",
        "-c:a", "copy",
        "-y", output_path
    ]
    subprocess.run(command, check=True)

    # Return open file object of output
    return open(output_path, "rb")
    # return output_path

async def process_video(job_id: int, video_path: str, bucket_name: str, action: str, db: AsyncSession):
    actions = action.split()

    for act in actions:
        if re.match("res*", act):
            resolutions = act.split(':')
            file_name = video_path.split('/')[-1]
            file = UtilsS3.get_file_from_s3_uri(video_path)
            if not file:
                print(bucket_name, file_name)
                print("No FILE")
            processed_video = change_resolution(file,resolutions[1], resolutions[2])
            UtilsS3.upload_file(processed_video, bucket_name, f"{file_name}_{job_id}", "Processed")
            



