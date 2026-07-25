output "alb_dns_name" {
  description = "Public URL of the app (HTTP only)"
  value       = "http://${aws_lb.main.dns_name}"
}

output "ecr_repository_url" {
  description = "Push backend images here before the ECS service can start"
  value       = aws_ecr_repository.backend.repository_url
}

output "rds_endpoint" {
  description = "RDS host address (also injected into the ECS task as DB_HOST)"
  value       = aws_db_instance.main.address
}
