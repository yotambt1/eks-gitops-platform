terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.16"
    }
  }

  backend "s3" {
    # values come from envs/<env>.backend.hcl:
    #   terraform init -backend-config=envs/staging.backend.hcl
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project     = "eks-gitops-platform"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
