# Deploy (first time)
sam build
sam deploy --guided        # stack name notice-radar, region ap-south-1, allow IAM role creation
# upload a circular (must go under raw/ and end in .pdf)
aws s3 cp data/samples/YOUR.pdf s3://<BucketName from outputs>/raw/
aws logs tail /aws/lambda/<ExtractFunction name> --follow
curl "<ApiUrl>?topic=SCHOOL%23Delhi"
