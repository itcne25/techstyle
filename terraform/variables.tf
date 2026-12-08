variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "cluster_name" {
  type    = string
  default = "techstyle-k8s"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,30}$", var.cluster_name))
    error_message = "Use a cluster name with 3 to 31 lowercase letters, digits or hyphens."
  }
}

variable "operator_cidr" {
  description = "Public IPv4 /32 of the operator permitted to reach SSH and HTTP."
  type        = string
  validation {
    condition     = can(cidrnetmask(var.operator_cidr)) && endswith(var.operator_cidr, "/32")
    error_message = "Set the public IPv4 of the operator as a /32 CIDR."
  }
}

variable "ssh_public_key" {
  description = "Public key for the ubuntu user."
  type        = string
}

variable "worker_count" {
  type    = number
  default = 2
  validation {
    condition     = var.worker_count >= 2 && var.worker_count == floor(var.worker_count)
    error_message = "Use at least two workers."
  }
}

variable "instance_type" {
  type    = string
  default = "t3.medium"
}

variable "ubuntu_ami_id" {
  description = "Pin the deployed Ubuntu AMI after the first accepted plan to avoid unplanned node replacements."
  type        = string
  default     = null
}
