terraform {
  required_version = ">= 1.10, < 2.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  backend "s3" {
    use_lockfile = true
    encrypt      = true
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = "TechStyle"
      Cluster   = var.cluster_name
      ManagedBy = "Terraform"
    }
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

locals {
  nodes = merge({ ("${var.cluster_name}-control") = "control" }, {
    for i in range(var.worker_count) : "${var.cluster_name}-worker-${i + 1}" => "worker"
  })
}

resource "aws_vpc" "cluster" {
  cidr_block           = "10.61.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
}

resource "aws_internet_gateway" "cluster" {
  vpc_id = aws_vpc.cluster.id
}

resource "aws_subnet" "nodes" {
  vpc_id                  = aws_vpc.cluster.id
  cidr_block              = "10.61.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.cluster.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.cluster.id
  }
}

resource "aws_route_table_association" "nodes" {
  subnet_id      = aws_subnet.nodes.id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "nodes" {
  name        = "${var.cluster_name}-nodes"
  description = "TechStyle lab cluster traffic"
  vpc_id      = aws_vpc.cluster.id
}

resource "aws_vpc_security_group_ingress_rule" "cluster" {
  security_group_id            = aws_security_group.nodes.id
  referenced_security_group_id = aws_security_group.nodes.id
  ip_protocol                  = "-1"
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = var.operator_cidr
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = var.operator_cidr
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_security_group" "catalog" {
  name        = "${var.cluster_name}-catalog"
  description = "Public TechStyle catalog on the ingress node"
  vpc_id      = aws_vpc.cluster.id
}

resource "aws_vpc_security_group_ingress_rule" "catalog" {
  security_group_id = aws_security_group.catalog.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_egress_rule" "outbound" {
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_key_pair" "operator" {
  key_name   = var.cluster_name
  public_key = var.ssh_public_key
}

resource "aws_instance" "node" {
  for_each = local.nodes

  ami                    = var.ubuntu_ami_id == null ? data.aws_ami.ubuntu.id : var.ubuntu_ami_id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.nodes.id
  key_name               = aws_key_pair.operator.key_name
  vpc_security_group_ids = each.value == "control" ? [aws_security_group.nodes.id, aws_security_group.catalog.id] : [aws_security_group.nodes.id]

  root_block_device {
    volume_type = "gp3"
    volume_size = 20
    encrypted   = true
  }

  metadata_options {
    http_tokens = "required"
  }

  # Announce the public host key in the authenticated EC2 console for Ansible.
  user_data = <<-CLOUD_CONFIG
    #cloud-config
    runcmd:
      - [sh, -c, 'printf "TECHSTYLE_HOST_KEY %s\n" "$(cut -d " " -f 1,2 /etc/ssh/ssh_host_ed25519_key.pub)" > /dev/console']
  CLOUD_CONFIG

  tags = {
    Name = each.key
    Role = each.value
  }
}

resource "aws_eip" "ingress" {
  domain   = "vpc"
  instance = aws_instance.node["${var.cluster_name}-control"].id

  depends_on = [aws_internet_gateway.cluster]
}

output "security_group_id" {
  value = aws_security_group.nodes.id
}

output "control_ip" {
  value = aws_eip.ingress.public_ip
}

output "nodes" {
  value = { for name, node in aws_instance.node : name => {
    id        = node.id
    public_ip = name == "${var.cluster_name}-control" ? aws_eip.ingress.public_ip : node.public_ip
  } }
}
