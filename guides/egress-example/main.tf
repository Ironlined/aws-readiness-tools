# Offline planning example only. Never apply this example.
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

provider "aws" {
  region                      = "us-east-1"
  access_key                  = "example-only"
  secret_key                  = "example-only"
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  skip_region_validation      = true
}

# These IDs are fictional. An existing VPC, subnets and routing are assumed.
resource "aws_nat_gateway" "example" {
  availability_mode = "zonal"
  subnet_id         = "subnet-00000000000000000"
  allocation_id     = "eipalloc-00000000000000000"
}

resource "aws_route" "private" {
  route_table_id         = "rtb-00000000000000000"
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.example.id
}

resource "aws_vpc_security_group_egress_rule" "all_ipv4" {
  security_group_id = "sg-00000000000000000"
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}

variable "use_s3_endpoint" {
  type    = bool
  default = false
}

resource "aws_vpc_endpoint" "s3" {
  count             = var.use_s3_endpoint ? 1 : 0
  vpc_id            = "vpc-00000000000000000"
  vpc_endpoint_type = "Gateway"
  service_name      = "com.amazonaws.us-east-1.s3"
  route_table_ids   = ["rtb-00000000000000000"]
}
