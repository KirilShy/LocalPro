# SecureString parameters instead of AWS Secrets Manager — functionally
# equivalent for this use case (ECS can pull both into a task's env at
# start), but Secrets Manager charges ~$0.40/secret/month where SSM
# Parameter Store's standard tier is free.

resource "aws_ssm_parameter" "secret_key" {
  name  = "/${var.project_name}/SECRET_KEY"
  type  = "SecureString"
  value = var.django_secret_key
}

resource "aws_ssm_parameter" "db_password" {
  name  = "/${var.project_name}/DB_PASSWORD"
  type  = "SecureString"
  value = var.db_password
}
