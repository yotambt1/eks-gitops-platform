environment         = "prod"
vpc_cidr            = "10.30.0.0/16"
single_nat_gateway  = false
node_instance_types = ["t3.large"]
node_min            = 2
node_max            = 6
node_desired        = 3
