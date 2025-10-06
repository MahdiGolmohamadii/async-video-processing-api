import os, uuid
import asyncio
import boto3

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

async def upload_file(file, bucket_name, object_key):
    # asyncio_loop = asyncio.get_event_loop()
    s3_client.upload_fileobj(file, bucket_name, object_key)
    # await asyncio_loop.run_in_executor(None, lambda: s3_client.upload_fileobj(file, bucket_name, object_key))


if __name__=="__main__":
    buckets = get_all_buckets()
    bucekt_name = buckets[0]['Name']
    print(bucekt_name)
    objects = get_bucket_objects(buckets[0]['Name'])
    print(objects)

    # file_path = "/Users/mahdi/DEV/BackEnd/Async-Video_processing/VIDS/LOWRES02__0001-1350.mp4"
    # upload_file(bucekt_name, "oh_my_file", file_path)
    print(uuid.uuid4())

