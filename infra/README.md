# Deploying LocalPro's backend to AWS

Provisions: VPC (2 public subnets, no NAT Gateway), an Application Load
Balancer, an ECS Fargate service running the backend container, an RDS
Postgres instance, an ECR repo to hold the image, and the IAM/SSM plumbing
to wire it together. **Backend only** — there's no S3/CloudFront frontend
hosting here yet.

## Cost reality check

This is not free-tier-forever. Roughly, while it's running:
- RDS `db.t4g.micro`: free for your account's first 12 months, ~$12-15/mo after
- ALB: ~$16-20/mo base, regardless of traffic
- Fargate task (0.25 vCPU / 0.5GB, 24/7): ~$10-15/mo

**Run `terraform destroy` when you're not actively demoing this.** Spin it
up before an interview, tear it down after — there's no reason to pay for
an idle portfolio project around the clock.

## Prerequisites

1. An AWS account (you have one) with an IAM user — not your root account —
   that has enough permissions to create all of the above (VPC, ECS, RDS,
   ECR, IAM roles, ELB, SSM, CloudWatch Logs). `AdministratorAccess` is the
   pragmatic choice for a personal learning account; least-privilege would
   scope this down for anything shared.
2. AWS CLI installed and configured: `aws configure` with that user's
   access key/secret.
3. Terraform installed (`>= 1.5`).
4. Docker, for building and pushing the image.

## First-time deploy

All commands from this `infra/` directory unless noted.

**1. Set secrets as environment variables — never in a file:**

```bash
export TF_VAR_django_secret_key="$(openssl rand -base64 48)"
export TF_VAR_db_password="$(openssl rand -base64 24)"
```

Save these somewhere (a password manager) — you'll want `db_password` again
if you ever connect to the database directly.

**2. Init and create just the ECR repo first**, since the ECS service's
task definition references an image that has to already exist, and
Terraform can't push Docker images itself:

```bash
terraform init
terraform apply -target=aws_ecr_repository.backend
```

**3. Build and push the backend image:**

```bash
cd ../backend
aws ecr get-login-password --region eu-central-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.eu-central-1.amazonaws.com

docker build -t <ecr_repository_url>:latest .
docker push <ecr_repository_url>:latest
cd ../infra
```

(`<ecr_repository_url>` is in the `terraform apply` output from step 2, or
run `terraform output ecr_repository_url`.)

**4. Deploy everything else:**

```bash
terraform apply
```

**5. Run migrations.** The container's `CMD` only runs gunicorn — it
deliberately does *not* auto-migrate on every start (that's a real footgun
once you have more than one task running). Run it once as a one-off task
instead:

```bash
aws ecs run-task \
  --cluster localpro-cluster \
  --task-definition localpro-backend \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<subnet-id>],securityGroups=[<ecs-sg-id>],assignPublicIp=ENABLED}" \
  --overrides '{"containerOverrides":[{"name":"backend","command":["python","manage.py","migrate"]}]}'
```

Subnet/security-group IDs: `terraform output` doesn't currently expose
these directly — `terraform state show aws_subnet.public[0]` and
`terraform state show aws_security_group.ecs_service` will get you the IDs,
or read them from the VPC console.

**6. Check it's up:**

```bash
terraform output alb_dns_name
curl $(terraform output -raw alb_dns_name)/admin/login/
```

## Redeploying after a code change

```bash
cd ../backend
docker build -t <ecr_repository_url>:latest .
docker push <ecr_repository_url>:latest
cd ../infra
aws ecs update-service --cluster localpro-cluster --service localpro-backend --force-new-deployment
```

## Tearing down

```bash
terraform destroy
```

This does **not** delete the ECR repository's images by default in every
provider version — double check the AWS console afterward if you want a
completely clean account.
