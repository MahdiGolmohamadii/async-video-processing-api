import os, uuid, io
import asyncio
import boto3
from urllib.parse import urlparse

from boto3.s3.transfer import S3UploadFailedError

s3_client = boto3.client('s3')
s3_resource = boto3.resource('s3')

def get_all_buckets():
    response = s3_client.list_buckets()
    for bucket in response['Buckets']:
        print(bucket)
    return response['Buckets']

def get_bucket_objects(bucket_name: str):
    response = s3_client.list_objects_v2(Bucket = bucket_name)
    objects = response.get('Contents', [])
    return objects

def upload_file(file, bucket_name, object_key, folder):
    if folder:
        s3_key = f"{folder.rstrip('/')}/{object_key}"
    else:
        s3_key = object_key

    try:
        s3_client.upload_fileobj(file, bucket_name, s3_key)
        return f"s3://{bucket_name}/{s3_key}"
    except S3UploadFailedError as err:
        raise err

def get_file_from_bucket(bucket_name: str, object_key: str, folder: str | None = None):
    if folder:
        s3_key = f"{folder.rstrip('/')}/{object_key}"
    else:
        s3_key = object_key
    try:
        buffer = io.BytesIO()
        s3_client.download_fileobj(bucket_name, s3_key, buffer)
        return buffer
    except Exception as e:
        print(f"ERROR!!: {e}")
        return None

def get_file_from_s3_uri(s3_uri: str) -> io.BytesIO:
    bucket, *key_parts = s3_uri.replace("s3://", "").split("/", 1)
    key = key_parts[0]
    fileobj = io.BytesIO()
    s3_client.download_fileobj(bucket, key, fileobj)
    fileobj.seek(0)
    return fileobj

if __name__=="__main__":
    buckets = get_all_buckets()
    bucekt_name = buckets[0]['Name']
    print(bucekt_name)
    objects = get_bucket_objects(buckets[0]['Name'])
    print(objects)

    # file_path = "/Users/mahdi/DEV/BackEnd/Async-Video_processing/VIDS/LOWRES02__0001-1350.mp4"
    # upload_file(bucekt_name, "oh_my_file", file_path)

    file = get_file_from_bucket(bucekt_name, 'movie_file.mp4')

