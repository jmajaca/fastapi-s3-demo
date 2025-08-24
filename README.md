# fastapi-s3-app

> Originally pushed the project to GitLab, moved it to GitHub for visibility

### How to start locally?

First copy `.local.env` to `.env` and set values for non-set env vars.

To start it locally run `make up`.

![Application starting](docs/images/make-up.png)

For docs visit http://localhost:8080/docs

### How to create AWS resources?

There is `terraform` directory that contains necessary resources. To create them there are 2 commands:
- `make apply-staging`
- `make apply-production`

You will need change value of `var.s3_bucket_name` in `production.tfvars` and `staging.tfvars` before running commands.

![Terraform graph](docs/images/tf-graph.png)

### How to deploy application to Kubernetes cluster?

For this setup I used local Kubernetes cluster created via Docker Desktop for Mac.

![Kubernetes cluster](docs/images/k8s-cluster.png)

To prepare kubernetes cluster `ingres-nginx` and monitoring stack (`prometheus`, `grafana` and `loki`) can be installed with `make k8s-prepare`.

To build the image that is going to be deployed use `make build`. Then you can run `make deploy-staging` and `make deploy-production`, but before that you'll need to have AWS creds active in the shell (`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` - can be found in the terraform state file).

![Running pod](docs/images/running-pod.png)

One last step is to add following to your `/etc/hosts` to make use of `Ingress`:
```
127.0.0.1 fastapi.local
127.0.0.1 fastapi-staging.local
```

![Ingress health check](docs/images/ingress-health-check.png)

### How to view metrics and logs?

You will need to port forward grafana from `monitoring` namespace to be able to access it (credentials are stored in the secret in the same namespace).

If you forward prometheus as well you will be able to see that it scrapes data from the application.

![Prometheus scrape](docs/images/prometheus-scrape.png)

For Grafana metrics I installed [FastAPI Observability Dashboard](https://grafana.com/grafana/dashboards/16110-fastapi-observability/) and edited some parts of the config to show partial data, for full utilization further config changes would be required.

![Grafana Dashboard](docs/images/grafana-dashboard.png)

It is also possible to view logs in grafana, for that the application needs to be configured with `LOG_SERALIZE=true` and `LOG_COLORIZE=false` (both are like that by default). One last change is to the default loki-promtail configuration (stored as a secret), from:
```
scrape_configs:
  - job_name: kubernetes-pods
    pipeline_stages:
      - cri: {}
```
to:
```
scrape_configs:
  - job_name: kubernetes-pods
    pipeline_stages:
      - docker: {}
```
That all makes logs fields visible as fields:

![Loki logs](docs/images/loki-logs.png)

### How is GitLab CI/CD pipeline configured?

Here is the current pipeline:

![GitLab CI/CD pipeline](docs/images/gitlab-pipeline.png)

Deploy jobs are failing because there is no kubernetes cluster to which they can deploy.

Sensitive variables as saved as GitLab CI variables.

![GitLab CI variables](docs/images/gitlab-ci-vars.png)

Versioning is automatic and uses [GitVersion](https://gitversion.net/). Here is an example of one automatically created release:

![GitLab release](docs/images/gitlab-release.png)

For MR there are widgets as well as code coverage visualization:

![GitLab MR widgets](docs/images/gitlab-mr-widgets.png)
![GitLab MR code coverage visualization](docs/images/gitlab-mr-code-coverage.png)

Further enhancements would include making deploy jobs work alongside having functional MR pipelines (deploying to dev env).

### What are possible improvements?

Things to improve include:
- use Redis for caching of responses - now it is in-memory which is not optimal for multi replica deployments
- set request limiter on network level (for example `istio`) instead of having it in the app
- instead of having hardcoded AWS creds use ServiceAccount that is authorized to assume a target role
- have app running in a [distroless image](https://github.com/GoogleContainerTools/distroless/tree/main/python3) - at the moment latest image contains python3.11, so I opted to not use it (as the app uses latest python3.13)
- configure Grafana Dashboard and setup AlertManager
- create tests for more cases
