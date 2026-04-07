import boto3
from botocore.exceptions import ClientError
import logging
import os
from app.core.config import settings

logger = logging.getLogger(__name__)

class StorageService:
    def __init__(self):
        self.bucket_name = settings.S3_BUCKET_NAME
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
                endpoint_url=settings.S3_ENDPOINT_URL
            )
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            self.s3_client = None

    def upload_file(self, file_path: str, object_name: str = None) -> bool:
        """Upload a file to an S3 bucket"""
        if not self.s3_client:
            logger.warning("S3 client not initialized. Skipping upload.")
            return False

        if object_name is None:
            object_name = os.path.basename(file_path)

        try:
            self.s3_client.upload_file(file_path, self.bucket_name, object_name)
            logger.info(f"File {file_path} uploaded to {self.bucket_name}/{object_name}")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload file to S3: {e}")
            return False

    def upload_fileobj(self, file_obj, object_name: str) -> bool:
        """Upload a file-like object to an S3 bucket"""
        if not self.s3_client:
            logger.warning("S3 client not initialized. Skipping upload.")
            return False

        try:
            self.s3_client.upload_fileobj(file_obj, self.bucket_name, object_name)
            logger.info(f"File object uploaded to {self.bucket_name}/{object_name}")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload file object to S3: {e}")
            return False

    def download_file(self, object_name: str, file_path: str) -> bool:
        """Download a file from an S3 bucket"""
        if not self.s3_client:
            logger.warning("S3 client not initialized. Skipping download.")
            return False

        try:
            self.s3_client.download_file(self.bucket_name, object_name, file_path)
            logger.info(f"File {object_name} downloaded to {file_path}")
            return True
        except ClientError as e:
            logger.error(f"Failed to download file from S3: {e}")
            return False

    def get_presigned_url(self, object_name: str, expiration: int = 3600) -> str | None:
        """Generate a presigned URL to share an S3 object"""
        if not self.s3_client:
            return None

        try:
            response = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': object_name},
                ExpiresIn=expiration
            )
            return response
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            return None

storage = StorageService()
