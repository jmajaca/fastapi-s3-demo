resource "aws_s3_bucket" "app_bucket" {
  bucket        = var.s3_bucket_name
  force_destroy = true

  tags = {
    Name = "FastAPI${title(var.environment)}AppBucket"
  }
}

data "aws_iam_policy_document" "fastapi_s3_policy" {
  statement {
    actions = [
      "s3:PutObject",
      "s3:GetObject",
      "s3:DeleteObject",
      "s3:ListBucket"
    ]

    resources = [
      aws_s3_bucket.app_bucket.arn,
      "${aws_s3_bucket.app_bucket.arn}/*"
    ]
  }
}

resource "aws_iam_policy" "fastapi_s3_policy" {
  name   = "FastAPI-S3-Access-${title(var.environment)}"
  policy = data.aws_iam_policy_document.fastapi_s3_policy.json
}

resource "aws_iam_user" "fastapi" {
  name = "fastapi-user-${var.environment}"
}

resource "aws_iam_user_policy_attachment" "attach" {
  user       = aws_iam_user.fastapi.name
  policy_arn = aws_iam_policy.fastapi_s3_policy.arn
}

resource "aws_iam_access_key" "fastapi" {
  user = aws_iam_user.fastapi.name
}
