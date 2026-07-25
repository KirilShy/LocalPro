terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # State is local by default (terraform.tfstate in this directory). That's
  # fine solo, but it contains the DB password and SECRET_KEY in plaintext —
  # keep it out of git (see .gitignore) and never share the file directly.
  # A real team setup would move this to an S3 backend + DynamoDB lock table
  # instead; deliberately left out here to keep this milestone scoped.
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = var.project_name
      ManagedBy = "terraform"
    }
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}
