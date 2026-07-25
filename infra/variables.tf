variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Short name used to prefix/tag every resource"
  type        = string
  default     = "localpro"
}

variable "container_port" {
  description = "Port the Django/gunicorn container listens on"
  type        = number
  default     = 8000
}

variable "db_name" {
  type    = string
  default = "localpro"
}

variable "db_username" {
  type    = string
  default = "localpro"
}

variable "db_password" {
  description = "RDS master password. Pass via TF_VAR_db_password, never commit it."
  type        = string
  sensitive   = true
}

variable "django_secret_key" {
  description = "Django SECRET_KEY. Pass via TF_VAR_django_secret_key, never commit it."
  type        = string
  sensitive   = true
}
