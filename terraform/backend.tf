terraform {
  backend "s3" {
    bucket       = "jmajaca-tf-state"
    key          = "projects/fast-api-take-home-assigment.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true
  }
}